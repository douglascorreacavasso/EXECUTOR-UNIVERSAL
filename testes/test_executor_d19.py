"""D19: validar cronologia, retorno sem prova e telemetria antes de persistir."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from executor_universal.core import Executor
from executor_universal.experience import OperationalExecutor
from executor_universal.protocolo import canonical,digest

class D19(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"root";self.root.mkdir();(self.root/"a.txt").write_text("alpha")
        base=Path(__file__).resolve().parents[1]
        self.m=json.loads((base/"exemplos/mission.json").read_text());self.m["budget"]["max_tasks"]=2
        self.c=json.loads((base/"exemplos/command.json").read_text());self.c["postconditions"][0]["arguments"]=self.c["inputs"].copy()
        self.e=Executor(self.p/"e.db",self.root,self.m);self.addCleanup(self.e.close)
    def alter(self,r,e):
        with self.e.db:self.e.db.execute("UPDATE receipts SET receipt=?,evidence=?",(canonical(r),canonical(e) if e is not None else None))
    def predecessor(self):
        c=copy.deepcopy(self.c);c.update(task_id="child",command_id="child-command",idempotency_key="child-key",depends_on=[self.c["task_id"]]);return c
    def reversed(self):
        r,e=self.e.execute(self.c);r.update(started_at="2026-12-29T10:00:01Z",ended_at="2026-12-29T10:00:00Z");return r,e
    def test_reversed_receipt_replay_and_lookup_refused(self):
        self.alter(*self.reversed())
        with patch.object(self.e,"_observe",side_effect=AssertionError("sem replay")):
            with self.assertRaises(ValueError):self.e.lookup(self.c)
            with self.assertRaises(ValueError):self.e.execute(self.c)
    def test_reversed_predecessor_never_unlocks(self):
        self.alter(*self.reversed())
        with self.assertRaises(PermissionError):self.e.execute(self.predecessor())
    def test_clock_reversal_not_persisted_as_receipt(self):
        with patch("executor_universal.core.utc",side_effect=["2026-12-29T10:00:01Z","2026-12-29T10:00:00Z"]):
            with self.assertRaises(ValueError):self.e.execute(self.c)
        self.assertEqual(self.e.db.execute("SELECT count(*) FROM receipts").fetchone()[0],0)
        self.assertEqual(self.e.execute(self.c)[0]["status"],"succeeded")
    def test_failed_receipt_with_positive_checks_refused(self):
        r,e=self.e.execute(self.c);r.update(status="failed",effect_status="none");r["verification"]["status"]="failed";self.alter(r,None)
        with self.assertRaises(ValueError):self.e.lookup(self.c)
    def test_telemetry_does_not_learn_rehashed_impossible_observation(self):
        r,e=self.e.execute(self.c);e={"entries":["a.txt","a.txt"]};h=digest(e);r["verification"].update(evidence_sha256=h,checks=[{"predicate_id":self.c["verifier"],"passed":True,"evidence_ref":"sha256:"+h}])
        op=OperationalExecutor(self.p/"op.db",self.root,self.m,self.p/"l.db");self.addCleanup(op.close)
        with self.assertRaises(ValueError):op._observe(self.c,(r,e))
        self.assertEqual(op.db.execute("SELECT count(*) FROM observations").fetchone()[0],0)
    def test_failed_telemetry_does_not_learn_unknown(self):
        r,e=self.e.execute(self.c);r.update(status="uncertain",effect_status="unknown",verification={"verifier":self.c["verifier"],"status":"inconclusive","checks":[]})
        op=OperationalExecutor(self.p/"op.db",self.root,self.m,self.p/"l.db");self.addCleanup(op.close)
        with self.assertRaises(ValueError):op._observe(self.c,(r,None))
        self.assertEqual(op.db.execute("SELECT count(*) FROM observations").fetchone()[0],0)
