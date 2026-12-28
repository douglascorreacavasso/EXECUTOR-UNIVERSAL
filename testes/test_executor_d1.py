import copy
import json
from pathlib import Path
import tempfile
import unittest
from executor_universal.core import Executor
from executor_universal.protocolo import digest, validate

class ExecutorTests(unittest.TestCase):
    def setUp(self):
        p=Path(__file__).resolve().parents[1]
        self.m=json.loads((p/"exemplos/mission.json").read_text())
        self.cmd=json.loads((p/"exemplos/command.json").read_text())
        self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.path=Path(t.name); self.root=self.path/"root"; self.root.mkdir()
        (self.root/"a.txt").write_text("alpha")
        self.db=self.path/"exec.sqlite"
        self.e=Executor(self.db,self.root,self.m); self.addCleanup(lambda:self.e.close())
    def test_real_evidence(self):
        r,e=self.e.execute(self.cmd)
        validate("result",r)
        self.assertEqual(e,{"entries":["a.txt"]})
        self.assertEqual(r["verification"]["evidence_sha256"],digest(e))
    def test_persist_and_replay(self):
        a=self.e.execute(self.cmd)
        self.e.close()
        self.e=Executor(self.db,self.root,self.m)
        self.assertEqual(a,self.e.execute(self.cmd))
    def test_reject_effect(self):
        self.cmd["effect_class"]="external_effect"
        with self.assertRaises(PermissionError): self.e.execute(self.cmd)
    def test_db_binding(self):
        another=copy.deepcopy(self.m); another["mission_id"]="other"
        with self.assertRaises(PermissionError): Executor(self.db,self.root,another)
    def test_entry_limit(self):
        (self.root/"b.txt").write_text("beta")
        self.cmd["inputs"]["max_entries"]=1
        self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
        self.assertEqual(self.e.execute(self.cmd)[0]["status"],"failed")

if __name__=="__main__": unittest.main(verbosity=2)
