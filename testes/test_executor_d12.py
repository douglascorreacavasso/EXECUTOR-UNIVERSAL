import os,unittest
from unittest.mock import patch
from executor_universal.sandbox_artifacts import SandboxArtifacts
import test_executor_d11 as prior

@unittest.skipUnless(os.name=="posix","sandbox POSIX")
class D12(unittest.TestCase):
    setUp=prior.D11.setUp
    store=prior.D11.store
    def approved(self,s,task="task-001"):
        return s.reconcile(task,approved=True,confirmed_stopped=True)
    def create_then_state(self,s,state,reason=None):
        s.create("task-001",self.text,approved=True)
        with s.db:s.db.execute("UPDATE artifacts SET state=?,reason=? WHERE task='task-001'",(state,reason))
    def test_full_write_failure_recovers_identity_real(self):
        s=self.store();real_fsync=os.fsync
        def fail_dir(fd):
            if fd==s.fd:raise OSError("falha de fsync do diretório")
            return real_fsync(fd)
        with patch("executor_universal.sandbox_artifacts.os.fsync",side_effect=fail_dir):
            with self.assertRaises(OSError):s.create("task-001",self.text,approved=True)
        self.assertEqual(s.inspect_recovery("task-001")["observation"],"verified")
        self.assertEqual(self.approved(s)["journal"]["state"],"created")
        self.assertEqual(s.rollback("task-001",approved=True)["state"],"rolled_back")
    def test_partial_write_never_adopt(self):
        s=self.store()
        with patch("executor_universal.sandbox_artifacts.os.write",side_effect=OSError("falha")):
            with self.assertRaises(OSError):s.create("task-001",self.text,approved=True)
        r=self.approved(s);self.assertEqual((r["observation"],r["reconciled"],r["journal"]["state"]),("mismatch",False,"uncertain"))
        self.assertEqual((self.root/"out.txt").read_bytes(),b"")
    def test_prepared_without_identity_never_adopt_even_matching(self):
        s=self.store()
        with patch("executor_universal.sandbox_artifacts.os.open",side_effect=OSError("falha antes da abertura")):
            with self.assertRaises(OSError):s.create("task-001",self.text,approved=True)
        f=self.root/"out.txt";f.write_text(self.text);f.chmod(0o600)
        r=self.approved(s);self.assertEqual((r["observation"],r["reconciled"]),("unproven",False))
        self.assertEqual(f.read_text(),self.text)
    def test_prepared_absent_closes_without_retry(self):
        s=self.store()
        with patch("executor_universal.sandbox_artifacts.os.open",side_effect=OSError("falha antes da abertura")):
            with self.assertRaises(OSError):s.create("task-001",self.text,approved=True)
        r=self.approved(s);self.assertEqual((r["observation"],r["journal"]["state"]),("absent","abandoned"))
        self.assertEqual(s.create("task-001",self.text,approved=True)["state"],"abandoned")
        self.assertFalse((self.root/"out.txt").exists())
    def test_rollback_dir_fsync_failure_absent_recovers(self):
        s=self.store();s.create("task-001",self.text,approved=True)
        with patch("executor_universal.sandbox_artifacts.os.fsync",side_effect=OSError("falha dir fsync")):
            with self.assertRaises(OSError):s.rollback("task-001",approved=True)
        self.assertFalse((self.root/"out.txt").exists())
        self.assertEqual(self.approved(s)["journal"]["state"],"rolled_back")
    def test_rollback_failed_before_unlink_reopens_without_deleting(self):
        s=self.store();s.create("task-001",self.text,approved=True)
        with patch("executor_universal.sandbox_artifacts.os.unlink",side_effect=OSError("falha unlink")):
            with self.assertRaises(OSError):s.rollback("task-001",approved=True)
        self.assertEqual(self.approved(s)["journal"]["state"],"created")
        self.assertTrue((self.root/"out.txt").exists())
        self.assertEqual(s.rollback("task-001",approved=True)["state"],"rolled_back")
    def test_replaced_or_linked_refused(self):
        s=self.store();self.create_then_state(s,"rollback_pending")
        f=self.root/"out.txt";f.rename(self.root/"old.txt");f.write_text(self.text);f.chmod(0o600)
        self.assertFalse(self.approved(s)["reconciled"]);self.assertTrue(f.exists())
    def test_confirmation_and_valid_state_required(self):
        s=self.store();self.create_then_state(s,"prepared")
        for kwargs in ({},{"approved":True},{"confirmed_stopped":True}):
            with self.assertRaises(PermissionError):s.reconcile("task-001",**kwargs)
        self.assertTrue(self.approved(s)["reconciled"])
        with self.assertRaises(PermissionError):self.approved(s)

class WindowsLabGate(unittest.TestCase):
    def setUp(self):
        import importlib.util
        from pathlib import Path
        path=Path(__file__).resolve().parents[1]/"exemplos/windows_d12_lab.py"
        spec=importlib.util.spec_from_file_location("windows_d12_lab",path)
        self.lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.lab)
    def test_no_approval_no_subprocess(self):
        with patch.object(self.lab.subprocess,"run") as run:
            with self.assertRaises(PermissionError):self.lab.run_labs()
            run.assert_not_called()
    @unittest.skipIf(os.name=="nt","teste do bloqueio fora do Windows")
    def test_non_windows_no_native_claim(self):
        with patch.object(self.lab.subprocess,"run") as run:
            with self.assertRaises(RuntimeError):self.lab.run_labs(approved=True)
            run.assert_not_called()
