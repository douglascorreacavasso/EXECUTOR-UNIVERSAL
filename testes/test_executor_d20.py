"""D20: política estática deve verificar também provas dos predecessores."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from executor_universal.core import Executor
from executor_universal.protocolo import canonical,digest
from executor_universal.wire import request,correlated
from executor_universal.worker import handle

class D20(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"root";self.root.mkdir();(self.root/"a.txt").write_bytes(b"alpha")
        m=json.loads((Path(__file__).resolve().parents[1]/"exemplos/mission.json").read_text())
        m["allowed_capabilities"]=["files.stat","files.sha256","files.text_count"]
        m["criteria"]=[{"predicate_id":"files.stat.size_is","arguments":{"path":"a.txt","bytes":5}},
                        {"predicate_id":"files.sha256.verified","arguments":{"path":"a.txt"}}]
        self.m=m
    def start(self):
        self.e=Executor(self.p/"e.db",self.root,self.m,strict_static=True);self.addCleanup(self.e.close)
    def cmd(self,n,cap,inputs,deps=()):
        v=cap+".receipt"
        return {"schema_version":"1.0.0","mission_id":self.m["mission_id"],"task_id":f"task-{n:03d}",
            "command_id":f"cmd-{n}","scope":self.m["scope"],"capability":cap,"capability_version":"1.0.0",
            "inputs":inputs,"preconditions":[{"predicate_id":"scope.root.authorized","arguments":{}}],
            "postconditions":[{"predicate_id":v,"arguments":inputs.copy()}],"verifier":v,"effect_class":"read_only",
            "timeout_seconds":30,"idempotency_key":f"key-{n}","depends_on":list(deps)}
    def child(self):return self.cmd(2,"files.sha256",{"path":"a.txt"},["task-001"])
    def count(self):return self.e.db.execute("SELECT count(*) FROM receipts").fetchone()[0]
    def alter(self,c,field,value):
        r,e=self.e.execute(c);self.assertEqual(r["status"],"succeeded")
        e[field]=value;h=digest(e)
        r["verification"].update(evidence_sha256=h,checks=[{"predicate_id":c["verifier"],"passed":True,"evidence_ref":"sha256:"+h}])
        with self.e.db:self.e.db.execute("UPDATE receipts SET receipt=?,evidence=?",(canonical(r),canonical(e)))
        with patch.object(self.e,"_observe",side_effect=AssertionError("não observar descendente")):
            with self.assertRaises(ValueError):self.e.lookup(c)
            with self.assertRaises(PermissionError):self.e.execute(self.child())
        self.assertEqual(self.count(),1)
    def test_wrong_size_cannot_unlock(self):
        self.start();self.alter(self.cmd(1,"files.stat",{"path":"a.txt"}),"bytes",4)
    def test_wrong_path_cannot_unlock(self):
        self.start();self.alter(self.cmd(1,"files.stat",{"path":"a.txt"}),"path","b.txt")
    def test_impossible_literal_count_cannot_unlock(self):
        (self.root/"a.txt").write_bytes("éé".encode())
        self.m["criteria"][0]={"predicate_id":"files.text_count.at_least","arguments":{"path":"a.txt","needle":"é","min_count":1}}
        self.start();self.alter(self.cmd(1,"files.text_count",{"path":"a.txt","needle":"é"}),"matches",3)
    def test_valid_predecessor_and_idempotence(self):
        self.start();self.e.execute(self.cmd(1,"files.stat",{"path":"a.txt"}))
        r,e=self.e.execute(self.child());self.assertEqual(r["status"],"succeeded")
        self.assertEqual(self.e.lookup(self.child()),(r,e));self.assertEqual(self.count(),2)
    def test_invalid_command_schema_rpc(self):
        self.start();c=self.cmd(1,"files.stat",{"path":"a.txt"});c["timeout_seconds"]="bad"
        cfg={"mission":self.m,"root":str(self.root),"db":str(self.p/"e.db"),"strict_static":True}
        for op in ("execute","lookup"):
            with self.subTest(op=op):
                req=request(self.m,"executor",op,{"command":c});res=handle(req,cfg)
                self.assertEqual((res["status"],res["data"]),("invalid",{}))
                with self.assertRaises(ValueError):correlated(req,res)
        self.assertEqual(self.count(),0)
