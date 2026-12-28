import copy,json,tempfile,unittest
from pathlib import Path
from executor_universal.core import Executor,MAX_FILE,platform_profile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
class D7(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"root";self.root.mkdir()
        (self.root/"a.txt").write_text("ação\tduas\n palavras\u2003quatro",encoding="utf-8")
        (self.root/"empty.txt").write_bytes(b"")
        (self.root/"bad.txt").write_bytes(b"hello\x00world")
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.list","files.word_count"];self.m["budget"]["max_tasks"]=5
        self.c=json.loads((ROOT/"exemplos/command.json").read_text())
        self.e=Executor(self.p/"e.db",self.root,self.m);self.addCleanup(self.e.close)
    def cmd(self,path,tid="task-002"):
        c=copy.deepcopy(self.c);c.update(capability="files.word_count",task_id=tid,command_id="id-"+tid,idempotency_key="key-"+tid,inputs={"path":path},verifier="files.word_count.receipt",postconditions=[{"predicate_id":"files.word_count.receipt","arguments":{"path":path}}])
        return c
    def test_unicode_and_replay(self):
        c=self.cmd("a.txt");r,v=self.e.execute(c)
        self.assertEqual((r["status"],v["words"],len(v["sha256"])),("succeeded",4,64))
        self.assertEqual(self.e.lookup(c),(r,v));self.assertEqual(self.e.execute(c),(r,v))
    def test_empty_and_nul(self):
        self.assertEqual(self.e.execute(self.cmd("empty.txt"))[1]["words"],0)
        self.assertEqual(self.e.execute(self.cmd("bad.txt","task-003"))[0]["status"],"failed")
    def test_size_limit_and_link(self):
        (self.root/"large.txt").write_bytes(b"x"*(MAX_FILE+1))
        self.assertEqual(self.e.execute(self.cmd("large.txt"))[0]["status"],"failed")
        (self.root/"link.txt").symlink_to(self.root/"a.txt")
        self.assertEqual(self.e.execute(self.cmd("link.txt","task-003"))[0]["status"],"failed")
    def test_traversal_and_scope(self):
        with self.assertRaises(PermissionError):self.e.execute(self.cmd("../a.txt"))
        c=self.cmd("a.txt");c["scope"]["project_id"]="other"
        with self.assertRaises(PermissionError):self.e.execute(c)
    def test_policy_catalog(self):
        self.assertIn("files.word_count",self.e.catalog())
        m=copy.deepcopy(self.m);m["allowed_capabilities"]=["files.list"]
        e=Executor(self.p/"other.db",self.root,m);self.addCleanup(e.close)
        self.assertNotIn("files.word_count",e.catalog())
        with self.assertRaises(PermissionError):e.execute(self.cmd("a.txt"))
    def test_windows_fails_closed(self):
        # Simulação de seleção de plataforma, não execução em Windows.
        with patch("executor_universal.core.os.name","nt"):
            self.assertEqual(platform_profile(),{"platform":"nt","adapter":None,"available":False,"capabilities":[]})
            with self.assertRaises(RuntimeError):Executor(self.p/"windows.db",self.root,self.m)
