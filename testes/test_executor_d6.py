import copy,json,tempfile,unittest
from pathlib import Path
from executor_universal.core import Executor
ROOT=Path(__file__).resolve().parents[1]
class D6(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"root";self.root.mkdir()
        (self.root/"a.txt").write_bytes("á\r\nb\nc".encode())
        (self.root/"empty.txt").write_bytes(b"")
        (self.root/"bad.txt").write_bytes(b"\xff\x00")
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.list","files.line_count"];self.m["budget"]["max_tasks"]=5
        self.c=json.loads((ROOT/"exemplos/command.json").read_text())
        self.c["postconditions"][0]["arguments"]=self.c["inputs"].copy()
    def executor(self,m=None):
        e=Executor(self.p/"receipt.db",self.root,m or self.m);self.addCleanup(e.close);return e
    def cmd(self,name,tid="t2",deps=None):
        c=copy.deepcopy(self.c);c.update(capability="files.line_count",task_id=tid,command_id="id-"+tid,idempotency_key="key-"+tid,inputs={"path":name},
            verifier="files.line_count.receipt",postconditions=[{"predicate_id":"files.line_count.receipt","arguments":{"path":name}}],depends_on=deps or [])
        return c
    def test_real_utf8_lines_and_replay(self):
        e=self.executor();c=self.cmd("a.txt");r,v=e.execute(c)
        self.assertEqual((r["status"],v["lines"],v["bytes"]),("succeeded",3,7))
        self.assertEqual(e.execute(c),(r,v))
    def test_empty_and_binary(self):
        e=self.executor();self.assertEqual(e.execute(self.cmd("empty.txt"))[1]["lines"],0)
        self.assertEqual(e.execute(self.cmd("bad.txt","t3"))[0]["status"],"failed")
    def test_path_rejection(self):
        e=self.executor()
        with self.assertRaises(PermissionError):e.execute(self.cmd("../a.txt"))
        (self.root/"link.txt").symlink_to(self.root/"a.txt")
        self.assertEqual(e.execute(self.cmd("link.txt"))[0]["status"],"failed")
    def test_line_goal_checks_receipt_and_candidate(self):
        self.m["criteria"]=[{"predicate_id":"files.locate_lines","arguments":{"min_lines":3,"max_candidates":3,"wave_size":1}}]
        e=self.executor()
        c=self.cmd("a.txt","task-002",["task-001"])
        with self.assertRaises(PermissionError):e.execute(c)
        self.c.update(task_id="task-001")
        e.execute(self.c)
        with self.assertRaises(PermissionError):e.execute(self.cmd("ghost.txt","task-002",["task-001"]))
        with self.assertRaises(PermissionError):e.execute(self.cmd("a.txt","task-005",["task-001"]))
        self.assertEqual(e.execute(c)[1]["lines"],3)
    def test_invalid_wave(self):
        self.m["criteria"]=[{"predicate_id":"files.locate_lines","arguments":{"min_lines":3,"max_candidates":3,"wave_size":4}}]
        with self.assertRaises(PermissionError):self.executor()
