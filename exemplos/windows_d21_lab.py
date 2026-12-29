"""Ensaio nativo opt-in do candidato RPC. Apenas fixtures temporárias.
Passar não equivale à homologação de produção, instalação ou integração BIM.
"""
import argparse,copy,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from contextlib import closing

BASE=Path(__file__).resolve().parents[1]
BOOT="import runpy,sys; p,m=sys.argv[1:3]; sys.path.insert(0,p); sys.argv=[m]+sys.argv[3:]; runpy.run_module(m,run_name='__main__')"

def run_lab(*,approved=False):
    if approved is not True:raise PermissionError("use --allow-native")
    if os.name!="nt":raise RuntimeError("Windows nativo necessário; ensaio não executado")
    sys.path.insert(0,str(BASE/"programa"))
    from executor_universal.windows_native import NativeWindows
    from executor_universal.wire import request,correlated,load
    from executor_universal.protocolo import canonical
    from executor_universal.proof import verified_observation
    import sqlite3
    raw=b"alpha beta\nalpha\n";h=hashlib.sha256(raw).hexdigest()
    m=json.loads((BASE/"exemplos/mission.json").read_text(encoding="utf-8"))
    specs=[
        ("files.sha256","files.sha256.verified",{},{}),
        ("files.sha256","files.sha256.equals",{"sha256":h},{}),
        ("files.stat","files.stat.size_is",{"bytes":len(raw)},{}),
        ("files.stat","files.stat.size_at_most",{"max_bytes":len(raw)},{}),
        ("files.text_count","files.text_count.at_least",{"needle":"alpha","min_count":2},{"needle":"alpha"}),
        ("files.line_count","files.line_count.at_least",{"min_lines":2},{}),
        ("files.word_count","files.word_count.at_least",{"min_words":3},{}),
        ("files.text_stats","files.text_stats.at_least",{"min_lines":2,"min_words":3},{})]
    m["criteria"]=[{"predicate_id":pred,"arguments":{"path":"a.txt",**args}} for _,pred,args,_ in specs]
    m["allowed_capabilities"]=sorted({cap for cap,_,_,_ in specs});m["budget"]["max_tasks"]=len(specs)
    template=json.loads((BASE/"exemplos/command.json").read_text(encoding="utf-8"))
    commands=[]
    for n,(cap,_,_,extra) in enumerate(specs,1):
        c=copy.deepcopy(template);i={"path":"a.txt",**extra};v=cap+".receipt"
        c.update(task_id=f"task-{n:03d}",command_id=f"cmd-d21-{n}",idempotency_key=f"idem-d21-{n}",
                 capability=cap,inputs=i,verifier=v,postconditions=[{"predicate_id":v,"arguments":i.copy()}],
                 depends_on=[] if n==1 else ["task-001"])
        commands.append(c)
    with tempfile.TemporaryDirectory(prefix="executor-d21-") as tmp:
        p=Path(tmp);root=p/"root";root.mkdir()
        # A bancada é dona da fixture: resolve o nome físico antes de conceder
        # sua identidade; não relaxa a recusa de aliases no adaptador.
        root=root.resolve(strict=True)
        (root/"a.txt").write_bytes(raw);(root/"b.txt").write_bytes(b"outside grant")
        api=NativeWindows()
        # Somente esta fixture foi criada e autorizada pelo próprio operador do ensaio.
        handle,info=api.open_root(str(root));api.close(handle)
        cfg=p/"worker.json";db=p/"receipts.db"
        config={"mission":m,"root":str(root),"db":str(db),"windows_candidate":{"approved":True,"root_identity":list(info.identity)}}
        def write():cfg.write_text(canonical(config),encoding="utf-8")
        write()
        def call(op,args):
            req=request(m,"executor",op,args)
            out=subprocess.run([sys.executable,"-I","-c",BOOT,str(BASE/"programa"),"executor_universal.worker","--config",str(cfg)],
                 input=canonical(req).encode(),capture_output=True,timeout=45,check=True)
            return correlated(req,load(out.stdout))
        def deny(op,args):
            try:call(op,args)
            except PermissionError:return
            raise AssertionError("operação fora da autorização aceita")
        assert set(call("catalog",{})["catalog"])==set(m["allowed_capabilities"])
        deny("execute",{"command":commands[1]})
        bad=copy.deepcopy(commands[0]);bad["inputs"]["path"]="b.txt";bad["postconditions"][0]["arguments"]["path"]="b.txt"
        deny("execute",{"command":bad})
        # Isolar o teste de recusa: não consumir identidade/orçamento do ensaio positivo.
        config["db"]=str(p/"hardlink.db");write()
        os.link(root/"a.txt",root/"hard.txt")
        try:
            refused=call("execute",{"command":commands[0]})["entry"]
            assert refused["receipt"]["status"]=="failed" and refused["evidence"] is None
        finally:(root/"hard.txt").unlink()
        config["db"]=str(db);write()
        for c in commands:
            entry=call("execute",{"command":c})["entry"]
            r,e=entry["receipt"],entry["evidence"]
            assert r["status"]=="succeeded" and r["adapter_id"]=="windows-readonly-d21-candidate"
            assert verified_observation(c,r,e)
            assert call("lookup",{"command":c})["entry"]==entry
            assert call("execute",{"command":c})["entry"]==entry
        config["windows_candidate"]["root_identity"][1]^=1;write();deny("catalog",{})
        config["windows_candidate"]["root_identity"]=list(info.identity);write()
        # O teste de segurança da sonda D9 é mantido como passo separado.
        # O context manager de sqlite3 confirma/reverte, mas não fecha.
        # Encerrar o handle antes de TemporaryDirectory remover o banco.
        with closing(sqlite3.connect(db)) as conn:
            assert conn.execute("SELECT count(*) FROM receipts").fetchone()[0]==len(commands)
        assert (root/"a.txt").read_bytes()==raw and (root/"b.txt").read_bytes()==b"outside grant"
        return {"executed":True,"platform":"Windows","criteria":len(commands),"capabilities":len(m["allowed_capabilities"]),
                "receipts":len(commands),"hardlink_refused":True,"replay_unchanged":True,"root_mismatch_denied":True,"homologated":False}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--allow-native",action="store_true");a=ap.parse_args()
    try:r=run_lab(approved=a.allow_native)
    except (PermissionError,RuntimeError) as exc:
        print(json.dumps({"executed":False,"reason":str(exc),"homologated":False},ensure_ascii=False));return 2
    print(json.dumps(r,ensure_ascii=False));return 0

if __name__=="__main__":raise SystemExit(main())
