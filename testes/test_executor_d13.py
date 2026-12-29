import copy,hashlib,json,os,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
import test_executor_d11 as prior
from executor_universal.sandbox_artifacts import SandboxArtifacts
ROOT=Path(__file__).resolve().parents[1]
# Real child termination (os._exit), no cleanup. Only temporary test sandbox.
CHILD="""import json,os,sys
from executor_universal.sandbox_artifacts import SandboxArtifacts
from unittest.mock import patch
config=json.loads(sys.argv[1]);s=SandboxArtifacts(config["db"],config["root"],config["mission"])
mode=config["mode"];real_fsync=os.fsync;real_write=os.write
def fsync(fd):
    real_fsync(fd)
    if fd==s.fd:os._exit(73)
def write(fd,data):
    real_write(fd,data[:1]);os._exit(74)
if mode=="create":
    with patch("executor_universal.sandbox_artifacts.os.fsync",side_effect=fsync):
        s.create("task-001",config["text"],approved=True)
elif mode=="partial":
    with patch("executor_universal.sandbox_artifacts.os.write",side_effect=write):
        s.create("task-001",config["text"],approved=True)
elif mode=="rollback":
    with patch("executor_universal.sandbox_artifacts.os.fsync",side_effect=fsync):
        s.rollback("task-001",approved=True)
sys.exit(99)
"""

@unittest.skipUnless(os.name=="posix","sandbox POSIX")
class D13(unittest.TestCase):
    setUp=prior.D11.setUp
    store=prior.D11.store
    def child(self,mode):
        c={"db":str(self.db),"root":str(self.root),"mission":self.m,"mode":mode,"text":self.text}
        r=subprocess.run([sys.executable,"-c",CHILD,json.dumps(c)],cwd=ROOT,env={**os.environ,"PYTHONPATH":str(ROOT/"programa")},capture_output=True,timeout=15)
        self.assertEqual(r.returncode,74 if mode=="partial" else 73,r.stderr.decode())
    def group(self):
        a=copy.deepcopy(self.m["criteria"][0]);a["arguments"]["name"]="other.txt";self.m["criteria"].append(a)
        s=self.store();s.create("task-001",self.text,approved=True);s.create("task-002",self.text,approved=True);return s
    def test_batch_preview_reversal_and_replay(self):
        s=self.group();tasks=["task-002","task-001"];plan=s.preview_rollback(tasks)
        self.assertTrue(plan["ready"]);self.assertEqual(len(list(self.root.iterdir())),2)
        with self.assertRaises(PermissionError):s.rollback_batch(tasks,plan["plan_sha256"])
        r=s.rollback_batch(tasks,plan["plan_sha256"],approved=True)
        self.assertEqual((r["status"],r["completed"],r["atomic"]),("completed",tasks,False));self.assertEqual(list(self.root.iterdir()),[])
        with self.assertRaises(PermissionError):s.rollback_batch(tasks,plan["plan_sha256"],approved=True)
        p=s.preview_rollback(tasks);self.assertTrue(p["ready"])
        self.assertEqual(s.rollback_batch(tasks,p["plan_sha256"],approved=True)["status"],"completed")
    def test_stale_plan_blocks_all(self):
        s=self.group();tasks=["task-001","task-002"];p=s.preview_rollback(tasks)
        (self.root/"other.txt").write_text("changed")
        with self.assertRaises(PermissionError):s.rollback_batch(tasks,p["plan_sha256"],approved=True)
        self.assertTrue((self.root/"out.txt").exists());self.assertEqual((self.root/"other.txt").read_text(),"changed")
    def test_unrecorded_duplicate_and_order(self):
        a=copy.deepcopy(self.m["criteria"][0]);a["arguments"]["name"]="other.txt";self.m["criteria"].append(a)
        s=self.store();s.create("task-001",self.text,approved=True)
        self.assertFalse(s.preview_rollback(["task-001","task-002"])["ready"])
        with self.assertRaises(ValueError):s.preview_rollback(["task-001","task-001"])
        with self.assertRaises(PermissionError):s.preview_rollback(["task-003"])
        s.create("task-002",self.text,approved=True)
        p=s.preview_rollback(["task-001","task-002"])
        with self.assertRaises(PermissionError):s.rollback_batch(["task-002","task-001"],p["plan_sha256"],approved=True)
    def test_partial_failure_stops_and_preserves_journal(self):
        s=self.group();tasks=["task-001","task-002"];p=s.preview_rollback(tasks);real=os.unlink
        def fail(name,*a,**kw):
            if name=="other.txt":raise OSError("falha controlada")
            return real(name,*a,**kw)
        with patch("executor_universal.sandbox_artifacts.os.unlink",side_effect=fail):
            r=s.rollback_batch(tasks,p["plan_sha256"],approved=True)
        self.assertEqual((r["status"],r["completed"],r["failed"]),("partial",["task-001"],"task-002"))
        self.assertTrue((self.root/"other.txt").exists());self.assertFalse((self.root/"out.txt").exists())
        self.assertEqual(s.report("task-002")["state"],"uncertain")
    def test_rolled_back_name_reused_not_touch(self):
        s=self.group();s.rollback("task-001",approved=True);(self.root/"out.txt").write_text("foreign")
        p=s.preview_rollback(["task-001","task-002"]);self.assertFalse(p["ready"])
        with self.assertRaises(PermissionError):s.rollback_batch(["task-001","task-002"],p["plan_sha256"],approved=True)
        self.assertEqual((self.root/"out.txt").read_text(),"foreign");self.assertTrue((self.root/"other.txt").exists())
    def test_real_exit_full_create_then_reconcile(self):
        self.child("create");s=self.store()
        self.assertEqual(s.report("task-001")["state"],"prepared")
        self.assertEqual(s.inspect_recovery("task-001")["observation"],"verified")
        self.assertEqual(s.reconcile("task-001",approved=True,confirmed_stopped=True)["journal"]["state"],"created")
        self.assertEqual(s.rollback("task-001",approved=True)["state"],"rolled_back")
    def test_real_exit_partial_create_stays_uncertain(self):
        self.child("partial");s=self.store();r=s.reconcile("task-001",approved=True,confirmed_stopped=True)
        self.assertEqual((r["observation"],r["reconciled"],r["journal"]["state"]),("mismatch",False,"prepared"))
        self.assertEqual((self.root/"out.txt").stat().st_size,1)
    def test_real_exit_after_unlink_reconcile(self):
        s=SandboxArtifacts(self.db,self.root,self.m);s.create("task-001",self.text,approved=True);s.close()
        self.child("rollback");s=self.store()
        self.assertEqual(s.report("task-001")["state"],"rollback_pending")
        self.assertEqual(s.reconcile("task-001",approved=True,confirmed_stopped=True)["journal"]["state"],"rolled_back")
        self.assertFalse((self.root/"out.txt").exists())
