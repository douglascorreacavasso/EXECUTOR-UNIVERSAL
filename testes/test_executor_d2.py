import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from executor_universal.core import Executor

class ExecutorD2(unittest.TestCase):
    def setUp(self):
        p=Path(__file__).resolve().parents[1]
        self.m=json.loads((p/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.list","files.stat"]
        self.cmd=json.loads((p/"exemplos/command.json").read_text())
        self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.path=Path(t.name); self.root=self.path/"root"; self.root.mkdir()
        (self.root/"a.txt").write_bytes(b"abc")
        self.e=Executor(self.path/"exec.db",self.root,self.m); self.addCleanup(self.e.close)
    def stat_cmd(self, path="a.txt"):
        c=copy.deepcopy(self.cmd)
        c.update(capability="files.stat", task_id="stat", command_id="stat-command",idempotency_key="stat-idem",inputs={"path":path},
                 verifier="files.stat.receipt",postconditions=[{"predicate_id":"files.stat.receipt","arguments":{"path":path}}])
        return c
    def test_catalog(self):
        self.assertEqual(set(self.e.catalog()),{"files.list","files.stat"})
    def test_stat_real(self):
        r,v=self.e.execute(self.stat_cmd())
        self.assertEqual(r["status"],"succeeded")
        self.assertEqual(v,{"path":"a.txt","bytes":3})
    def test_lookup_no_action(self):
        cmd=self.stat_cmd()
        self.assertIsNone(self.e.lookup(cmd))
        self.assertEqual(self.e.db.execute("SELECT count(*) FROM receipts").fetchone()[0],0)
        out=self.e.execute(cmd)
        self.assertEqual(self.e.lookup(cmd),out)
    def test_dependencies_at_executor(self):
        c=self.stat_cmd(); c["depends_on"]=[self.cmd["task_id"]]
        with self.assertRaises(PermissionError): self.e.execute(c)
        self.e.execute(self.cmd)
        self.assertEqual(self.e.execute(c)[0]["status"],"succeeded")
    def test_reject_duplicate_task_different_key(self):
        cmd=self.stat_cmd(); self.e.execute(cmd)
        cmd["idempotency_key"]="different"
        with self.assertRaises(ValueError): self.e.execute(cmd)
    def test_lookup_conflict(self):
        c=self.stat_cmd(); self.e.execute(c); c["command_id"]="other"
        with self.assertRaises(ValueError): self.e.lookup(c)
    def test_stat_link_rejected(self):
        os.symlink(self.root/"a.txt",self.root/"link.txt")
        self.assertEqual(self.e.execute(self.stat_cmd("link.txt"))[0]["status"],"failed")

if __name__=="__main__": unittest.main(verbosity=2)
