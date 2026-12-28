import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from executor_universal.core import Executor, platform_profile

ROOT=Path(__file__).resolve().parents[1]
class D3(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.base=Path(t.name);self.root=self.base/"root";self.root.mkdir()
        (self.root/"a.txt").write_text("olá Olá olá",encoding="utf-8")
        self.m=json.loads((ROOT/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.list","files.sha256","files.text_count"]
        self.cmd=json.loads((ROOT/"exemplos/command.json").read_text())
        self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
        self.e=Executor(self.base/"e.db",self.root,self.m);self.addCleanup(lambda:self.e.close())
    def text_cmd(self, needle="olá"):
        c=copy.deepcopy(self.cmd);c.update(capability="files.text_count",task_id="text",command_id="text-cmd",idempotency_key="text-key",inputs={"path":"a.txt","needle":needle},verifier="files.text_count.receipt",
          postconditions=[{"predicate_id":"files.text_count.receipt","arguments":{"path":"a.txt","needle":needle}}])
        return c
    def test_count_real_utf8(self):
        r,e=self.e.execute(self.text_cmd())
        self.assertEqual(r["status"],"succeeded");self.assertEqual(e["matches"],2)
        self.assertEqual(set(e),{"path","matches","bytes","sha256"})
        self.assertEqual(e["bytes"],len("olá Olá olá".encode()))
    def test_literal_no_regex(self):
        r,e=self.e.execute(self.text_cmd("."))
        self.assertEqual(r["status"],"succeeded");self.assertEqual(e["matches"],0)
    def test_bad_utf8(self):
        (self.root/"a.txt").write_bytes(b"\xff")
        self.assertEqual(self.e.execute(self.text_cmd())[0]["status"],"failed")
    def test_needle_bounds(self):
        for n in ("","x"*81,"\n"):
            with self.subTest(n=n), self.assertRaises(PermissionError):self.e.execute(self.text_cmd(n))
    def test_platform_probe(self):
        self.assertTrue(platform_profile()["available"])
        with patch("executor_universal.core.os.name","nt"):
            self.assertEqual(platform_profile(),{"platform":"nt","adapter":None,"available":False,"capabilities":[]})
    def search_setup(self):
        self.e.close()
        self.m["criteria"]=[{"predicate_id":"files.locate_sha256","arguments":{"sha256":"a"*64,"max_candidates":2}}]
        self.e=Executor(self.base/"search.db",self.root,self.m)
        self.cmd.update(task_id="task-001")
    def hash_cmd(self,path="a.txt"):
        c=copy.deepcopy(self.cmd)
        c.update(capability="files.sha256",task_id="task-002",command_id="hash-cmd",idempotency_key="hash-key",inputs={"path":path},
            verifier="files.sha256.receipt",depends_on=["task-001"],postconditions=[{"predicate_id":"files.sha256.receipt","arguments":{"path":path}}])
        return c
    def test_search_independent_policy(self):
        self.search_setup()
        with self.assertRaises(PermissionError): self.e.execute(self.hash_cmd())
        self.assertEqual(self.e.execute(self.cmd)[0]["status"],"succeeded")
        (self.root/"new.txt").write_text("novo")
        with self.assertRaises(PermissionError):self.e.execute(self.hash_cmd("new.txt"))
        c=self.hash_cmd();c["depends_on"]=[]
        with self.assertRaises(PermissionError):self.e.execute(c)
        c=self.hash_cmd();c["task_id"]="task-004"
        with self.assertRaises(PermissionError):self.e.execute(c)
        self.assertEqual(self.e.execute(self.hash_cmd())[0]["status"],"succeeded")

if __name__=="__main__":unittest.main(verbosity=2)
