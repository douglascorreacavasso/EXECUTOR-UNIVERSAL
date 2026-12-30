"""D28: doubles e parser. Não são evidência de execução Windows nativa."""
import copy,json,os,struct,tempfile,time,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from test_executor_d9 import Double
from executor_universal.windows_native import (DirectoryEntry,Info,parse_directory_buffer,list_verified,
    DIRECTORY,REPARSE,OFFLINE,MAX_FILE)
from executor_universal.windows_executor import WindowsDynamicExecutor,WindowsExecutor,windows_profile
from executor_universal.worker import handle
from executor_universal.wire import request,correlated
from executor_universal.protocolo import canonical

BASE=Path(__file__).resolve().parents[1]
def packed(name,index=30,nxt=0):
    b=name.encode("utf-16-le");raw=bytearray(nxt or (104+len(b)))
    struct.pack_into("<IIqqqqqqII",raw,0,nxt,0,1,0,2,2,7,8,0,len(b))
    struct.pack_into("<Q",raw,96,index);raw[104:104+len(b)]=b
    return bytes(raw)

class Backend(Double):
    def __init__(self):
        super().__init__();self.roots=[];self.scans=0
        self.entries={"a.txt":self.file}
        self.entry_info=self.entries.copy()
    def open_root(self,path,listing=False):
        self.roots.append((path,listing));return "root",self.root
    def directory_entries(self,h,deadline):
        assert h=="root";self.scans+=1
        for name,info in self.entries.items():
            yield DirectoryEntry(name,info.index,info.attrs,info.size,info.modified,info.created)
    def inspect(self,h):
        if h=="root":return self.root
        name=self.opened[h-1][1];return self.entry_info[name]

class D28(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
        self.m=json.loads((BASE/"exemplos/mission.json").read_text())
        self.m["criteria"]=[{"predicate_id":"files.locate_lines","arguments":{"min_lines":2,"max_candidates":3,"wave_size":1}}]
        self.m["allowed_capabilities"]=["files.list","files.line_count","files.stat"];self.m["budget"]["max_tasks"]=4
        self.c=json.loads((BASE/"exemplos/command.json").read_text())
        self.api=Backend()
        p=patch.object(WindowsDynamicExecutor,"_check_platform",return_value=None);p.start();self.addCleanup(p.stop)
        p=patch("executor_universal.windows_executor.NativeWindows",return_value=self.api);p.start();self.addCleanup(p.stop)
    def open(self,db="e.db",identity=None,approved=True,read_only=False):
        e=WindowsDynamicExecutor(self.p/db,r"C:\fixture",self.m,root_identity=identity or [10,20],
                                 approved=approved,read_only=read_only)
        self.addCleanup(e.close);return e
    def command(self,n=1,name="a.txt",cap=None,deps=None,**extra):
        c=copy.deepcopy(self.c);cap=cap or ("files.list" if n==1 else "files.line_count")
        i={"path":".","max_entries":50} if cap=="files.list" else {"path":name,**extra}
        c.update(task_id=f"task-{n:03d}",command_id=f"cmd-{n}",idempotency_key=f"idem-{n}",capability=cap,
                 inputs=i,verifier=cap+".receipt",postconditions=[{"predicate_id":cap+".receipt","arguments":i.copy()}],
                 depends_on=([] if n==1 else ["task-001"]) if deps is None else deps)
        return c
    def test_parser_multi_and_padding(self):
        raw=packed("a.txt",nxt=120)+packed("b.txt",31)+bytes(100)
        self.assertEqual(list(parse_directory_buffer(raw)),
                         [DirectoryEntry("a.txt",30,0,7,2,1),DirectoryEntry("b.txt",31,0,7,2,1)])
    def test_parser_refuses_truncated_bad_offset_name(self):
        for raw in (b"short",packed("x")[:-1],packed("x",nxt=128),packed("a\\b"),packed("a\x00b")):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):list(parse_directory_buffer(raw))
    def test_catalog_receipt_order_replay_and_unlisted(self):
        e=self.open();seed=self.command();child=self.command(2)
        self.assertEqual(set(e.catalog()),{"files.list","files.line_count"})
        with self.assertRaises(PermissionError):e.execute(child)
        self.assertEqual(self.api.scans,0)
        r,v=e.execute(seed);self.assertEqual((r["status"],v),("succeeded",{"entries":["a.txt"]}))
        self.assertEqual(self.api.scans,2);self.assertEqual(r["adapter_id"],"windows-readonly-d28-candidate")
        self.assertEqual(e.execute(seed),(r,v));self.assertEqual(e.lookup(seed),(r,v))
        # Novo arquivo fora da observação comprovada não pode ser executado.
        self.api.entries["new.txt"]=self.api.file
        with self.assertRaises(PermissionError):e.execute(self.command(2,"new.txt"))
        with self.assertRaises(PermissionError):e.execute(self.command(2,"A.txt"))
        r,v=e.execute(child);self.assertEqual((r["status"],v["lines"]),("succeeded",2))
        self.assertEqual(e.lookup(child),(r,v));self.assertEqual(self.api.scans,2)
        self.assertEqual(len(self.api.opened),4)
        self.assertEqual(e.db.execute("SELECT count(*) FROM receipts").fetchone()[0],2)
    def test_exclusions_and_case_collision(self):
        b=self.api
        for n,opts in [("hard.txt",{"links":2}),("dir",{"attrs":DIRECTORY}),("junction",{"attrs":DIRECTORY|REPARSE}),
                       ("off.txt",{"attrs":OFFLINE}),("badé.txt",{}),("NUL.txt",{}),("large.txt",{"size":MAX_FILE+1}),
                       ("Z.txt",{}),("z.TXT",{})]:
            b.entries[n]=replace(b.file,index=31+len(b.entries),**opts)
        b.entry_info=b.entries.copy()
        self.assertEqual(list_verified("root",(10,20),50,api=b),{"entries":["a.txt"]})
        self.assertEqual([n for _,n in b.opened],["a.txt","hard.txt","a.txt","hard.txt"])
    def test_limit_counts_rejected(self):
        b=self.api
        for i in range(50):b.entries[f"dir-{i}"]=replace(b.file,index=100+i,attrs=DIRECTORY)
        b.entry_info=b.entries.copy()
        e=self.open();r,v=e.execute(self.command())
        self.assertEqual((r["status"],v),("failed",None));self.assertEqual(b.opened,[])
        with self.assertRaises(PermissionError):e.execute(self.command(2))
    def test_identity_mismatch_between_enum_and_open(self):
        self.api.entry_info["a.txt"]=replace(self.api.file,index=999)
        e=self.open();r,v=e.execute(self.command())
        self.assertEqual((r["status"],v),("failed",None))
        self.assertEqual(self.api.closed,[1])
    def test_hardlink_race_after_listing_rejected(self):
        e=self.open();self.assertEqual(e.execute(self.command())[0]["status"],"succeeded")
        self.api.entry_info["a.txt"]=replace(self.api.file,links=2)
        r,v=e.execute(self.command(2));self.assertEqual((r["status"],v),("failed",None))
    def test_second_scan_divergence(self):
        b=self.api;original=b.directory_entries
        def drift(h,deadline):
            yield from original(h,deadline)
            if b.scans==1:b.entries["new.txt"]=replace(b.file,index=45,attrs=DIRECTORY)
        b.directory_entries=drift
        with self.assertRaises(ValueError):list_verified("root",(10,20),50,api=b)
    def test_root_identity_and_approval(self):
        with self.assertRaises(PermissionError):self.open(approved=False)
        self.assertEqual(self.api.roots,[])
        with self.assertRaises(PermissionError):self.open(identity=[10,21])
        self.assertFalse((self.p/"e.db").exists());self.assertEqual(self.api.closed,["root"])
    def test_invalid_search_before_open(self):
        self.m["criteria"][0]["arguments"]["max_candidates"]=40
        with self.assertRaises(PermissionError):self.open()
        self.assertEqual(self.api.roots,[])
    def test_profile_explicit_and_rpc_cannot_select(self):
        w={"approved":True,"root_identity":[10,20]}
        self.assertIs(windows_profile(w)[0],WindowsExecutor)
        for profile in ("dynamic",True,None):
            with self.assertRaises(ValueError):windows_profile({**w,"profile":profile})
        cfg={"mission":self.m,"root":r"C:\fixture","db":str(self.p/"e.db"),"windows_candidate":{**w,"profile":"dynamic-d28"}}
        req=request(self.m,"executor","catalog",{})
        self.assertEqual(set(correlated(req,handle(req,cfg))["catalog"]),{"files.list","files.line_count"})
        self.assertEqual(handle(request(self.m,"executor","catalog",{"profile":"dynamic-d28"}),cfg)["status"],"denied")
        self.assertEqual(handle(req,{**cfg,"strict_static":False})["status"],"invalid")
    def test_tampered_predecessor_and_read_only(self):
        e=self.open();seed=self.command();r,v=e.execute(seed)
        with e.db:e.db.execute("UPDATE receipts SET receipt=?",(canonical({**r,"adapter_id":"windows-readonly-d21-candidate"}),))
        with self.assertRaises(PermissionError):e.execute(self.command(2))
        with self.assertRaises(ValueError):e.lookup(seed)
        observer=self.open(read_only=True)
        with self.assertRaises(PermissionError):observer.execute(seed)
    def test_other_searches_and_strict_inputs(self):
        for pred,cap,args,extra in [
              ("files.locate_sha256","files.sha256",{"sha256":"a"*64},{}),
              ("files.locate_text","files.text_count",{"needle":"one","min_count":1},{"needle":"one"})]:
            self.m["criteria"]=[{"predicate_id":pred,"arguments":{"max_candidates":3,**args}}]
            self.m["allowed_capabilities"]=["files.list",cap]
            e=self.open(db=cap+".db");self.assertEqual(set(e.catalog()),{"files.list",cap})
            e.execute(self.command());c=self.command(2,cap=cap,**extra)
            self.assertEqual(e.execute(c)[0]["status"],"succeeded")
            with self.assertRaises(PermissionError):e.execute(self.command(3,cap=cap,name="NUL.txt",**extra))
            with self.assertRaises(PermissionError):e.execute(self.command(3,cap=cap,deps=[],**extra))
