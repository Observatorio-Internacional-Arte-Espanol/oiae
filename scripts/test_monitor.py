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
