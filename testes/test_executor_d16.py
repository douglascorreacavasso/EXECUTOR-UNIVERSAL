"""D16: validadores locais da política estrita mantêm metas coerentes."""
import json,tempfile,unittest
from pathlib import Path
from executor_universal.core import Executor
from executor_universal.static_grants import StaticGrants

class D16(unittest.TestCase):
    def setUp(self):
        self.m=json.loads((Path(__file__).resolve().parents[1]/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.stat","files.sha256","files.text_count"]
        self.m["criteria"]=[{"predicate_id":"files.sha256.equals","arguments":{"path":"a.txt","sha256":"a"*64}},
                            {"predicate_id":"files.sha256.equals","arguments":{"path":"a.txt","sha256":"b"*64}}]

    def test_contradictory_hashes_refused_before_database_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);db=p/"e.db"
            with self.assertRaises(PermissionError):Executor(db,p,self.m,strict_static=True)
            self.assertFalse(db.exists())

    def test_unicode_necessary_bytes_refused(self):
        self.m["criteria"]=[{"predicate_id":"files.stat.size_at_most","arguments":{"path":"a.txt","max_bytes":3}},
                            {"predicate_id":"files.text_count.at_least","arguments":{"path":"a.txt","needle":"é","min_count":2}}]
        with self.assertRaises(PermissionError):StaticGrants(self.m)

    def test_same_hash_redundant_or_different_paths_valid(self):
        self.m["criteria"][1]["arguments"]["path"]="b.txt"
        self.assertEqual(StaticGrants(self.m).capabilities(),{"files.sha256"})
        self.m["criteria"][1]["arguments"]=self.m["criteria"][0]["arguments"].copy()
        self.assertEqual(StaticGrants(self.m).capabilities(),{"files.sha256"})
