"""Archive one genuine full OIAE monitor cut using the web's actual index engine.
No synthetic dates, no backfilling, no external requests during capture."""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, os, re, tempfile
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
MADRID=ZoneInfo("Europe/Madrid")
STATES={"confirmed","review","error","off_view","ended"}
DAY=re.compile(r"^\d{4}-\d{2}-\d{2}$")

def canonical(data):
    return json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
def digest(data):
    return hashlib.sha256(canonical(data)).hexdigest()
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))
def atomic_write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,mode="wb",delete=False) as f:
        name=f.name;f.write(canonical(data)+b"\n")
    try:os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def check_feed(feed,manifest,now=None):
    """Reject partial, stale or mixed runs, including pre-monitor seed."""
    now=now or dt.datetime.now(dt.timezone.utc)
    if feed.get("schema")!=1 or feed.get("baseline")!=manifest.get("baseline") or feed.get("total")!=manifest.get("total") or feed.get("target")!=manifest.get("target"):
        raise ValueError("Monitor incompatible con el manifiesto")
    if not feed.get("generated_at"):raise ValueError("No hay ejecución real del monitor")
    generated=dt.datetime.fromisoformat(feed["generated_at"].replace("Z","+00:00"))
    if generated.tzinfo is None or generated>now+dt.timedelta(minutes=5) or generated<now-dt.timedelta(days=2):raise ValueError("Fecha de generación no vigente")
    outcomes=Counter();days=set();expected=0
    for group,field in (("records","results"),("candidate_records","candidate_results")):
        records=manifest.get(group,[]);results=feed.get(field,{})
        keys={r["key"] for r in records}
        if len(keys)!=len(records) or set(results)!=keys:raise ValueError("Ejecución incompleta o manifiesto distinto")
        expected+=len(keys)
        for key in keys:
            r=results[key];state=r.get("state");attempt=r.get("attempted")
            if state not in STATES or not isinstance(attempt,str) or not DAY.fullmatch(attempt):raise ValueError(f"Resultado no válido: {key}")
            dt.date.fromisoformat(attempt)
            days.add(attempt);outcomes[state]+=1
    if not expected or len(days)!=1:raise ValueError("Las consultas pertenecen a distintas fechas")
    day=days.pop();attempt_date=dt.date.fromisoformat(day);end_date=generated.astimezone(MADRID).date()
    if not 0<=(end_date-attempt_date).days<=1:raise ValueError("La fecha de revisión no coincide con la generación")
    return day,dict(outcomes),expected

def browser_capture(index, feed, day):
    # Playwright is installed by the existing daily monitor job.
    from playwright.sync_api import sync_playwright
    local=dt.datetime.combine(dt.date.fromisoformat(day),dt.time(23,59),MADRID)
    fixed=int(local.timestamp()*1000)
    init=f"""window.OIAECaptureMode=true;
      (()=>{{const NativeDate=Date;class CaptureDate extends NativeDate{{
        constructor(...args){{super(...(args.length?args:[{fixed}]))}}
        static now(){{return {fixed}}}
      }}window.Date=CaptureDate;}})();"""
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        try:
            page=browser.new_page(timezone_id="Europe/Madrid")
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.route(re.compile(r"^https?://"),lambda route:route.abort())
            page.add_init_script(init)
            page.goto(index.resolve().as_uri(),wait_until="domcontentloaded",timeout=60000)
            page.wait_for_function("window.OIAEArtists && window.OIAEAtlas && window.OIAEArtists.captureSnapshot",timeout=60000)
            if not page.evaluate("(feed)=>window.OIAEAtlas.applyMonitor(feed)",feed):
                raise ValueError("El sitio rechazó el resultado del monitor")
            cut=page.evaluate("window.OIAEArtists.captureSnapshot('live')")
            if errors:raise ValueError("Error en el motor web: "+errors[0][:300])
            if cut.get("date")!=day:raise ValueError("Fecha discordante en el motor web")
            return cut
        finally:browser.close()

def validate_cut(cut,day):
    if cut.get("schema")!=1 or cut.get("date")!=day or cut.get("source")!="live" or not cut.get("method"):
        raise ValueError("Corte web no válido")
    universe=cut["universe"];authors=cut["authorRegistry"];active=cut["active"];totals=cut["totals"]
    keys={r["key"]:r for r in universe};ids={r["id"] for r in authors}
    active_keys=[r[0] for r in active]
    if len(keys)!=len(universe) or len(active_keys)!=len(set(active_keys)) or not set(active_keys)<=keys.keys():
        raise ValueError("Registro de obras inconsistente")
    if totals["works"]!=len(active) or totals["artists"]!=len(cut["artists"]) or sum(totals["types"].values())!=len(active):
        raise ValueError("Totales inconsistentes")
    if totals["countries"]!=len(cut["countries"]) or totals["venues"]!=len(cut["venues"]):
        raise ValueError("Geografía inconsistente")
    by_mode=Counter(keys[k]["type"] for k in active_keys)
    if any(by_mode[k]!=v for k,v in totals["types"].items()):raise ValueError("Modalidades inconsistentes")
    artist_ids={r["id"] for r in cut["artists"]}
    if len(artist_ids)!=len(cut["artists"]) or not artist_ids<=ids:
        raise ValueError("Artistas inconsistentes")
    if {a for k in active_keys for a in keys[k]["authors"]}!=artist_ids:
        raise ValueError("Autorías inconsistentes")
    if any(not isinstance(a["score"],(int,float)) or not 0<a["score"]<100 or a["works"]<1 for a in cut["artists"]):
        raise ValueError("Índice inconsistente")
    return keys

def save_cut(folder,cut,feed,day,outcomes,attempts):
    keys=validate_cut(cut,day)
    folder=Path(folder);idxpath=folder/"history.json"
    index=load(idxpath) if idxpath.exists() else {"schema":1,"entries":[]}
    if index.get("schema")!=1 or not isinstance(index.get("entries"),list):raise ValueError("Archivo previo incompatible")
    prior=next((x for x in index["entries"] if x.get("date")==day),None)
    generated=feed["generated_at"]
    if prior and dt.datetime.fromisoformat(prior["generated_at"].replace("Z","+00:00"))>dt.datetime.fromisoformat(generated.replace("Z","+00:00")):
        return prior
    universe={"schema":1,"works":cut["universe"],"artists":cut["authorRegistry"]}
    revision=digest(universe);universe_file="universes/"+revision+".json"
    universe_path=folder/universe_file
    if universe_path.exists():
        if digest(load(universe_path))!=revision:raise ValueError("Universo histórico alterado")
    else:atomic_write(universe_path,universe)
    # Store only daily facts, avoid replicating original title/source/location when unchanged.
    active=[]
    for row in cut["active"]:
        k,checked,state,source,location=row
        original=keys[k]
        source=source if source and source not in (original.get("url"),original.get("evidence")) else ""
        location=location if location and location!=original.get("location") else ""
        active.append([k,checked,state,source,location] if location else [k,checked,state,source] if source else [k,checked,state])
    daily={k:v for k,v in cut.items() if k not in ("universe","authorRegistry","source","active")}
    # Retain decisive negatives and inconclusive outcomes for records excluded from
    # the current cut. These are observations, not proof of physical absence.
    active_keys={r[0] for r in active}
    excluded=[]
    for group in ("results","candidate_results"):
        for key,r in feed.get(group,{}).items():
            if key not in active_keys:
                excluded.append([key,r.get("state",""),r.get("last_confirmed","") or "",bool(r.get("blocked",False)),r.get("source","") or ""] if r.get("state") in ("off_view","ended") else [key,r.get("state",""),r.get("last_confirmed","") or "",bool(r.get("blocked",False))])
    daily.update(source="monitor",inventory=revision,universe_file=universe_file,active=active,excluded=sorted(excluded,key=lambda r:r[0]),generated_at=generated,attempts=attempts,outcomes=outcomes,monitor_sha256=digest(feed))
    filepath="daily/"+day+".json"
    entry={"date":day,"file":filepath,"generated_at":generated,"method":cut["method"],"inventory":revision,"totals":cut["totals"],"attempts":attempts,"outcomes":outcomes,"countries":{r["id"]:r["works"] for r in cut["countries"]},"periods":{r["id"]:r["works"] for r in cut["periods"]},"sha256":digest(daily)}
    atomic_write(folder/filepath,daily)
    index["entries"]=sorted([r for r in index["entries"] if r["date"]!=day]+[entry],key=lambda r:r["date"])
    atomic_write(idxpath,index)
    return entry

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    args=parser.parse_args();root=args.root.resolve()
    feed=load(root/"data/monitor-status.json");manifest=load(root/"data/monitor-manifest.json")
    day,outcomes,attempts=check_feed(feed,manifest)
    cut=browser_capture(root/"index.html",feed,day)
    entry=save_cut(root/"data/intelligence",cut,feed,day,outcomes,attempts)
    print(f"Corte archivado {day}: {entry['totals']['works']} obras, {entry['totals']['artists']} artistas, {attempts} consultas; universo {entry['inventory'][:12]}")
if __name__=="__main__":main()
