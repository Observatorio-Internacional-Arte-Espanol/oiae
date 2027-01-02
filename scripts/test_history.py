import copy, datetime as dt, json, tempfile, unittest
from pathlib import Path
from oiae_history import check_feed,save_cut,load,digest
NOW=dt.datetime(2027,1,2,12,tzinfo=dt.timezone.utc)
MAN={"schema":1,"baseline":"2027-01-01","total":1,"target":1,"records":[{"key":"a"}],"candidate_records":[{"key":"b"}]}
FEED={"schema":1,"baseline":"2027-01-01","total":1,"target":1,"generated_at":"2027-01-02T10:00:00+00:00","results":{"a":{"state":"confirmed","attempted":"2027-01-02"}},"candidate_results":{"b":{"state":"review","attempted":"2027-01-02"}}}
CUT={"schema":1,"date":"2027-01-02","source":"live","method":"2.0","totals":{"works":1,"artists":1,"countries":1,"venues":1,"types":{"coleccion":0,"publico":1,"temporal":0}},"artists":[{"id":"art","name":"Artista","score":12.5,"works":1}],"countries":[{"id":"X","works":1}],"venues":[{"id":"s","works":1}],"periods":[{"id":"barroco","works":1}],"universe":[{"key":"a","authors":["art"],"type":"publico","location":"Calle","url":"https://example.org/a"},{"key":"b","authors":["art"],"type":"coleccion"}],"authorRegistry":[{"id":"art"}],"active":[["a","2027-01-02","confirmed","","Calle"]]}
class HistoryTest(unittest.TestCase):
    def test_complete_run(self):
        day,outcomes,n=check_feed(FEED,MAN,NOW)
        self.assertEqual((day,outcomes,n),("2027-01-02",{"confirmed":1,"review":1},2))
    def test_partial_run(self):
        f=copy.deepcopy(FEED);f["candidate_results"]={}
        with self.assertRaises(ValueError):check_feed(f,MAN,NOW)
    def test_mixed_dates(self):
        f=copy.deepcopy(FEED);f["candidate_results"]["b"]["attempted"]="2027-01-01"
        with self.assertRaises(ValueError):check_feed(f,MAN,NOW)
    def test_stale(self):
        with self.assertRaises(ValueError):check_feed(FEED,MAN,NOW+dt.timedelta(days=3))
    def test_same_day_is_one_entry_and_later_day_preserves_history(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);day,outcomes,n=check_feed(FEED,MAN,NOW)
            entry=save_cut(p,CUT,FEED,day,outcomes,n)
            entry2=save_cut(p,CUT,FEED,day,outcomes,n)
            self.assertEqual(entry,entry2)
            daily=load(p/entry["file"]);self.assertEqual(daily["active"],[["a",day,"confirmed"]]);self.assertEqual(digest(daily),entry["sha256"])
            self.assertEqual(len(load(p/"history.json")["entries"]),1)
            f=copy.deepcopy(FEED);f["generated_at"]="2027-01-03T10:00:00+00:00"
            c=copy.deepcopy(CUT);c["date"]="2027-01-03"
            e=save_cut(p,c,f,c["date"],outcomes,n)
            self.assertEqual(len(load(p/"history.json")["entries"]),2)
            self.assertEqual(entry["inventory"],e["inventory"])
            self.assertEqual(len(list((p/"universes").glob("*.json"))),1)
    def test_registry_change(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=save_cut(p,CUT,FEED,"2027-01-02",{},2)
            c=copy.deepcopy(CUT);c["universe"][0]["location"]="Otra calle";b=save_cut(p,c,FEED,"2027-01-02",{},2)
            self.assertNotEqual(a["inventory"],b["inventory"])
    def test_inconsistent_totals(self):
        with tempfile.TemporaryDirectory() as d:
            c=copy.deepcopy(CUT);c["totals"]["works"]=2
            with self.assertRaises(ValueError):save_cut(Path(d),c,FEED,"2027-01-02",{},2)
if __name__=="__main__":unittest.main()
