"""D21: decisões do perfil candidato. Doubles NÃO comprovam chamadas Windows."""
import copy,json,os,tempfile,unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
from executor_universal.core import Executor,platform_profile
from executor_universal.windows_executor import WindowsExecutor
from executor_universal.windows_native import NativeWindows
from executor_universal.worker import handle
from executor_universal.wire import request,correlated
from executor_universal.protocolo import canonical,digest
from test_executor_d9 import Double

class Backend(Double):
    def __init__(self):
        super().__init__();self.roots=[]
    def open_root(self,path):self.roots.append(path);return "root",self.root

class D21(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        base=Path(__file__).resolve().parents[1]
        self.m=json.loads((base/"exemplos/mission.json").read_text())
        self.m["allowed_capabilities"]=["files.list","files.sha256","files.stat","files.text_stats"]
        self.m["criteria"]=[{"predicate_id":"files.sha256.verified","arguments":{"path":"a.txt"}},
                           {"predicate_id":"files.stat.size_is","arguments":{"path":"a.txt","bytes":7}},
                           {"predicate_id":"files.text_stats.at_least","arguments":{"path":"a.txt","min_lines":2,"min_words":2}}]
        self.c=json.loads((base/"exemplos/command.json").read_text())
        self.api=Backend()
    def double(self):
        self.addCleanup(patch.stopall)
        patch.object(WindowsExecutor,"_check_platform",return_value=None).start()
        patch("executor_universal.windows_executor.NativeWindows",return_value=self.api).start()
    def open(self,ident=None,approved=True,db="e.db"):
        return WindowsExecutor(self.p/db,r"C:\fixture",self.m,root_identity=[10,20] if ident is None else ident,approved=approved)
    def cmd(self,n,cap,deps=(),name="a.txt"):
        c=copy.deepcopy(self.c);inputs={"path":name}
        c.update(task_id=f"task-{n:03d}",command_id=f"cmd-{n}",idempotency_key=f"idem-{n}",
                 capability=cap,inputs=inputs,verifier=cap+".receipt",
                 postconditions=[{"predicate_id":cap+".receipt","arguments":inputs.copy()}],depends_on=list(deps))
        return c
    def test_approval_before_backend(self):
        with patch("executor_universal.windows_executor.NativeWindows") as native:
            with self.assertRaises(PermissionError):self.open(approved=False)
            native.assert_not_called()
    @unittest.skipIf(os.name=="nt","recusa somente fora Windows")
    def test_no_native_claim_in_linux(self):
        with self.assertRaises(RuntimeError):self.open()
        self.assertFalse((self.p/"e.db").exists())
        self.assertEqual(platform_profile()["adapter"],"posix-readonly")
    def test_invalid_identity_before_io(self):
        self.double()
        for x in ([10,0],[True,20],[10,20,30],["10",20]):
            with self.assertRaises(ValueError):self.open(x)
        self.assertEqual(self.api.roots,[])
    def test_root_mismatch_closes_before_db(self):
        self.double()
        with self.assertRaises(PermissionError):self.open([10,21])
        self.assertEqual(self.api.closed,["root"])
        self.assertFalse((self.p/"e.db").exists())
    def test_catalog_and_dependencies_and_idempotence(self):
        self.double();e=self.open()
        try:
            self.assertEqual(set(e.catalog()),{"files.sha256","files.stat","files.text_stats"})
            first=self.cmd(1,"files.sha256");child=self.cmd(2,"files.stat",["task-001"])
            with self.assertRaises(PermissionError):e.execute(child)
            self.assertEqual(self.api.opened,[])
            r,v=e.execute(first);self.assertEqual((r["adapter_id"],r["status"]),("windows-readonly-d21-candidate","succeeded"))
            self.assertEqual(len(self.api.opened),2)
            self.assertEqual(e.execute(first),(r,v));self.assertEqual(e.lookup(first),(r,v))
            self.assertEqual(len(self.api.opened),2)
            self.assertEqual(e.execute(child)[0]["status"],"succeeded")
            self.assertEqual(len(self.api.opened),4)
            self.assertEqual(e.db.execute("SELECT count(*) FROM receipts").fetchone()[0],2)
        finally:e.close()
    def test_grant_reserved_and_list_denied_before_root(self):
        self.double()
        self.m["criteria"][0]["arguments"]["path"]="NUL.txt"
        with self.assertRaises(PermissionError):self.open()
        self.m["criteria"][0]={"predicate_id":"files.list.contains_any","arguments":{"min_count":1}}
        with self.assertRaises(PermissionError):self.open()
        self.assertEqual(self.api.roots,[])
    def test_wrong_path_and_effect_no_observation(self):
        self.double();e=self.open()
        try:
            wrong=self.cmd(1,"files.sha256",name="b.txt")
            with self.assertRaises(PermissionError):e.execute(wrong)
            self.assertEqual(self.api.opened,[])
        finally:e.close()
    def test_replayed_wrong_adapter_blocked(self):
        self.double();e=self.open()
        try:
            c=self.cmd(1,"files.sha256");r,v=e.execute(c);r["adapter_id"]="posix-readonly-d8"
            with e.db:e.db.execute("UPDATE receipts SET receipt=?",(canonical(r),))
            with self.assertRaises(ValueError):e.lookup(c)
            with self.assertRaises(PermissionError):e.execute(self.cmd(2,"files.stat",["task-001"]))
            self.assertEqual(len(self.api.opened),2)
        finally:e.close()
    def test_root_creation_changes_binding(self):
        self.double();e=self.open();e.close()
        self.api.root=replace(self.api.root,created=2)
        with self.assertRaises(PermissionError):self.open()
        self.assertEqual(self.api.closed,["root","root"])
    def test_windows_worker_explicit_config_and_invalid_mix(self):
        self.double()
        cfg={"mission":self.m,"db":str(self.p/"e.db"),"root":r"C:\fixture","windows_candidate":{"approved":True,"root_identity":[10,20]}}
        req=request(self.m,"executor","catalog",{})
        self.assertEqual(set(correlated(req,handle(req,cfg))["catalog"]),{"files.sha256","files.stat","files.text_stats"})
        self.assertEqual(handle(req,{**cfg,"strict_static":True})["status"],"invalid")
        self.assertEqual(handle(req,{**cfg,"windows_candidate":{"approved":False,"root_identity":[10,20]}})["status"],"denied")
        # A solicitação remota não é configuração local.
        bad=request(self.m,"executor","catalog",{"windows_candidate":cfg["windows_candidate"]})
        self.assertEqual(handle(bad,cfg)["status"],"denied")
    def test_legacy_posix_binding_identical(self):
        if os.name!="posix":self.skipTest("binding anterior POSIX")
        root=self.p/"root";root.mkdir()
        e=Executor(self.p/"legacy.db",root,self.m,strict_static=True)
        try:
            st=root.stat()
            self.assertEqual(e.db.execute("SELECT config FROM binding").fetchone()[0],
                             digest([self.m,str(root.resolve()),st.st_dev,st.st_ino,"strict-static-d10"]))
        finally:e.close()

    def test_root_path_preflight_rejects_unsafe_before_api(self):
        # Exercita apenas lógica lexical, sem carregar ctypes/Windows.
        from unittest.mock import Mock
        api=NativeWindows.__new__(NativeWindows);api.k=Mock()
        for path in (r"\\server\share\root",r"C:relative","C:"+chr(92),r"C:\x\..\root",r"C:\root.",r"C:\root:stream","C:/root"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):api.open_root(path)
        api.k.GetDriveTypeW.assert_not_called()
        api.k.CreateFileW.assert_not_called()
