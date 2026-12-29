"""D24: console de catálogo e consulta de recibos. Nunca executa comandos."""
import argparse
import json
from contextlib import closing
from pathlib import Path
from .core import Executor,platform_profile
from .windows_executor import WindowsExecutor
from .protocolo import canonical,validate
from .proof import verified_observation

class ExecutionDesktop:
    def __init__(self,config_path):
        c=json.loads(Path(config_path).read_text(encoding="utf-8"))
        if type(c) is not dict or set(c) not in ({"mission","db","root"},{"mission","db","root","strict_static"},{"mission","db","root","windows_candidate"}):
            raise ValueError("perfil de consulta não suportado")
        validate("mission",c["mission"])
        if "windows_candidate" in c and (type(c["windows_candidate"]) is not dict or set(c["windows_candidate"])!={"approved","root_identity"}):
            raise ValueError("perfil Windows inválido")
        self._config=json.loads(canonical(c))
    def _open(self):
        c=self._config
        if "windows_candidate" in c:
            return WindowsExecutor(c["db"],c["root"],c["mission"],**c["windows_candidate"],read_only=True)
        return Executor(c["db"],c["root"],c["mission"],strict_static=c.get("strict_static",False),read_only=True)
    def context(self):
        return {"mission_id":self._config["mission"]["mission_id"],"scope":self._config["mission"]["scope"]}
    def catalog(self):
        with closing(self._open()) as x:
            return {"adapter":x._adapter_id,"version":x._adapter_version,"catalog":x.catalog(),"mission":self.context(),"homologated":False}
    def lookup(self,command):
        validate("command",command)
        with closing(self._open()) as x:
            r=x.lookup(command)
            if r is None:return {"status":"not_found","receipt":None,"evidence":None,"verified":False}
            receipt,evidence=r
            return {"status":receipt["status"],"receipt":receipt,"evidence":evidence,"verified":verified_observation(command,receipt,evidence)}

def build(root,model):
    from .desktop_ui import Desktop,ttk,tk,pretty
    app=Desktop(root,"EXECUTOR UNIVERSAL","Ambiente, comandos e recibos — console de observação","#62dfb1")
    env=app.tab("Ambiente e capacidades");execution=app.tab("Execuções e comando");receipts=app.tab("Recibos e recuperação")
    status=tk.StringVar(value="Adaptador ainda não consultado.")
    ttk.Label(env,textvariable=status,wraplength=1000).pack(anchor="w")
    tab=app.table(env,[("cap","Capacidade autorizada",320),("version","Versão",130),("effect","Efeito",170)])
    profile=app.text(env,height=7)
    app.label(execution,"Cole o comando JSON já emitido para esta missão. A consulta não executa.").pack(anchor="w")
    cmd=app.text(execution,height=19,editable=True)
    app.label(receipts,"Prova retornada pelo lookup do Executor; sem iniciar recuperação nem execução.").pack(anchor="w")
    evidence=app.text(receipts,height=20)
    state={"result":None}
    def inspect():
        def done(data):
            status.set(data["adapter"]+" / "+data["version"]+" — candidato, não homologado")
            app.rows(tab,[(k,v["version"],v["effect"]) for k,v in data["catalog"].items()])
            app.set_text(profile,{k:v for k,v in data.items() if k!="catalog"});app.status.set("Vínculo, perfil e catálogo consultados.")
        def fail(exc):
            status.set("Adaptador ou journal indisponível");app.rows(tab,[]);app.set_text(profile,"");app.status.set("Consulta recusada: "+type(exc).__name__)
        app.submit(model.catalog,done,fail)
    def lookup():
        state["result"]=None;app.set_text(evidence,"")
        raw=cmd.get("1.0","end-1c")
        def parse():
            if not raw.strip() or len(raw.encode("utf-8"))>262144:raise ValueError("comando ausente ou excessivo")
            def unique(pairs):
                d={}
                for k,v in pairs:
                    if k in d:raise ValueError("chave duplicada")
                    d[k]=v
                return d
            return model.lookup(json.loads(raw,object_pairs_hook=unique))
        def done(data):
            if cmd.get("1.0","end-1c")!=raw:
                app.status.set("Comando alterado; consulte novamente.");return
            state["result"]=data;app.set_text(evidence,data);app.tabs.select(receipts)
            app.status.set("Recibo verificado." if data["verified"] else "Recibo ausente ou observação não confirmada.")
        def fail(exc):
            state["result"]=None;app.set_text(evidence,"Consulta recusada; nenhum efeito executado.");app.status.set("Lookup recusado: "+type(exc).__name__)
        app.submit(parse,done,fail)
    def changed(_):
        if cmd.edit_modified():
            cmd.edit_modified(False);state["result"]=None;app.set_text(evidence,"")
    cmd.bind("<<Modified>>",changed);cmd.edit_modified(False)
    inspect_b=app.button(env,"Consultar catálogo",inspect);inspect_b.pack(anchor="w")
    lookup_b=app.button(execution,"Consultar recibo (lookup)",lookup);lookup_b.pack(anchor="w")
    app.label(receipts,"Recuperação e rollback somente no host autorizado.").pack(anchor="w")
    app.inspect_button=inspect_b;app.lookup_button=lookup_b;app.command=cmd;app.catalog_table=tab;app.state=state
    return app

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--config",required=True);a=p.parse_args()
    import tkinter as tk
    model=ExecutionDesktop(a.config);root=tk.Tk();app=build(root,model);root.after(0,app.inspect_button.invoke);root.mainloop()
if __name__=="__main__":main()
