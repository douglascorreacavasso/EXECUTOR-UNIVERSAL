"""D15: revalidar provas persistidas antes de replay ou dependência."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from executor_universal.core import Executor
from executor_universal.protocolo import canonical,digest

class DecisionTests(unittest.TestCase):
    def setUp(self):
        p=Path(__file__).resolve().parents[1]
        self.m=json.loads((p/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.list","files.stat"]
        self.c=json.loads((p/"exemplos/command.json").read_text())
        self.c["postconditions"][0]["arguments"]=self.c["inputs"].copy()
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name);self.root=self.p/"root";self.root.mkdir()
        (self.root/"a.txt").write_text("abc")
        self.x=Executor(self.p/"exec.db",self.root,self.m);self.addCleanup(self.x.close)

    def alter(self,field,value):
        with self.x.db:self.x.db.execute("UPDATE receipts SET "+field+"=?",(canonical(value),))

    def stat(self):
        c=copy.deepcopy(self.c)
        c.update(task_id="stat",command_id="cmd-stat",idempotency_key="idem-stat",capability="files.stat",
            inputs={"path":"a.txt"},verifier="files.stat.receipt",depends_on=[self.c["task_id"]],
            postconditions=[{"predicate_id":"files.stat.receipt","arguments":{"path":"a.txt"}}])
        return c

    def test_tampered_cache_lookup_and_replay_denied_without_observation(self):
        self.x.execute(self.c)
        self.alter("evidence",{"entries":["other.txt"]})
        with patch.object(self.x,"_observe",side_effect=AssertionError("não deve repetir")):
            with self.assertRaises(ValueError):self.x.lookup(self.c)
            with self.assertRaises(ValueError):self.x.execute(self.c)
        self.assertEqual(self.x.db.execute("SELECT count(*) FROM receipts").fetchone()[0],1)

    def test_corrupted_dependency_never_grants_dispatch(self):
        self.x.execute(self.c)
        self.alter("evidence",{"entries":["other.txt"]})
        with patch.object(self.x,"_observe",side_effect=AssertionError("não observar")):
            with self.assertRaises(PermissionError):self.x.execute(self.stat())

    def test_rehashed_but_impossible_list_refused(self):
        r,e=self.x.execute(self.c); e={"entries":["a.txt","a.txt"]}
        h=digest(e);r["verification"].update(evidence_sha256=h,checks=[{"predicate_id":self.c["verifier"],"passed":True,"evidence_ref":"sha256:"+h}])
        self.alter("receipt",r);self.alter("evidence",e)
        with self.assertRaises(ValueError):self.x.lookup(self.c)

    def test_correlated_receipt_scope_rechecked(self):
        r,e=self.x.execute(self.c);r["scope"]["project_id"]="other"
        self.alter("receipt",r)
        with self.assertRaises(ValueError):self.x.lookup(self.c)

    def test_impossible_fresh_adapter_evidence_not_success(self):
        with patch.object(self.x,"_observe",return_value={"entries":["x","x"]}):
            r,e=self.x.execute(self.c)
        self.assertEqual(r["status"],"failed");self.assertIsNone(e)

    def test_verified_original_replayed_without_new_read(self):
        out=self.x.execute(self.c)
        with patch.object(self.x,"_observe",side_effect=AssertionError("não deve repetir")):
            self.assertEqual(self.x.lookup(self.c),out)
            self.assertEqual(self.x.execute(self.c),out)

    def test_failing_receipt_replayed_without_new_read(self):
        self.c["inputs"]["max_entries"]=1;self.c["postconditions"][0]["arguments"]=self.c["inputs"].copy()
        (self.root/"b.txt").touch()
        out=self.x.execute(self.c)
        self.assertEqual(out[0]["status"],"failed")
        with patch.object(self.x,"_observe",side_effect=AssertionError("não deve repetir")):
            self.assertEqual(self.x.lookup(self.c),out)
