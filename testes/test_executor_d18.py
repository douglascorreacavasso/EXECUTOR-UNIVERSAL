"""D18: ausência da chave não é ausência de recibo da tarefa."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from executor_universal.core import Executor
from executor_universal.worker import handle
from executor_universal.wire import request
class D18(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.p=Path(tmp.name);root=self.p/"root";root.mkdir();(root/"a.txt").write_text("alpha")
        base=Path(__file__).resolve().parents[1]
        self.m=json.loads((base/"exemplos/mission.json").read_text());self.m["budget"]["max_tasks"]=3
        self.cmd=json.loads((base/"exemplos/command.json").read_text());self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
        self.e=Executor(self.p/"e.db",root,self.m);self.addCleanup(self.e.close);self.root=root
    def alt(self):
        c=copy.deepcopy(self.cmd);c["idempotency_key"]="other-key";c["command_id"]="other-command";return c
    def test_lookup_other_key_for_same_task_refused(self):
        out=self.e.execute(self.cmd)
        with self.assertRaises(ValueError):self.e.lookup(self.alt())
        self.assertEqual(self.e.lookup(self.cmd),out)
    def test_lookup_other_key_via_rpc_never_null(self):
        self.e.execute(self.cmd)
        cmd=self.alt();q=request(self.m,"executor","lookup",{"command":cmd})
        self.assertEqual(handle(q,{"mission":self.m,"db":str(self.p/"e.db"),"root":str(self.root)})["status"],"invalid")
    def test_genuine_absence_still_none(self):
        self.assertIsNone(self.e.lookup(self.cmd))
    def test_ambiguous_predecessor_rejected(self):
        self.e.execute(self.cmd)
        other=Executor(self.p/"other.db",self.root,self.m);self.addCleanup(other.close)
        other.execute(self.alt())
        row=other.db.execute("SELECT * FROM receipts").fetchone()
        with self.e.db:self.e.db.execute("INSERT INTO receipts VALUES(?,?,?,?)",row)
        child=copy.deepcopy(self.cmd);child.update(task_id="child",command_id="child-command",idempotency_key="child-key",depends_on=[self.cmd["task_id"]])
        with patch.object(self.e,"_observe",wraps=self.e._observe) as observe:
            with self.assertRaises(PermissionError):self.e.execute(child)
            observe.assert_not_called()
    def test_ambiguous_existing_receipt_rejected_without_reexecution(self):
        self.e.execute(self.cmd)
        other=Executor(self.p/"other.db",self.root,self.m);self.addCleanup(other.close);other.execute(self.alt())
        with self.e.db:self.e.db.execute("INSERT INTO receipts VALUES(?,?,?,?)",other.db.execute("SELECT * FROM receipts").fetchone())
        with patch.object(self.e,"_observe",wraps=self.e._observe) as observe:
            with self.assertRaises(ValueError):self.e.lookup(self.cmd)
            with self.assertRaises(ValueError):self.e.execute(self.cmd)
            observe.assert_not_called()
