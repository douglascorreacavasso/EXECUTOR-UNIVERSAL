"""D28: prova nativa por RPC, três buscas e contenção. Fixtures descartáveis."""
import argparse,copy,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from contextlib import closing
import sqlite3
from windows_d21_lab import BASE,BOOT

def require(condition,message):
    if not condition:raise AssertionError(message)
def run(*,approved=False):
    if approved is not True or os.name!="nt":raise RuntimeError("Windows nativo e --allow-native exigidos")
    sys.path.insert(0,str(BASE/"programa"))
    from executor_universal.windows_native import NativeWindows,list_verified
    from executor_universal.protocolo import canonical
    from executor_universal.wire import request,correlated,load
    from executor_universal.proof import verified_observation
    from executor_universal.desktop import ExecutionDesktop
    api=NativeWindows()
    m0=json.loads((BASE/"exemplos/mission.json").read_text(encoding="utf-8"))
    template=json.loads((BASE/"exemplos/command.json").read_text(encoding="utf-8"))
    raw=b"one\ntwo\nthree\n"
    specs=[
       ("files.locate_lines","files.line_count",{"min_lines":3,"wave_size":1},{}),
       ("files.locate_text","files.text_count",{"needle":"three","min_count":1},{"needle":"three"}),
       ("files.locate_sha256","files.sha256",{"sha256":hashlib.sha256(raw).hexdigest()},{}),
    ]
    with tempfile.TemporaryDirectory(prefix="executor-d28-") as tmp:
        p=Path(tmp);root=p/"root";root.mkdir();root=root.resolve(strict=True)
        files={"a.txt":b"one\n","b.txt":raw,"hard.txt":b"excluded","espaço.txt":b"excluded"}
        for n,b in files.items():(root/n).write_bytes(b)
        (root/"subdir").mkdir()
        os.link(root/"hard.txt",root/"hard-alias.txt")
        # Read-only fixture junction/symlink if the native runner permits it.
        link_created=False
        try:
            (root/"link.txt").symlink_to(root/"b.txt");link_created=True
        except OSError:pass
        h,info=api.open_root(str(root),listing=True)
        try:require(list_verified(h,info.identity,50,api=api)=={"entries":["a.txt","b.txt"]},"native enumeration/filter")
        finally:api.close(h)
        evidence=[]
        for ix,(pred,cap,args,extra) in enumerate(specs):
            m=copy.deepcopy(m0);m["mission_id"]=f"mission-d28-{ix}"
            m["criteria"]=[{"predicate_id":pred,"arguments":{"max_candidates":4,**args}}]
            m["allowed_capabilities"]=["files.list",cap];m["budget"]["max_tasks"]=5
            cfg=p/f"worker-{ix}.json";db=p/f"receipts-{ix}.db"
            config={"mission":m,"root":str(root),"db":str(db),"windows_candidate":{
                    "approved":True,"root_identity":list(info.identity),"profile":"dynamic-d28"}}
            def write():cfg.write_text(canonical(config),encoding="utf-8")
            def call(op,arguments):
                req=request(m,"executor",op,arguments)
                out=subprocess.run([sys.executable,"-I","-c",BOOT,str(BASE/"programa"),"executor_universal.worker","--config",str(cfg)],
                     input=canonical(req).encode(),capture_output=True,timeout=45,check=True)
                return correlated(req,load(out.stdout))
            def command(n,kind,inputs):
                c=copy.deepcopy(template);v=kind+".receipt"
                c.update(mission_id=m["mission_id"],task_id=f"task-{n:03d}",command_id=f"cmd-d28-{ix}-{n}",
                         idempotency_key=f"idem-d28-{ix}-{n}",capability=kind,inputs=inputs,verifier=v,
                         postconditions=[{"predicate_id":v,"arguments":inputs.copy()}],
                         depends_on=[] if n==1 else ["task-001"])
                return c
            def deny(op,a):
                try:call(op,a)
                except PermissionError:return
                raise AssertionError("autorização indevida")
            def verify(c):
                entry=call("execute",{"command":c})["entry"];r,e=entry["receipt"],entry["evidence"]
                require(r["adapter_id"]=="windows-readonly-d28-candidate" and verified_observation(c,r,e),"recibo inválido")
                require(call("lookup",{"command":c})["entry"]==entry,"lookup divergente")
                require(call("execute",{"command":c})["entry"]==entry,"replay divergente")
                return e
            write()
            require(set(call("catalog",{})["catalog"])==set(m["allowed_capabilities"]),"catálogo divergente")
            seed=command(1,"files.list",{"path":".","max_entries":50})
            child=command(2,cap,{"path":"b.txt",**extra});deny("execute",{"command":child})
            require(verify(seed)=={"entries":["a.txt","b.txt"]},"listagem sem filtro")
            (root/"new.txt").write_bytes(raw)
            try:deny("execute",{"command":command(2,cap,{"path":"new.txt",**extra})})
            finally:(root/"new.txt").unlink()
            deny("execute",{"command":command(2,cap,{"path":"hard.txt",**extra})})
            result=verify(child)
            require(result.get("lines",result.get("matches",result.get("sha256")))==
                    (3 if ix==0 else 1 if ix==1 else hashlib.sha256(raw).hexdigest()),"medida divergente")
            desktop=ExecutionDesktop(cfg);require(desktop.lookup(child)["verified"],"observador sem prova")
            with closing(sqlite3.connect(db)) as conn:
                require(conn.execute("SELECT count(*) FROM receipts").fetchone()[0]==2,"recibos duplicados")
            config["windows_candidate"]["root_identity"][1]^=1;write();deny("catalog",{})
            config["windows_candidate"]["root_identity"]=list(info.identity)
            # D21 cannot open the dynamic mission; no silent promotion.
            config["windows_candidate"].pop("profile");write();deny("catalog",{})
            evidence.append({"criterion":pred,"entries":["a.txt","b.txt"],"receipts":2,"lookup_replay":True,
                             "unlisted_denied":True,"before_predecessor_denied":True,"value":result})
        # Count even rejected entries; no truncated success.
        for i in range(50):(root/f"dir-{i}").mkdir()
        h,info=api.open_root(str(root),listing=True)
        try:
            try:list_verified(h,info.identity,50,api=api)
            except ValueError:pass
            else:raise AssertionError("limite não recusou")
        finally:api.close(h)
        require(all((root/n).read_bytes()==v for n,v in files.items()),"arquivos alterados")
        return {"executed":True,"platform":"Windows","scenarios":evidence,"symlink_fixture_created":link_created,
                "hardlinks_excluded":True,"entry_limit_denied":True,"root_mismatch_denied":True,
                "d21_not_promoted":True,"files_unchanged":True,"homologated":False}

if __name__=="__main__":
    cli=argparse.ArgumentParser();cli.add_argument("--allow-native",action="store_true");a=cli.parse_args()
    print(json.dumps(run(approved=a.allow_native),ensure_ascii=False))
