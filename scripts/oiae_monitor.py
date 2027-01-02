#!/usr/bin/env python3
"""OIAE source monitor. Fetches public sources, never treats HTTP 200 as exhibition proof."""
import hashlib, argparse, concurrent.futures, dataclasses, datetime as dt, json, re, threading, time, unicodedata, urllib.parse, urllib.request, urllib.robotparser, urllib.error, subprocess, tempfile
from pathlib import Path
from zoneinfo import ZoneInfo
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parents[1]
AGENT='OIAE-Monitor/1.0 (public museum-catalogue status checker)'
MAX_BYTES=16*1024*1024
SKIP={'head','script','style','noscript','svg','nav','footer','aside','template'}
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
RULES={
 'ngs':r'\bgallery\s*[:\-]?\s*(?:national|modern|portrait)\s*\(on display\)',
 'norton':r'\bon view\b',
 'ngv':r'\b(?:on display|on view|currently on display)\b.{0,150}\b(?:ngv|gallery|level)\b|\bngv international\b.{0,100}\b(?:level|gallery)\b',
 'slam':r'\b(?:on view|on display)\s*[:\-]?\s*(?:in\s+)?(?:gallery|room)\s+\d+\b',

 # Individual records, based on the institution's published status/location labels.
 'detroit':r'\bon view\s+in\s+[^\n]{3,110}',
 'kimbell':r'\bon view\b',
 'orsay':r'\b(?:niveau\s+(?:median|superieur|inferieur|0|1|2|3|5)|level\s+\d+|rez[- ]de[- ]chaussee)[,\s]*(?:salle|room)\s+\d+\b.{0,100}\b(?:artwork location|display the map|artworks in the same room)\b',
 'wallace':r'\blocation\s*[:\-]?\s*(?:great gallery|[a-z]+ gallery|[a-z ]+drawing room|[a-z ]+study|[a-z ]+landing)\b',
 'peguy':r'\bon view\s+(?:artist|date|medium|type|credit line)\b',
 'nmwa':r'\bon display\b',
 'vam':r'\bon display\b\s*[:\-]?\s*(?:in\s+)?(?:room|gallery|ceramics|medieval|renaissance|sacred|europe)\b',
 'tate':r'\b(?:on display|on view)\s+(?:at|in)\s+tate\b',
 'straat':r'\bnow on view\b',
 'generic_object':r'\b(?:currently on (?:display|view)|on (?:display|view)\s*(?:in|at)\s*(?:gallery|room|floor|salle|sala)|currently exhibited|actualmente expuest[oa]|en exposicion actualmente|actuellement exposee?|exposee? en salle)\b',

 'picasso':r'\b(?:oeuvre|œuvre) exposee\b\s*[:\-]?\s*(?:hotel sale|salle|niveau|etage)[^\n]{0,110}',
 'dali':r'\b(?:currently\s+)?on view\b',
 'nga':r'\bon view\s*[:\-]?\s*(?:west building|east building|gallery|sculpture garden)[^\n]{0,110}',
 'barnes':r'\bon view\s*[:\-]?\s*room\s+\d+[^\n]{0,75}',
 'louvre':r'\bcurrently on display at the musee du louvre\s*(?:salle|room)\s+\w+',
 'moma':r'\b(?:new )?on view\s*[:\-]?\s*(?:moma,?\s*)?(?:floor\s+\d+|gallery\s+\d+|sculpture garden|\d+\s+(?:north|south))[^\n]{0,90}',
 'mia':r'\bon view in gallery\s+\d+',
 'ng':r'(?:\bon display\s*[:\-]?\s*(?:in\s+)?room\s+\d+|\broom\s+\d+\s+(?:on display|in the gallery))',
 'lacma':r'(?:\b(?:currently )?on view\b\s*[:\-]?\s*(?:at|in|bcam|david geffen|ahmanson|resnick|art of the|gallery)[^\n]{0,100}|\bcurrent location\s*[:\-]?\s*(?:bcam|david geffen|gallery)[^\n]{0,100})',
 'pin':r'(?:\b(?:ausgestellt|zu sehen|standort|raum)\s*[:\-]?\s*(?:in\s+)?(?:og|eg|ug|saal|raum|aussenanlage)[^\n]{0,80}|\b(?:og|eg|ug)\s*->\s*saal\s+[ivx\d]+)',
 'mfab':r'\b(?:on display|on view|currently exhibited)\s*[:\-]?\s*(?:in\s+)?(?:gallery|room|first floor|ground floor|permanent exhibition|cabinet)[^\n]{0,100}',
 'walters':r'\bon view\b\s*[:\-]?\s*(?:at\s+|in\s+)?(?:charles street|centre street|hackerman|[a-z]+ floor|gallery|chamber of wonders)[^\n]{0,100}',
}
NEGATIVE=r'\b(?:no longer on (?:view|display)|not displayed|not exhibited|not currently visible|nicht in der ausstellung|non esposta|not on show|not (?:currently )?on (?:view|display)|not currently displayed|off view|not on exhibition|currently not exhibited|oeuvre non exposee|non exposee|nicht ausgestellt|nicht zu sehen|no expuest[oa]|no se expone|non esposto|niet te zien)\b'
HISTORY=r'\b(?:provenance|exhibition history|historique des expositions|bibliographie|bibliography|related works|you may also like|more works|installation views|artwork history|anciennes? appartenance)\b'
GENERIC_TITLE={'untitled','sin titulo','sans titre','ohne titel','still life','nature morte','portrait','retrato','drawing','study','etude','composition','self portrait','autoportrait'}
def norm(s):
    s=unicodedata.normalize('NFKD',str(s or '').casefold()).replace('œ','oe').replace('æ','ae')
    return re.sub(r'\s+',' ',''.join(c for c in s if not unicodedata.combining(c))).strip()
def tokens(s):
    return re.sub(r'[^a-z0-9]+',' ',norm(s)).strip()
def contains(text,term):
    t=tokens(term)
    return bool(t and re.search(r'(?<![a-z0-9])'+re.escape(t)+r'(?![a-z0-9])',tokens(text)))
def title_variants(t):
    t=tokens(t); return {t,re.sub(r'^(?:the|a|an|le|la|les|l|el|los|las|un|une|der|die|das) ','',t)}
def title_pos(text,r):
    # Approximate order after normalization. Never use navigation or historical material.
    nt=norm(text)
    for t in sorted(title_variants(r['title']),key=len,reverse=True):
        if not t: continue
        p=re.search(r'(?<!\w)'+r'[\W_]+'.join(map(re.escape,t.split()))+r'(?!\w)',nt)
        if p: return p.start(),p.end()
    return None
def artist_match(text,artist):
    a=tokens(artist)
    # Surname plus other token, or distinctive single-word name, not generic first names.
    words=[x for x in a.split() if len(x)>2 and x not in ('de','del','los','las','the','and','der','van','von')]
    if not words:return False
    return contains(text,a) or (len(words)>1 and contains(text,words[-1]) and any(contains(text,w) for w in words[:-1])) or (len(words)==1 and len(words[0])>=5 and contains(text,words[0]))
@dataclasses.dataclass
class Page:
    text:str
    links:set
    url:str
    error:str=''
class Parser(HTMLParser):
    def __init__(self,url):
        super().__init__(convert_charrefs=True); self.url=url; self.parts=[];self.links=set();self.hidden=[] 
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag not in VOID and (tag in SKIP or 'hidden' in a or a.get('aria-hidden')=='true' or re.search(r'display\s*:\s*none',a.get('style','') or '',re.I)): self.hidden.append(tag)
        if self.hidden:return
        if tag in ('p','div','li','dt','dd','h1','h2','h3','h4','section','br','tr','main'):self.parts.append('\n')
        if tag=='a' and a.get('href'): self.links.add(urllib.parse.urljoin(self.url,a['href']))
    def handle_endtag(self,tag):
        if self.hidden:
            if tag==self.hidden[-1]:self.hidden.pop()
            return
        if tag in ('p','div','li','td','dt','dd','section','h1','h2','h3','h4','tr'):self.parts.append('\n')
    def handle_data(self,d):
        if not self.hidden:self.parts.append(d+' ')
def clean_text(s): return re.sub(r'\s+',' ',s).strip()
def parse_html(raw,url):
    p=Parser(url); p.feed(raw); return Page(clean_text(''.join(p.parts)),p.links,url)
def public_url(url):
    p=urllib.parse.urlparse(url)
    return p.scheme=='https' and bool(p.hostname) and p.username is None and p.password is None and '.' in p.hostname and not re.fullmatch(r'[\d.]+',p.hostname)
class Fetcher:
    def __init__(self, browser=False):
        self.cache={}; self.locks={}; self.guard=threading.Lock();self.robot={};self.browser=browser;self.last={}
    def hostlock(self,host):
        with self.guard:return self.locks.setdefault(host,threading.Lock())
    def allowed(self,url):
        p=urllib.parse.urlparse(url); host=p.netloc
        if host not in self.robot:
            robot=urllib.robotparser.RobotFileParser(); robot.set_url(f'{p.scheme}://{host}/robots.txt')
            try:
                req=urllib.request.Request(robot.url,headers={'User-Agent':AGENT})
                with urllib.request.urlopen(req,timeout=12) as res:robot.parse(res.read(256000).decode('utf-8','replace').splitlines())
                self.robot[host]=robot
            except urllib.error.HTTPError as e:self.robot[host]=False if e.code in (401,403,429) else (True if e.code in (404,410) else False)
            except Exception:self.robot[host]=False
        v=self.robot[host];return v if isinstance(v,bool) else v.can_fetch(AGENT,url)
    def fetch(self,url,kind='html'):
        url=urllib.parse.urldefrag(url)[0]
        if not public_url(url):return Page('',set(),url,'URL no admitida')
        key=(url,kind); host=urllib.parse.urlparse(url).netloc
        with self.hostlock(host):
            if key in self.cache:return self.cache[key]
            if not self.allowed(url): v=Page('',set(),url,'Acceso no autorizado por robots.txt o no comprobable')
            else:
                time.sleep(max(0,0.65-(time.monotonic()-self.last.get(host,0))))
                try:
                    req=urllib.request.Request(url,headers={'User-Agent':AGENT,'Accept':'application/json' if kind=='json' else 'text/html,application/pdf;q=0.9,*/*;q=0.1'})
                    with urllib.request.urlopen(req,timeout=26) as res:
                        final=res.geturl(); ct=res.headers.get('Content-Type',''); raw=res.read(MAX_BYTES+1)
                    if len(raw)>MAX_BYTES:raise ValueError('Respuesta excesiva')
                    if not public_url(final) or urllib.parse.urlparse(final).hostname!=urllib.parse.urlparse(url).hostname:raise ValueError('Redirección a otro dominio; revisión manual')
                    if kind=='json':v=json.loads(raw)
                    elif 'pdf' in ct or raw.startswith(b'%PDF'):
                        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
                            f.write(raw); f.flush(); output=subprocess.check_output(['pdftotext','-layout',f.name,'-'],timeout=25).decode('utf-8','replace')
                        v=Page(clean_text(output),set(),final)
                    else:v=parse_html(raw.decode('utf-8','replace'),final)
                except Exception as e:v=Page('',set(),url,str(e)[:160])
                self.last[host]=time.monotonic()
            self.cache[key]=v; return v
    def rendered_dali(self, url):
        # Independent opt-in browser process; no login, cookies, bot evasion or CAPTCHA solving.
        if not self.browser:return Page('',set(),url,'Ficha dinámica: navegador no habilitado')
        host=urllib.parse.urlparse(url).netloc
        with self.hostlock(host):
            if not self.allowed(url):return Page('',set(),url,'Robots.txt impide la consulta')
            try:
                from playwright.sync_api import sync_playwright
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    page=browser.new_page(user_agent=AGENT)
                    page.route('**/*',lambda route: route.abort() if route.request.resource_type in ('image','media','font') else route.continue_())
                    page.goto(url,wait_until='domcontentloaded',timeout=25000)
                    try:page.get_by_text(re.compile(r'\b(?:on view|not on view|off view)\b',re.I)).first.wait_for(timeout=7000)
                    except Exception:pass
                    if urllib.parse.urlparse(page.url).hostname!=urllib.parse.urlparse(url).hostname:raise ValueError('Redirección externa')
                    v=parse_html(page.content(),page.url);browser.close();return v
            except Exception as e:return Page('',set(),url,str(e)[:160])
def result(state,reason,source,**extra):return dict(state=state,reason=reason,source=source,**extra)
def valid_gallery(value):
    s=norm(value);return bool(s and s not in ('none','unknown','n/a','not on view','off view','storage','not on display') and not re.search(NEGATIVE,s))
def api(r,f,day):
    k=r['key'].split(':',1)[1]; rule=r['rule']
    if rule=='met_object':
        match=re.search(r'/search/(\d+)(?:[/?#]|$)',r['url'])
        if not match:return result('review','Identificador del Met no localizado',r['url'])
        k=match.group(1);rule='met'
    if rule=='met':
        url='https://collectionapi.metmuseum.org/public/collection/v1/objects/'+k
        obj=f.fetch(url,'json'); idkey='objectID'; loc='GalleryNumber'; title='title'
    elif rule=='cleveland':
        url='https://openaccess-api.clevelandart.org/api/artworks/'+k
        obj=f.fetch(url,'json'); obj=obj.get('data',{}) if isinstance(obj,dict) else obj; idkey='id';loc='current_location';title='title'
    else:
        url='https://api.artic.edu/api/v1/artworks/'+k+'?fields=id,title,is_on_view,gallery_title,gallery_id'
        obj=f.fetch(url,'json');obj=obj.get('data',{}) if isinstance(obj,dict) else obj;idkey='id';loc='gallery_title';title='title'
    if isinstance(obj,Page):return result('error',obj.error,url)
    if not isinstance(obj,dict) or str(obj.get(idkey))!=k or not (title_variants(r['title'])&title_variants(obj.get(title,''))):
        return result('review','Identidad de ficha no reconfirmada',url)
    if rule=='chicago' and obj.get('is_on_view') is False:return result('off_view','El catálogo marca is_on_view=false',url)
    gallery=obj.get(loc)
    if loc not in obj:return result('review','Campo de ubicación ausente',url)
    if not valid_gallery(gallery):return result('review','El catálogo no proporciona una sala vigente',url)
    if rule=='chicago' and obj.get('is_on_view') is not True:return result('review','Estado de exhibición no explícito',url)
    return result('confirmed','Sala indicada explícitamente por la API',url,gallery=('Sala '+str(gallery) if rule=='met' else str(gallery)),checked=day)
def object_page(r,p,day):
    if p.error:return result('error',p.error,p.url)
    # Use only the principal object's detail preceding provenance/related works.
    source=norm(p.text); pos=title_pos(source,r)
    key=r['key'].split(':',1)[1]
    if r['rule'] in ('picasso','dali') and not contains(source,key):
        return result('review','Número de inventario no localizado en la ficha',p.url)
    if not pos or not artist_match(source[:min(len(source),pos[1]+1600)],r['artist']):
        return result('review','Título o autor no localizado en la ficha principal',p.url)
    window=source[max(0,pos[0]-220):pos[1]+1600]
    history=re.search(HISTORY,window)
    if history:window=window[:history.start()]
    neg=re.search(NEGATIVE,window)
    if neg:return result('off_view','La ficha indica que no está expuesta',p.url)
    # Museum-specific patterns only; a generic gallery nav or collection reference is insufficient.
    pattern=RULES[r['rule']]
    m=re.search(pattern,window)
    if not m:return result('review','Sin indicador inequívoco de exposición o sala',p.url)
    if r['rule'] in ('kimbell','straat','nmwa','peguy','norton') and abs(m.start()-min(220,pos[0]))>650:return result('review','Indicador demasiado alejado del título de la ficha',p.url)
    if r['rule']=='dali':
        # The catalogue status and existing accession identify the individual work.
        if not re.search(r'\b(?:location|ubicacion|gallery|wing|j[gz]-|on view)\b',window):return result('review','Ubicación no interpretable',p.url)
    # A specific location can be updated by APIs; HTML preserves original only if matched or avoids asserting stale room.
    return result('confirmed','Indicador de exposición en la ficha individual',p.url,checked=day,gallery=None)
MONTHS=[
 'january enero janvier januar gennaio janeiro januari','february febrero fevrier februar febbraio fevereiro februari','march marzo mars marz maart marco','april abril avril aprile aprile','may mayo mai maggio maio mei','june junio juin juni giugno junho','july julio juillet juli luglio julho','august agosto aout augustus','september septiembre septembre settembre setembro','october octubre octobre oktober ottobre outubro','november noviembre novembre novembro','december diciembre decembre dezember dicembre dezembro']
def date_found(text,date):
    d=dt.date.fromisoformat(date); y=d.year; mo=d.month; n=d.day
    words=set(MONTHS[mo-1].split());words|={w[:3] for w in words if len(w)>3}; m='(?:'+'|'.join(map(re.escape,sorted(words,key=len,reverse=True)))+')'
    # Full numeric or written date; require the year near the date (same-year omitted start is deliberately unresolved).
    patterns=[rf'\b{y}[-/.]0?{mo}[-/.]0?{n}\b',rf'\b0?{n}[./-]0?{mo}[./-]{y}\b',rf'\b0?{mo}/0?{n}/{y}\b',rf'\b0?{n}(?:st|nd|rd|th|er|\.)?\s+(?:de\s+)?{m}\.?\s*(?:de\s+)?[,]?\s*{y}\b',rf'\b{m}\.?\s+0?{n}(?:st|nd|rd|th)?[,]?\s+{y}\b']
    return any(re.search(p,norm(text)) for p in patterns)
def same_site(a,b):
    # exact host or subdomain of same obvious registrable host, not arbitrary cross-site association.
    a=urllib.parse.urlparse(a).hostname or '';b=urllib.parse.urlparse(b).hostname or ''
    a=a.removeprefix('www.');b=b.removeprefix('www.')
    return a==b or a.endswith('.'+b) or b.endswith('.'+a)
def linked(page,url):
    clean=lambda x:urllib.parse.unquote(urllib.parse.urldefrag(x)[0]).rstrip('/')
    return any(clean(l)==clean(url) for l in page.links)
def exhibition(r,f,day):
    if r.get('end') and day>r['end']:return result('ended','Fecha de clausura documentada superada',r.get('evidence') or r['url'])
    if r.get('start') and day<r['start']:return result('review','Exposición todavía no inaugurada',r.get('evidence') or r['url'])
    urls=list(dict.fromkeys([r['evidence'],r['url']]))
    pages=[f.fetch(u) for u in urls]
    valid=[p for p in pages if not p.error]
    if not valid:return result('error','Fuentes inaccesibles',urls[0])
    ex=r.get('exhibition') or r.get('gallery','')
    title_generic=bool(title_variants(r['title']) & GENERIC_TITLE)
    for event in valid:
        # Dates and event title must be published together by the source, not provided solely by OIAE.
        if not ex or not contains(event.text,ex) or not date_found(event.text,r['end']):continue
        if r.get('start'):
            if not date_found(event.text,r['start']):continue
        elif not published_current_interval(event.text,r['end'],day):
            ep=title_pos(norm(event.text),{'title':ex})
            if not ep or not re.search(CURRENT_EXHIBITION,norm(event.text)[max(0,ep[0]-220):ep[1]+450]):continue
        if re.search(r'\b(?:exhibition (?:has been )?cancell?ed|exposition annulee|exposicion cancelada|ausstellung abgesagt|closed early|clausura anticipada)\b',norm(event.text)):
            return result('review','Posible cancelación o cierre anticipado: requiere revisión',event.url)
        for obj in valid:
            if not same_site(event.url,obj.url):continue
            # A directly linked object or checklist with its title and author, or exact title/author in the event.
            if title_generic:continue
            pos=title_pos(obj.text,r)
            if not pos:continue
            region=norm(obj.text)[max(0,pos[0]-350):pos[1]+350]
            if not artist_match(region,r['artist']):continue
            if obj.url!=event.url and not linked(event,obj.url) and not contains(obj.text,ex):continue
            return result('confirmed','Programa vigente y obra identificada en fuente de la exposición',event.url,checked=day)
    return result('review','No se han verificado conjuntamente fechas, programa y obra identificada',urls[0])

CURRENT_EXHIBITION=r'\b(?:now on view|currently on view|currently on display|exhibition on view|en cours actuellement|actuellement en cours|exposicion en curso|actualmente en exhibicion|jetzt zu sehen|aktuell zu sehen|em cartaz|in mostra fino)\b'
ROUTE_STATUS=r'\b(?:on view|currently on display|prominently displayed|on display in|you will encounter|you can see|visitors can see|visitors will find|can be seen|you can discover|can be visited|open to the public|accessible to the public|permanent installation|permanent display|se puede visitar|se puede ver|se encuentra expuest[oa]|expuesta en|expuesto en|se encuentra en la|se encuentra ubicada|ubicada en|visitable|a decouvrir|vous pouvez voir|vous trouverez|est exposee?|est visible|a voir|accessible au public|in situ|in mostra permanente|e esposto|pode ser visitad[oa]|pode ser vist[oa]|esta expost[oa]|zu sehen|offentlich zuganglich)\b'
ROUTE_REMOVED=r'\b(?:removed|no longer (?:visible|on view|on display|accessible)|destroyed|painted over|retirad[oa]|destruid[oa]|ya no se encuentra|no longer exists|effacee?|demolie?|nicht mehr sichtbar|removid[oa])\b'
def published_current_interval(text,end,day):
    # Require explicit start and end dates close together in a published range. 
    # Require explicit years; abbreviated dates remain nonconclusive.
    end_date=dt.date.fromisoformat(end)
    t=norm(text)
    candidates=[]
    # Enumerate dates in the previous 18 months (bounded); restrict searches to the vicinity of published end date.
    # More efficient: find explicit localized dates, then confirm start before today and range connector.
    names={w:i+1 for i,words in enumerate(MONTHS) for w in words.split()}
    for w,i in list(names.items()):
        if len(w)>3:names.setdefault(w[:3],i)
    namesre='(?:'+'|'.join(map(re.escape,sorted(names,key=len,reverse=True)))+')'
    pats=[(rf'\b(\d{{1,2}})(?:st|nd|rd|th|er|\.)?\s+(?:de\s+)?({namesre})\.?\s*(?:de\s+)?[,]?\s*(20\d{{2}})\b',False),(rf'\b({namesre})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?[,]?\s*(20\d{{2}})\b',True)]
    for pat,reverse in pats:
        for m in re.finditer(pat,t):
            a,b,y=m.groups();num,month=(b,a) if reverse else (a,b)
            try:d=dt.date(int(y),names[month],int(num))
            except ValueError:continue
            if end_date-dt.timedelta(days=550)<=d<=end_date:candidates.append((m.start(),m.end(),d))
    for p,q,start in candidates:
        if start>dt.date.fromisoformat(day) or start>=end_date:continue
        for p2,q2,finish in candidates:
            if finish!=end_date or p2<q or p2-q>35:continue
            if re.fullmatch(r'\s*(?:[-–—~〜～]|to|through|until|au|al|a|hasta|bis|ate|tot)\s*',t[q:p2]):return True
    return False
def title_matches_near(text,r):
    # A generic title can only identify a work on an object page, or if both author and precise location are nearby.
    for title in sorted(title_variants(r['title']),key=len,reverse=True):
        if not title:continue
        pat=r'(?<!\w)'+r'[\W_]+'.join(map(re.escape,title.split()))+r'(?!\w)'
        for m in re.finditer(pat,text):
            yield m.start(),m.end()
def precise_location(text,gallery):
    # Require a meaningful location component, not merely "museum", "permanent collection", etc.
    for part in re.split(r'\s*[·;|]\s*',gallery or ''):
        v=tokens(part)
        if len(v)<7 or v in ('collection permanente','coleccion permanente','recorrido permanente','instalacion permanente','arte publico permanente','coleccion','on view','exposicion indicada'):continue
        if contains(text,v):return True
    return False
def visitor_route(r,f,day):
    urls=r.get('check_urls') or [r['evidence']]
    pages=[f.fetch(u) for u in urls]
    valid=[p for p in pages if not p.error]
    if not valid:return result('error','Itinerario institucional no accesible',urls[0])
    for p in valid:
        t=norm(p.text)
        if not t:continue
        # These named official visitor guides contain individual installed works, unlike a historic CV or an artist profile.
        if r['key'].startswith('maeght:') and 'fondation-maeght.com/labyrinthe-miro' in p.url:
            if artist_match(t,r['artist']) and re.search(r'\b(?:tour itself can be done|visitors can|visit the labyrinth|visiter le labyrinthe)\b',t) and not re.search(ROUTE_REMOVED,t):
                if any(title not in GENERIC_TITLE and len(title)>5 and contains(t,title) for title in title_variants(r['title'])):
                    return result('confirmed','Obra citada en itinerario permanente de visita',p.url,checked=day,gallery=r.get('gallery'))
        if 'sculpturepark.art/collections/sculpture-trail/' in p.url.lower():
            # Require exact title in stops section and named author in route; not enough to mention a series.
            stops=re.search(r'\bstops on the (?:lake|forest) trail\b',t)
            if stops and artist_match(t[:stops.start()],r['artist']) and re.search(r'\b(?:you will encounter|how to walk it|visitors)\b',t[:stops.start()]):
                listing=t[stops.end():].split('next trail')[0]
                if not re.search(ROUTE_REMOVED,listing) and contains(listing,r['title']):
                    return result('confirmed','Obra individual en ruta de visita del parque',p.url,checked=day,gallery=r.get('gallery'))
        for a,b in title_matches_near(t,r):
            local=t[max(0,a-320):b+320]
            if not artist_match(local,r['artist']):continue
            if re.search(ROUTE_REMOVED,local):continue
            # Explicit present-tense exhibition/visit signal close to named work; require precise place for public routes.
            if not re.search(ROUTE_STATUS,local):continue
            if title_variants(r['title']) & GENERIC_TITLE and not precise_location(local,r.get('gallery')):continue
            direct=re.search(r'\b(?:on view|currently on display|prominently displayed|on display in|actualmente expuest[oa]|actuellement exposee?|est exposee?|se encuentra expuest[oa])\b',local)
            if not direct and not precise_location(local,r.get('gallery')):continue
            if re.search(r'\b(?:was displayed|were displayed|was exhibited|were exhibited|was removed|formerly|previously|exhibition history)\b',local) and not direct:continue
            return result('confirmed','Obra y presencia indicada en guía institucional de visita',p.url,checked=day,gallery=r.get('gallery') if precise_location(local,r.get('gallery')) else None)
    return result('review','Itinerario consultado; no acredita individualmente la presencia actual',valid[0].url)
def nagasaki_list(r,f,day):
    current='https://www.nagasaki-museum.jp/exhibition/current-exhibition'
    index=f.fetch(current);event=f.fetch(r['evidence'])
    if index.error or event.error:return result('error','Programa actual del museo no accesible',current)
    if not linked(index,r['evidence']):return result('review','Sala no localizada dentro de las exposiciones actuales',current)
    if not linked(event,r['url']):return result('review','El listado de obras enlazado ha cambiado',r['evidence'])
    listing=f.fetch(r['url'])
    if listing.error:return result('error','No se pudo leer listado de inventarios',r['url'])
    key=r['key'].split(':',1)[1]
    if not contains(listing.text,key):return result('review','Inventario no localizado en listado vigente',r['url'])
    return result('confirmed','Inventario en listado de sala enlazado desde programa actual',r['evidence'],checked=day,gallery=r.get('gallery'))


def venue_inventory(r,f,day):
    # This rule is restricted to curated owner-operated artwork pages, with item-specific location and cue.
    url=r['check_urls'][0];p=f.fetch(url)
    if p.error:return result('error',p.error,url)
    text=norm(p.text)
    if not text or not r.get('location_match') or not r.get('venue_cue'):
        return result('review','Ficha sin campos de contraste',url)
    # Exact title and author must occur near each other; check separately the published location and cue.
    spans=[(a,b) for a,b in title_matches_near(text,r) if artist_match(text[max(0,a-450):b+450],r['artist'])]
    if not spans:return result('review','No coincide título y autor de la instalación',url)
    locs=[(a,b) for a,b in title_matches_near(text,{'title':r['location_match']})]
    for a,b in locs:
        context=text[max(0,a-300):b+300]
        if not contains(context,r['venue_cue']) and norm(r['venue_cue']) not in context:
            # Toranomon page: specific art entry also requires named artist adjacent to precise location.
            if r['key']!='jp:public:roots' or norm(r['venue_cue']) not in text[:a] or not artist_match(context,r['artist']):continue
        if re.search(ROUTE_REMOVED,context) or re.search(NEGATIVE,context) or re.search(r'\b(?:not open to the public|closed indefinitely|permanently closed|no access)\b',context):continue
        # A previous installation described in historical prose is not proof; a labeled current location or present-tense cue is.
        if r['key']=='jp:public:roots' and not any(abs(a-u)<250 for u,v in spans):continue
        return result('confirmed','Ubicación vigente indicada en inventario o guía del titular de la instalación',url,checked=day,gallery=r['location_match'],evidence_kind='institutional_location')
    return result('review','Ubicación actual o señal de visita no localizada',url)
def document_watch(r,f,day):
    # The monitor observes identity and changes, but a historical/secondary source never renews an exhibition date.
    urls=list(dict.fromkeys(r.get('check_urls') or [r['evidence'],r['url']]))
    observations=[]
    for url in urls:
        if not public_url(url):
            observations.append({'url':url,'state':'unsupported'});continue
        p=f.fetch(url)
        if p.error:
            observations.append({'url':url,'state':'error','reason':p.error});continue
        text=norm(p.text)
        if not text:
            observations.append({'url':url,'state':'empty'});continue
        snippets=[];identity=False
        for a,b in title_matches_near(text,r):
            local=text[max(0,a-250):b+250]
            if artist_match(local,r['artist']):
                identity=True; snippets.append(local)
                if len(snippets)>=3:break
        if not snippets:
            # Stable, small fingerprint near a precisely published location, not the entire dynamic page.
            for part in re.split(r'\s*[·;|]\s*',r.get('gallery','')):
                if len(tokens(part))<7:continue
                for a,b in title_matches_near(text,{'title':part}):
                    local=text[max(0,a-220):b+220]
                    if artist_match(local,r['artist']):snippets.append(local);break
        # If identity absent, hash normalized text prefix only for a change signal. No verbatim material persisted.
        digest=hashlib.sha256(('\n'.join(snippets) if snippets else text[:12000]).encode()).hexdigest()
        observations.append({'url':p.url,'state':'identity_matched' if identity else 'location_lead' if snippets else 'unmatched','digest':digest,'explicit_removal_mention':any(re.search(ROUTE_REMOVED,x) is not None for x in snippets)})
    valid=[o for o in observations if o.get('digest')]
    if not valid:
        return result('error','Fuentes documentales inaccesibles o sin texto; requiere revisión',urls[0],observations=observations)
    # For interactive exhibitions without closing date, require the actual named work in the live institutional display listing.
    if r['rule']=='open_exhibition_watch':
        p=f.fetch(urls[0])
        if not p.error:
            t=norm(p.text)
            if re.search(r'\b(?:interactive kiosk is open daily|interactive exhibit kiosk|currently on view)\b',t):
                for a,b in title_matches_near(t,r):
                    local=t[max(0,a-280):b+280]
                    if artist_match(local,r['artist']) and re.search(r'\b(?:on display|on view|exhibited|on the kiosk)\b',local) and not re.search(NEGATIVE,local):
                        return result('confirmed','La exposición digital vigente identifica individualmente la fotografía',p.url,checked=day,observations=observations,evidence_kind='digital_display')
    matched=any(o.get('state')=='identity_matched' for o in valid)
    return result('review','Identidad documental localizada; exhibición actual no acreditada' if matched else 'Fuente consultada; identidad o ubicación actual no reconfirmada',valid[0]['url'],observations=observations)
def annotate_observation_changes(new,old):
    # Compare identical URL and hash only. An inaccessible or changed source is not proof of withdrawal.
    previous={o['url']:o.get('digest') for o in old.get('observations',[]) if o.get('digest')}
    # Preserve latest comparable digest across transient errors.
    last=dict(old.get('last_observation_digests',{}));last.update(previous)
    for o in new.get('observations',[]):
        digest=o.get('digest')
        if not digest:continue
        prior=last.get(o['url'])
        o['changed']=None if prior is None else prior!=digest
        last[o['url']]=digest
    if last:new['last_observation_digests']=last
    new['source_changed']=any(o.get('changed') is True for o in new.get('observations',[]))
    return new

def check(r,f,day):
    if r.get('end') and day>r['end']:return result('ended','Fecha de clausura documentada superada',r.get('evidence') or r['url'])
    rule=r['rule']
    if rule in ('met','met_object','cleveland','chicago'):return api(r,f,day)
    if rule in ('exhibition','exhibition_end'):return exhibition(r,f,day)
    if rule=='visitor_route':return visitor_route(r,f,day)
    if rule=='venue_inventory':return venue_inventory(r,f,day)
    if rule in ('document_watch','open_exhibition_watch'):return document_watch(r,f,day)
    if rule=='nagasaki_list':return nagasaki_list(r,f,day)
    page=f.fetch((r.get('check_urls') or [r['url']])[0]); ans=object_page(r,page,day)
    if rule=='dali' and ans['state'] in ('review','error') and not page.error and f.browser:
        rendered=f.rendered_dali(r['url']); ans=object_page(r,rendered,day)
    return ans
def main():
    p=argparse.ArgumentParser();p.add_argument('--browser',action='store_true');p.add_argument('--limit',type=int);p.add_argument('--rule');p.add_argument('--workers',type=int,default=10);a=p.parse_args()
    man=json.loads((ROOT/'data/monitor-manifest.json').read_text())
    path=ROOT/'data/monitor-status.json'
    previous=json.loads(path.read_text()) if path.exists() else {}
    day=dt.datetime.now(ZoneInfo('Europe/Madrid')).date().isoformat()
    all_records=man['records']+man.get('candidate_records',[])
    tasks=[r for r in all_records if not a.rule or r['rule']==a.rule]
    if a.limit:tasks=tasks[:a.limit]
    f=Fetcher(a.browser);out=dict(previous.get('results',{})); out.update(previous.get('candidate_results',{})); lock=threading.Lock()
    def work(r):
        try:o=check(r,f,day)
        except Exception as e:o=result('error',str(e)[:160],r['url'])
        old=out.get(r['key'],{}); o['attempted']=day
        o['tier']=r.get('monitor_tier','institutional');o['rule']=r['rule']
        if 'observations' in o:annotate_observation_changes(o,old)
        if o['state']=='confirmed' and not o.get('evidence_kind'):o['evidence_kind']='catalogue_or_program'
        if o['state']=='confirmed':o['last_confirmed']=o['checked'];o['last_gallery']=o.get('gallery')
        elif o['state'] in ('error','review') and old.get('state') not in ('off_view','ended'):
            if old.get('last_confirmed'):o['last_confirmed']=old['last_confirmed'];o['last_gallery']=old.get('last_gallery')
        # Retain decisive negatives until a new explicit confirmation; no error can resurrect a removed object.
        if o['state'] in ('review','error') and (old.get('state') in ('off_view','ended') or old.get('blocked')):
            o['blocked']=True
        if o['state'] in ('off_view','ended'):o['blocked']=True
        with lock:out[r['key']]=o
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,min(16,a.workers))) as ex:
        futures=[ex.submit(work,r) for r in tasks]
        for i,done in enumerate(concurrent.futures.as_completed(futures),1):
            done.result()
            if i%50==0:print(f'{i}/{len(tasks)}',flush=True)
    metadata={k:v for k,v in man.items() if k not in ('records','candidate_records')}
    final={**metadata,'generated_at':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'results':{r['key']:out[r['key']] for r in man['records'] if r['key'] in out}}
    final['candidate_results']={r['key']:out[r['key']] for r in man.get('candidate_records',[]) if r['key'] in out}
    final['candidate_summary']={'tracked':len(man.get('candidate_records',[])),'confirmed':sum(v.get('state')=='confirmed' for v in final['candidate_results'].values()),'pending':len(man.get('candidate_records',[]))-len(final['candidate_results'])}
    # Publish per-institution diagnostics in the same JSON, preserving the existing result structure.
    summary={}
    for r in man['records']:
        v=summary.setdefault(r['institution'],{'tracked':0,'confirmed':0,'review':0,'error':0,'off_view':0,'ended':0,'pending':0})
        v['tracked']+=1
        state=final['results'].get(r['key'],{}).get('state','pending')
        v[state if state in v and state!='tracked' else 'pending']+=1
    final['institutions_summary']=summary
    final['review_queue']=[]
    for r in man['records']:
        v=final['results'].get(r['key'],{})
        if v.get('state') not in ('review','error',None):continue
        if v.get('blocked'):continue
        final['review_queue'].append({'key':r['key'],'institution':r['institution'],'artist':r['artist'],'title':r['title'],'tier':r.get('monitor_tier','institutional'),'state':v.get('state','pending'),'reason':v.get('reason','Pendiente de primera consulta'),'source':v.get('source') or r['evidence'],'source_changed':bool(v.get('source_changed'))})
    final['review_queue'].sort(key=lambda row:(not row['source_changed'],row['state']!='error',row['institution'],row['artist'],row['title']))
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(final,ensure_ascii=False,separators=(',',':'))+'\n');temp.replace(path)
    from collections import Counter
    print(Counter(x['state'] for x in final['results'].values()),flush=True)
    print('Reacreditación fuera del censo de referencia:',final['candidate_summary'],flush=True)
    for key in metadata['rules']:
        print(key,dict(Counter(out[r['key']]['state'] for r in man['records'] if r['rule']==key and r['key'] in out)),flush=True)
if __name__=='__main__':main()
