import copy,json,tempfile,unittest
from pathlib import Path
from executor_universal.experience import OperationalExecutor
from executor_universal.protocolo import digest

ROOT=Path(__file__).resolve().parents[1]
class D5(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        root=self.p/"root";root.mkdir();(root/"a.txt").write_text("alvo alvo")
        self.root=root
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text());self.m["allowed_capabilities"]=["files.list","files.text_count"]
        self.c=json.loads((ROOT/"exemplos/command.json").read_text());self.c["postconditions"][0]["arguments"]=self.c["inputs"].copy()
        self.e=OperationalExecutor(self.p/"e.db",root,self.m,self.p/"l.db");self.addCleanup(lambda:self.e.close())
    def text_cmd(self):
        c=copy.deepcopy(self.c);c.update(capability="files.text_count",task_id="t2",command_id="t2",idempotency_key="t2",
          inputs={"path":"a.txt","needle":"alvo"},verifier="files.text_count.receipt",
          postconditions=[{"predicate_id":"files.text_count.receipt","arguments":{"path":"a.txt","needle":"alvo"}}])
        return c
    def test_telemetry_idempotent(self):
        self.e.execute(self.c);self.e.lookup(self.c);self.e.execute(self.c)
        self.assertEqual(self.e.rank(["files.list","files.text_count"])["stats"]["files.list"],{"observations":1,"successes":1})
    def test_failed_receipt_negative(self):
        self.e.execute(self.c);c=self.text_cmd();c["inputs"]["path"]="missing.txt";c["postconditions"][0]["arguments"]=c["inputs"].copy()
        self.assertEqual(self.e.execute(c)[0]["status"],"failed")
        self.assertEqual(self.e.rank(["files.list","files.text_count"])["ranking"],["files.list","files.text_count"])
        self.assertEqual(self.e.rank(["files.list","files.text_count"])["stats"]["files.text_count"]["successes"],0)
    def test_denied_never_learned(self):
        with self.assertRaises(PermissionError):self.e.rank(["files.sha256"])
        c=self.text_cmd();c["scope"]["project_id"]="other"
        with self.assertRaises(PermissionError):self.e.execute(c)
        self.assertEqual(self.e.db.execute("SELECT count(*) FROM observations").fetchone()[0],0)
    def test_text_search_literal_authorized(self):
        self.e.close()
        self.m["criteria"]=[{"predicate_id":"files.locate_text","arguments":{"needle":"alvo","min_count":2,"max_candidates":2}}]
        self.e=OperationalExecutor(self.p/"search.db",self.root,self.m,self.p/"l.db")
        self.c.update(task_id="task-001")
        self.e.execute(self.c)
        c=self.text_cmd();c.update(task_id="task-002",depends_on=["task-001"])
        bad=copy.deepcopy(c);bad["inputs"]["needle"]="other";bad["postconditions"][0]["arguments"]=bad["inputs"].copy()
        with self.assertRaises(PermissionError):self.e.execute(bad)
        self.assertEqual(self.e.execute(c)[1]["matches"],2)
    def test_reopen_learning(self):
        self.e.execute(self.c);self.e.close()
        self.e=OperationalExecutor(self.p/"e.db",self.root,self.m,self.p/"l.db")
        self.assertEqual(self.e.rank(["files.list"])["stats"]["files.list"]["observations"],1)

if __name__=="__main__":unittest.main(verbosity=2)
