import copy
import json
from pathlib import Path
import tempfile
import unittest
from executor_universal.worker import handle
from executor_universal.wire import request,correlated
from executor_universal.protocolo import digest

ROOT=Path(__file__).resolve().parents[1]
class D4(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        p=Path(t.name);root=p/"root";root.mkdir();(root/"a.txt").write_text("data")
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text())
        self.config={"mission":self.m,"root":str(root),"db":str(p/"e.db")}
        self.cmd=json.loads((ROOT/"exemplos/command.json").read_text())
        self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
    def rpc(self,op,args):
        q=request(self.m,"executor",op,args);return correlated(q,handle(q,self.config))
    def test_catalog_authorized(self):
        self.assertEqual(set(self.rpc("catalog",{})["catalog"]),{"files.list"})
    def test_lookup_and_replay(self):
        self.assertIsNone(self.rpc("lookup",{"command":self.cmd})["entry"])
        a=self.rpc("execute",{"command":self.cmd})["entry"]
        self.assertEqual(a,self.rpc("lookup",{"command":self.cmd})["entry"])
        self.assertEqual(a,self.rpc("execute",{"command":self.cmd})["entry"])
        self.assertEqual(a["receipt"]["command_sha256"],digest(self.cmd))
    def test_deny_extra_config(self):
        with self.assertRaises(PermissionError):self.rpc("execute",{"command":self.cmd,"root":"/"})
    def test_deny_scope_inside_command(self):
        c=copy.deepcopy(self.cmd);c["scope"]["project_id"]="other"
        with self.assertRaises(PermissionError):self.rpc("execute",{"command":c})
    def test_deny_forged_envelope_mission(self):
        m=copy.deepcopy(self.m);m["scope"]["authorization_ref"]="other"
        q=request(m,"executor","catalog",{})
        self.assertEqual(handle(q,self.config)["status"],"denied")
    def test_unknown_worker_operation(self):
        with self.assertRaises(PermissionError):self.rpc("translate",{})
    def test_manifest(self):
        import hashlib
        manifest=json.loads((ROOT/"contratos/MANIFEST-D4.json").read_text())
        for n,h in manifest["sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT/"contratos"/n).read_bytes()).hexdigest(),h)

if __name__=="__main__":unittest.main(verbosity=2)
