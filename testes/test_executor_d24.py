import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from executor_universal.desktop import ExecutionDesktop
from executor_universal.core import Executor

@unittest.skipUnless(os.name=="posix","perfil POSIX; candidato Windows na bancada integrada")
class D24(unittest.TestCase):
    def setUp(self):
        base=Path(__file__).resolve().parents[1]/"exemplos"
        self.m=json.loads((base/"mission.json").read_text());self.cmd=json.loads((base/"command.json").read_text())
        self.cmd["postconditions"][0]["arguments"]=self.cmd["inputs"].copy()
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.root=self.p/"root";self.root.mkdir();(self.root/"a.txt").write_text("alpha")
        self.db=self.p/"e.db";self.cfg=self.p/"c.json"
        self.config={"mission":self.m,"db":str(self.db),"root":str(self.root)}
        self.cfg.write_text(json.dumps(self.config))
        self.model=ExecutionDesktop(self.cfg)
    def test_no_create_absent_journal(self):
        with self.assertRaises(FileNotFoundError):self.model.catalog()
        self.assertFalse(self.db.exists())
    def test_catalog_lookup_no_write_or_execute(self):
        e=Executor(self.db,self.root,self.m)
        try:
            self.assertEqual(self.model.lookup(self.cmd)["status"],"not_found")
            receipt,proof=e.execute(self.cmd)
        finally:e.close()
        before=self.db.read_bytes();data=self.model.lookup(self.cmd)
        self.assertEqual((data["receipt"],data["evidence"],data["verified"]),(receipt,proof,True))
        self.assertIn("files.list",self.model.catalog()["catalog"]);self.assertEqual(before,self.db.read_bytes())
        e=Executor(self.db,self.root,self.m,read_only=True)
        try:
            with self.assertRaises(PermissionError):e.execute(self.cmd)
            with self.assertRaises(Exception):e.db.execute("DELETE FROM receipts")
        finally:e.close()
        self.assertEqual(before,self.db.read_bytes())
    def test_wrong_mission_and_profile_refused(self):
        e=Executor(self.db,self.root,self.m);e.close()
        before=self.db.read_bytes()
        q=copy.deepcopy(self.cmd);q["scope"]["project_id"]="other"
        with self.assertRaises(PermissionError):self.model.lookup(q)
        self.config["mission"]["mission_id"]="other";self.cfg.write_text(json.dumps(self.config))
        with self.assertRaises(PermissionError):ExecutionDesktop(self.cfg).catalog()
        self.assertEqual(before,self.db.read_bytes())
    def test_corrupt_receipt_rejected(self):
        e=Executor(self.db,self.root,self.m)
        try:
            e.execute(self.cmd)
            with e.db:e.db.execute("UPDATE receipts SET evidence='{}'")
        finally:e.close()
        with self.assertRaises(ValueError):self.model.lookup(self.cmd)
