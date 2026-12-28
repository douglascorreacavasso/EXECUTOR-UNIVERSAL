import copy,json,tempfile,unittest
from pathlib import Path
from executor_universal.core import Executor,MAX_FILE
from executor_universal.text_metrics import measure_text
from executor_universal.windows_preflight import preflight,safe_basename
ROOT=Path(__file__).resolve().parents[1]
class D8(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"root";self.root.mkdir()
        self.text="ação\r\n duas\u2003palavras"
        (self.root/"a.txt").write_bytes(self.text.encode())
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.text_stats"];self.m["budget"]["max_tasks"]=6
        self.c=json.loads((ROOT/"exemplos/command.json").read_text())
        self.e=Executor(self.p/"e.db",self.root,self.m);self.addCleanup(self.e.close)
    def cmd(self,path,tid="t"):
        c=copy.deepcopy(self.c);c.update(capability="files.text_stats",task_id=tid,command_id="id-"+tid,idempotency_key="key-"+tid,inputs={"path":path},verifier="files.text_stats.receipt",postconditions=[{"predicate_id":"files.text_stats.receipt","arguments":{"path":path}}])
        return c
    def test_real_aggregate_and_replay(self):
        c=self.cmd("a.txt");r,v=self.e.execute(c)
        self.assertEqual((r["status"],v["lines"],v["words"],v["chars"],v["bytes"]),("succeeded",2,3,len(self.text),len(self.text.encode())))
        self.assertEqual(self.e.lookup(c),(r,v));self.assertEqual(self.e.execute(c),(r,v))
        self.assertEqual(set(v),{"path","lines","words","chars","bytes","sha256"})
    def test_empty_binary_and_oversize(self):
        for path,raw,ok in [("empty.txt",b"",True),("bad.txt",b"\xff",False),("nul.txt",b"a\x00",False),("large.txt",b"x"*(MAX_FILE+1),False)]:
            (self.root/path).write_bytes(raw)
            r,v=self.e.execute(self.cmd(path,path))
            self.assertEqual(r["status"],"succeeded" if ok else "failed")
            if ok:self.assertEqual((v["lines"],v["words"],v["chars"]),(0,0,0))
    def test_reject_link_and_traversal(self):
        (self.root/"link.txt").symlink_to(self.root/"a.txt")
        self.assertEqual(self.e.execute(self.cmd("link.txt"))[0]["status"],"failed")
        with self.assertRaises(PermissionError):self.e.execute(self.cmd("../a.txt","t2"))
    def test_portable_metrics_legacy(self):
        raw=self.text.encode()
        self.assertEqual(measure_text(raw,"files.text_count","ação"),{"matches":1})
        self.assertEqual(measure_text(raw,"files.line_count"),{"lines":2})
        self.assertEqual(measure_text(raw,"files.word_count"),{"words":3})
        with self.assertRaises(ValueError):measure_text(raw,"unknown")
    def test_windows_name_guard(self):
        for n in ["NUL","nul.txt","COM1.log","LPT9","a.","../a","C:foo","\\\\server\\file","a:b","CONIN$","ä.txt","a "]:
            with self.subTest(n=n):self.assertFalse(safe_basename(n))
        self.assertTrue(safe_basename("report-01.txt"))
    def test_windows_preflight_collision_and_no_capabilities(self):
        v=preflight(["A.txt","a.TXT","ok.txt","NUL"])
        self.assertEqual(v["accepted_syntax"],["ok.txt"])
        self.assertEqual(v["rejected"],["A.txt","a.TXT","NUL"])
        self.assertFalse(v["adapter_available"])
        with self.assertRaises(ValueError):preflight(["x"]*51)
