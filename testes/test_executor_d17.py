"""D17: separar acesso de infraestrutura de negação da política local."""
import json,tempfile,unittest,sqlite3
from pathlib import Path
from unittest.mock import patch
from executor_universal.worker import handle
from executor_universal.wire import request,correlated

class D17(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name);self.root=self.p/"root";self.root.mkdir()
        (self.root/"a.txt").write_text("alpha")
        base=Path(__file__).resolve().parents[1]
        self.m=json.loads((base/"exemplos/mission.json").read_text())
        self.cmd=json.loads((base/"exemplos/command.json").read_text());self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
        self.conf={"mission":self.m,"db":str(self.p/"e.db"),"root":str(self.root)}
    def rpc(self,op):
        q=request(self.m,"executor",op,{"command":self.cmd})
        return q,handle(q,self.conf)
    def test_os_failure_before_adapter_open_is_unavailable(self):
        with patch("executor_universal.worker.Executor",side_effect=PermissionError(13,"fixture")):
            q,r=self.rpc("execute")
        self.assertEqual(r["status"],"unavailable")
        self.assertFalse((self.p/"e.db").exists())
        with self.assertRaises(ConnectionError):correlated(q,r)
    def test_policy_failure_stays_denied(self):
        with patch("executor_universal.worker.Executor",side_effect=PermissionError("política")):
            q,r=self.rpc("lookup")
        self.assertEqual(r["status"],"denied")
        with self.assertRaises(PermissionError):correlated(q,r)
    def test_lookup_resource_failure_not_absence_recovery_same_receipt(self):
        q,r=self.rpc("execute");entry=correlated(q,r)["entry"]
        with patch("executor_universal.worker.Executor",side_effect=PermissionError(13,"fixture")):
            q,r=self.rpc("lookup");self.assertEqual(r["status"],"unavailable")
        q,r=self.rpc("lookup");self.assertEqual(correlated(q,r)["entry"],entry)
        with sqlite3.connect(self.conf["db"]) as db:self.assertEqual(db.execute("SELECT count(*) FROM receipts").fetchone()[0],1)
