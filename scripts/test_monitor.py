import unittest, oiae_monitor as m
class Fake:
    browser=False
    def __init__(self,objects):self.objects=objects
    def fetch(self,u,kind='html'):return self.objects[u]
DAY='2027-01-01'
class MonitorTest(unittest.TestCase):
    def setUp(self):
        self.r={'key':'picpar:MP4','rule':'picasso','artist':'Pablo Picasso','title':'Autoportrait','url':'https://cep.museepicassoparis.fr/explorer/autoportrait-mp4','gallery':'Salle 1','type':'coleccion'}
    def ans(self,t):
        return m.object_page(self.r,m.Page(t,set(),self.r['url']),DAY)['state']
    def test_confirm(self):
        self.assertEqual(self.ans('Autoportrait Pablo Picasso Numéro d’inventaire MP4 Œuvre exposée Hôtel Salé, Premier étage, Salle 1 Bibliographie'), 'confirmed')
    def test_off(self):
        self.assertEqual(self.ans('Autoportrait Pablo Picasso MP4 Œuvre non exposée'), 'off_view')
    def test_missing(self):
        self.assertEqual(self.ans('Autoportrait Pablo Picasso MP4 parcours de collection'), 'review')
    def test_history(self):
        self.assertEqual(self.ans('Autoportrait Pablo Picasso MP4 Exhibition history Œuvre exposée Hôtel Salé, Salle 1, 2002'), 'review')
    def test_wrong_work(self):
        self.assertEqual(self.ans('Autoportrait Pablo Picasso MP99 Œuvre exposée Hôtel Salé, Salle 1'), 'review')
    def test_api(self):
        r={'key':'met:123','rule':'met','title':'Saint John'}
        u='https://collectionapi.metmuseum.org/public/collection/v1/objects/123'
        self.assertEqual(m.api(r,Fake({u:{'objectID':123,'title':'Saint John','GalleryNumber':'535'}}),DAY)['state'],'confirmed')
        self.assertEqual(m.api(r,Fake({u:{'objectID':123,'title':'Saint John','GalleryNumber':''}}),DAY)['state'],'review')
        self.assertEqual(m.api(r,Fake({u:m.Page('',set(),u,'HTTP 429')}),DAY)['state'],'error')
    def test_exhibition(self):
        u='https://museum.example/exhibition'
        v='https://museum.example/checklist.pdf'
        r={'start':'2026-10-04','end':'2027-01-23','title':'The Surrealist Book','artist':'Pablo Picasso','exhibition':'Modern Artists','url':u,'evidence':v,'rule':'exhibition'}
        a=m.Page('Modern Artists October 4, 2026 – January 23, 2027', {v}, u)
        b=m.Page('Modern Artists: Pablo Picasso. The Surrealist Book.',set(),v)
        self.assertEqual(m.exhibition(r,Fake({u:a,v:b}),DAY)['state'],'confirmed')
        self.assertEqual(m.exhibition(r,Fake({u:a,v:b}),'2027-01-24')['state'],'ended')
        self.assertEqual(m.exhibition(r,Fake({u:a,v:m.Page('Pablo Picasso',set(),v)}),DAY)['state'],'review')
    def test_parser(self):
        p=m.parse_html('<head><title>History</title></head><nav>On view in Gallery</nav><main><input hidden/><h1>Autoportrait</h1><p>Pablo Picasso MP4</p><p>Œuvre exposée Hôtel Salé, Salle 1</p><script>Not on view</script></main>',self.r['url'])
        self.assertEqual(m.object_page(self.r,p,DAY)['state'],'confirmed')
    def test_date(self):
        for txt in ['23 January 2027','January 23, 2027','23 janvier 2027','23.01.2027','23 de enero de 2027','2027-01-23']:
            self.assertTrue(m.date_found(txt,'2027-01-23'),txt)
if __name__=='__main__':unittest.main()

class ExpandedTest(unittest.TestCase):
    def test_detroit(self):
        r={'key':'detroit:1','rule':'detroit','title':'Still Life','artist':'Juan Gris'}
        p=m.Page('Still Life 1916 Juan Gris On View in Modern, Cubism, Level 2, North Wing',set(),'https://dia.org/collection/still-life/47166')
        self.assertEqual(m.object_page(r,p,DAY)['state'],'confirmed')
        p.text='Still Life Juan Gris Not on view'
        self.assertEqual(m.object_page(r,p,DAY)['state'],'off_view')
        p.text='Still Life Juan Gris collection of the museum'
        self.assertEqual(m.object_page(r,p,DAY)['state'],'review')
    def test_orsay(self):
        r={'key':'orsay:1','rule':'orsay','title':'Miroir mural','artist':'Antoni Gaudi'}
        p=m.Page('Miroir mural Antoni Gaudi Niveau médian, Salle 65 Display the map Artwork location',set(),'https://www.musee-orsay.fr/en/artworks/miroir-mural-121917')
        self.assertEqual(m.object_page(r,p,DAY)['state'],'confirmed')
        p.text='Miroir mural Antoni Gaudi Exhibition history Niveau médian, Salle 65 Artwork location'
        self.assertEqual(m.object_page(r,p,DAY)['state'],'review')
    def test_visitor_route(self):
        u='https://sculpturepark.art/Collections/Sculpture-Trail/Lake-Trail'
        r={'key':'oiae:1','title':'Tao II','artist':'Cristóbal Gabarrón','gallery':'Lake Trail','check_urls':[u]}
        p=m.Page('Lake Trail You will encounter works by Cristobal Gabarron. Stops on the Lake Trail Tao I Tao II Tao III Next trail',set(),u)
        self.assertEqual(m.visitor_route(r,Fake({u:p}),DAY)['state'],'confirmed')
        p.text='Lake Trail You will encounter works by Cristobal Gabarron. Stops on the Lake Trail Tao I Tao III Next trail'
        self.assertEqual(m.visitor_route(r,Fake({u:p}),DAY)['state'],'review')
    def test_route_no_confirm_history(self):
        u='https://museum.example/route';r={'key':'x:1','title':'Blue Bird','artist':'Pablo Picasso','gallery':'Main Court','check_urls':[u]}
        p=m.Page('Blue Bird Pablo Picasso Main Court was displayed in 2010',set(),u)
        self.assertEqual(m.visitor_route(r,Fake({u:p}),DAY)['state'],'review')
        p.text='Prominently displayed in Main Court is Blue Bird by Pablo Picasso'
        self.assertEqual(m.visitor_route(r,Fake({u:p}),DAY)['state'],'confirmed')
    def test_nagasaki(self):
        u='https://www.nagasaki-museum.jp/exhibition/current-exhibition'; v='https://www.nagasaki-museum.jp/archives/exhibition_post/31190';w='https://www.nagasaki-museum.jp/checklist.pdf'
        r={'key':'nagasaki:A2i0246','gallery':'Sala 5','url':w,'evidence':v}
        a=m.Page('Current exhibitions',{v},u);b=m.Page('Collection show',{w},v);c=m.Page('A2i0246',set(),w)
        self.assertEqual(m.nagasaki_list(r,Fake({u:a,v:b,w:c}),DAY)['state'],'confirmed')
        a.links=set()
        self.assertEqual(m.nagasaki_list(r,Fake({u:a,v:b,w:c}),DAY)['state'],'review')
    def test_end_only(self):
        u='https://museum.example/exhibition'
        r={'key':'x:1','title':'Blue Bird','artist':'Pablo Picasso','exhibition':'Picasso – Bacon','end':'2027-01-31','url':u,'evidence':u}
        p=m.Page('Picasso – Bacon. October 4, 2026 – January 31, 2027. Blue Bird by Pablo Picasso.',set(),u)
        self.assertEqual(m.exhibition(r,Fake({u:p}),DAY)['state'],'confirmed')
        p.text='Picasso – Bacon. January 20, 2027 – January 31, 2027. Blue Bird by Pablo Picasso.'
        self.assertEqual(m.exhibition(r,Fake({u:p}),DAY)['state'],'review')
        p.text='Picasso – Bacon. Until January 31, 2027. Blue Bird by Pablo Picasso.'
        self.assertEqual(m.exhibition(r,Fake({u:p}),DAY)['state'],'review')
        self.assertEqual(m.exhibition(r,Fake({u:p}),'2027-02-01')['state'],'ended')

class CompleteCoverageTest(unittest.TestCase):
    def test_owner_inventory(self):
        u='https://owner.example/art/minna'
        r={'key':'x:1','artist':'Jaume Plensa','title':'Minna','check_urls':[u],'location_match':'Pride Park','venue_cue':'Location:'}
        p=m.Page('Artist: Jaume Plensa Title: Minna Location: Pride Park, 1809 Meridian Avenue',set(),u)
        self.assertEqual(m.venue_inventory(r,Fake({u:p}),DAY)['state'],'confirmed')
        p.text='Artist: Jaume Plensa Title: Minna Location: Pride Park. Removed from location.'
        self.assertEqual(m.venue_inventory(r,Fake({u:p}),DAY)['state'],'review')
        p.text='Artist: Jaume Plensa Title: Another sculpture Location: Pride Park'
        self.assertEqual(m.venue_inventory(r,Fake({u:p}),DAY)['state'],'review')
    def test_secondary_never_renews(self):
        u='https://artist.example/portfolio'
        r={'key':'x:1','artist':'Jaume Plensa','title':'Minna','gallery':'Pride Park','rule':'document_watch','check_urls':[u],'evidence':u,'url':u}
        p=m.Page('Jaume Plensa Minna on view Pride Park',set(),u)
        out=m.document_watch(r,Fake({u:p}),DAY)
        self.assertEqual(out['state'],'review')
        self.assertNotIn('checked',out)
        self.assertEqual(out['observations'][0]['state'],'identity_matched')
        self.assertNotIn('text',out['observations'][0])
        m.annotate_observation_changes(out,{})
        self.assertFalse(out['source_changed'])
        p.text='Jaume Plensa Minna no longer visible Pride Park'
        upd=m.document_watch(r,Fake({u:p}),DAY)
        m.annotate_observation_changes(upd,out)
        self.assertTrue(upd['source_changed'])
        self.assertEqual(upd['state'],'review')
        self.assertTrue(upd['observations'][0]['explicit_removal_mention'])
    def test_hash_stable_after_error(self):
        a={'observations':[{'url':'https://owner.example','digest':'first'}]}
        m.annotate_observation_changes(a,{})
        b={'observations':[{'url':'https://owner.example','state':'error'}]}
        m.annotate_observation_changes(b,a)
        c={'observations':[{'url':'https://owner.example','digest':'first'}]}
        m.annotate_observation_changes(c,b)
        self.assertFalse(c['source_changed'])
    def test_broken_document(self):
        u='https://artist.example/portfolio'
        r={'key':'x:1','artist':'Jaume Plensa','title':'Minna','gallery':'Pride Park','rule':'document_watch','check_urls':[u],'evidence':u,'url':u}
        self.assertEqual(m.document_watch(r,Fake({u:m.Page('',set(),u,'HTTP 429')}),DAY)['state'],'error')
    def test_louvre_url_decoding(self):
        r={'key':'louvre:1','rule':'louvre','artist':'Pablo Picasso','title':'The Painting'}
        p=m.Page('The Painting Pablo Picasso Currently on display at the Musée du Louvre Salle 718',set(),'https://collections.louvre.fr/en/ark%3A/53355/cl010064732')
        self.assertEqual(m.object_page(r,p,DAY)['state'],'confirmed')
