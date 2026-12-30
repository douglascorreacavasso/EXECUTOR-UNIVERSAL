import copy,hashlib,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from executor_universal.sandbox_artifacts import SandboxArtifacts
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(os.name=="posix","sandbox POSIX")
class D11(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"sandbox";self.root.mkdir(mode=0o700);self.text="texto de teste\n"
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["sandbox.text.create"];self.m["allowed_effects"]=["sandbox_write"]
        self.m["criteria"]=[{"predicate_id":"sandbox.text.created","arguments":{"name":"out.txt","sha256":hashlib.sha256(self.text.encode()).hexdigest(),"max_bytes":64}}]
        self.db=self.p/"journal.db"
    def store(self):
        s=SandboxArtifacts(self.db,self.root,self.m);self.addCleanup(s.close);return s
    def test_real_create_replay_and_rollback(self):
        s=SandboxArtifacts(self.db,self.root,self.m)
        try:
            a=s.create("task-001",self.text,approved=True)
            self.assertEqual((a["state"],(self.root/"out.txt").read_text()),("created",self.text))
            self.assertEqual(s.create("task-001",self.text,approved=True),a)
        finally:s.close()
        s=self.store()
        r=s.rollback("task-001",approved=True)
        self.assertEqual(r["state"],"rolled_back");self.assertFalse((self.root/"out.txt").exists())
        self.assertEqual(s.rollback("task-001",approved=True),r)
        self.assertEqual(s.create("task-001",self.text,approved=True)["state"],"rolled_back")
    def test_preexisting_file_untouched(self):
        (self.root/"out.txt").write_text("preexisting")
        s=self.store();self.assertEqual(s.create("task-001",self.text,approved=True)["state"],"blocked")
        with self.assertRaises(PermissionError):s.rollback("task-001",approved=True)
        self.assertEqual((self.root/"out.txt").read_text(),"preexisting")
    def test_grant_approval_and_content(self):
        s=self.store()
        for tid,txt,approved in [("task-001",self.text,False),("task-002",self.text,True),("task-001","other",True)]:
            with self.assertRaises(PermissionError):s.create(tid,txt,approved=approved)
        self.assertEqual(list(self.root.iterdir()),[])
    def test_drift_and_hardlink_refused(self):
        s=self.store();s.create("task-001",self.text,approved=True)
        f=self.root/"out.txt";os.link(f,self.root/"linked.txt")
        with self.assertRaises(PermissionError):s.rollback("task-001",approved=True)
        (self.root/"linked.txt").unlink();f.write_text("changed")
        with self.assertRaises(PermissionError):s.rollback("task-001",approved=True)
        with self.assertRaises(PermissionError):s.create("task-001",self.text,approved=True)
        self.assertEqual(f.read_text(),"changed")
    def test_symlink_destination_not_followed(self):
        target=self.p/"outside.txt";target.write_text("outside")
        (self.root/"out.txt").symlink_to(target)
        s=self.store();self.assertEqual(s.create("task-001",self.text,approved=True)["state"],"blocked")
        self.assertEqual(target.read_text(),"outside")
    def test_private_root_and_binding(self):
        self.root.chmod(0o755)
        with self.assertRaises(PermissionError):SandboxArtifacts(self.db,self.root,self.m)
        self.root.chmod(0o700);s=SandboxArtifacts(self.db,self.root,self.m);s.close()
        other=self.p/"other";other.mkdir(mode=0o700)
        with self.assertRaises(PermissionError):SandboxArtifacts(self.db,other,self.m)
        with self.assertRaises(ValueError):SandboxArtifacts(self.root/"inside.db",self.root,self.m)
    def test_fault_during_write_uncertain_no_retry(self):
        s=self.store()
        with patch("executor_universal.sandbox_artifacts.os.write",side_effect=OSError("falha injetada")):
            with self.assertRaises(OSError):s.create("task-001",self.text,approved=True)
        self.assertEqual(s.report("task-001")["state"],"uncertain")
        self.assertEqual(s.create("task-001",self.text,approved=True)["state"],"uncertain")
        with self.assertRaises(PermissionError):s.rollback("task-001",approved=True)
        self.assertEqual((self.root/"out.txt").read_bytes(),b"")
    def test_invalid_policy_and_traversal(self):
        self.m["criteria"][0]["arguments"]["name"]="../outside.txt"
        with self.assertRaises(PermissionError):SandboxArtifacts(self.db,self.root,self.m)
        self.m["criteria"][0]["arguments"]["name"]="out.txt";self.m["allowed_effects"]=["read_only"]
        with self.assertRaises(PermissionError):SandboxArtifacts(self.db,self.root,self.m)
    def test_replaced_file_rollback_refused(self):
        s=self.store();s.create("task-001",self.text,approved=True)
        f=self.root/"out.txt";f.rename(self.root/"old.txt")
        f.write_text(self.text);f.chmod(0o600)
        with self.assertRaises(PermissionError):s.rollback("task-001",approved=True)
        self.assertTrue(f.exists())
