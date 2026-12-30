import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from executor_universal.core import Executor
from executor_universal.static_grants import StaticGrants
from executor_universal.windows_mission import WindowsMissionProbe
from test_executor_d9 import Double
ROOT=Path(__file__).resolve().parents[1]
class D10(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"root";self.root.mkdir();(self.root/"a.txt").write_bytes(b"one\ntwo");(self.root/"b.txt").write_bytes(b"secret")
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.sha256","files.stat","files.list"]
        self.m["criteria"]=[{"predicate_id":"files.sha256.equals","arguments":{"path":"a.txt","sha256":hashlib.sha256(b"one\ntwo").hexdigest()}},
                            {"predicate_id":"files.stat.size_at_most","arguments":{"path":"a.txt","max_bytes":7}}]
        self.c=json.loads((ROOT/"exemplos/command.json").read_text())
    def cmd(self,cap="files.sha256",tid="task-001",name="a.txt"):
        c=copy.deepcopy(self.c);inputs={"path":name}
        c.update(task_id=tid,command_id="cmd-"+tid,idempotency_key="idem-"+tid,capability=cap,inputs=inputs,verifier=cap+".receipt",
                 postconditions=[{"predicate_id":cap+".receipt","arguments":inputs}],depends_on=[])
        return c
    def executor(self,strict=True,name="e.db"):
        e=Executor(self.p/name,self.root,self.m,strict_static=strict);self.addCleanup(e.close);return e
    def test_strict_posix_real_and_replay(self):
        e=self.executor();c=self.cmd()
        r,v=e.execute(c)
        self.assertEqual((r["status"],v["sha256"]),( "succeeded",self.m["criteria"][0]["arguments"]["sha256"]))
        self.assertEqual(e.execute(c),(r,v));self.assertEqual(e.lookup(c),(r,v))
        self.assertEqual(e.execute(self.cmd("files.stat","task-002"))[0]["status"],"succeeded")
        self.assertEqual(set(e.catalog()),{"files.sha256","files.stat"})
    def test_strict_scope_path_task_denied_before_receipts(self):
        e=self.executor()
        for c in [self.cmd(name="b.txt"),self.cmd(tid="task-003"),self.cmd("files.stat"),self.cmd()]:
            if c==self.cmd():c["scope"]["project_id"]="other"
            with self.assertRaises(PermissionError):e.execute(c)
        self.assertEqual(e.db.execute("SELECT count(*) FROM receipts").fetchone()[0],0)
    def test_threshold_mismatch_no_success(self):
        self.m["criteria"][0]["arguments"]["sha256"]="0"*64;self.m["criteria"][1]["arguments"]["max_bytes"]=6
        e=self.executor()
        for c in [self.cmd(),self.cmd("files.stat","task-002")]:
            r,v=e.execute(c);self.assertEqual((r["status"],v),("failed",None))
    def test_binding_prevents_profile_change(self):
        e=Executor(self.p/"binding.db",self.root,self.m);e.close()
        with self.assertRaises(PermissionError):Executor(self.p/"binding.db",self.root,self.m,strict_static=True)
    def test_unknown_and_dynamic_refused(self):
        self.m["criteria"]=[{"predicate_id":"files.locate_sha256","arguments":{"sha256":"0"*64,"max_candidates":2}}]
        with self.assertRaises(PermissionError):StaticGrants(self.m)
    def test_windows_probe_authorization_double(self):
        b=Double();probe=WindowsMissionProbe(self.m,"root",(10,20),api=b)
        with self.assertRaises(PermissionError):probe.observe(self.cmd(name="b.txt"))
        self.assertEqual(b.opened,[])
        result=probe.observe(self.cmd())
        self.assertTrue(result["candidate"] and result["criterion_met"])
        self.assertNotIn("receipt",result)
        self.assertEqual(b.closed,[1,2])
    def test_windows_probe_mismatch_and_deps(self):
        b=Double();self.m["criteria"][0]["arguments"]["sha256"]="0"*64
        probe=WindowsMissionProbe(self.m,"root",(10,20),api=b)
        self.assertFalse(probe.observe(self.cmd())["criterion_met"])
        c=self.cmd("files.stat","task-002");c["depends_on"]=["task-001"]
        with self.assertRaises(PermissionError):probe.observe(c)
        self.assertEqual(len(b.opened),2)
