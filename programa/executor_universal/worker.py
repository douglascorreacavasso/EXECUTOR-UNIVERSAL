"""Worker Executor: autoridade proveniente exclusivamente de configuração local."""
import argparse
import json
import sys
from pathlib import Path
from jsonschema.exceptions import ValidationError
from .core import Executor
from .experience import OperationalExecutor
from .windows_executor import WindowsExecutor
from .protocolo import canonical,digest,validate
from .wire import MAX_WIRE,load,response

def handle(req,config):
    m=config["mission"]
    validate("mission",m)
    if req["kind"]!="rpc.request" or req["service"]!="executor" or req["mission_sha256"]!=digest(m):
        return response(req,"denied",{})
    op,a=req["operation"],req["arguments"]
    try:
        if not ((op=="catalog" and a=={}) or (op in ("execute","lookup") and set(a)=={"command"})):
            raise PermissionError("operação não permitida")
        if "windows_candidate" in config:
            # Autoridade somente no arquivo de configuração local, nunca no envelope.
            w=config["windows_candidate"]
            if type(w) is not dict or set(w)!={"approved","root_identity"}:
                raise ValueError("configuração Windows inválida")
            if set(config)!={"mission","db","root","windows_candidate"}:
                raise ValueError("perfis locais mutuamente exclusivos")
            x=WindowsExecutor(config["db"],config["root"],m,root_identity=w["root_identity"],approved=w["approved"])
        else:
            x=(OperationalExecutor(config["db"],config["root"],m,config["learning_db"]) if "learning_db" in config else Executor(config["db"],config["root"],m,strict_static=config.get("strict_static",False)))
        try:
            if op=="catalog": return response(req,"ok",{"catalog":x.catalog()})
            outcome=x.execute(a["command"]) if op=="execute" else x.lookup(a["command"])
            entry=None if outcome is None else {"receipt":outcome[0],"evidence":outcome[1]}
            return response(req,"ok",{"entry":entry})
        finally: x.close()
    except PermissionError as exc:
        # Recusa explícita da política (sem errno) não é falha do SO.
        # Acesso a recurso local indisponível não prova ausência de efeito.
        return response(req,"unavailable" if exc.errno is not None else "denied",{})
    except (ValueError,TypeError,KeyError,ValidationError): return response(req,"invalid",{})
    except Exception: return response(req,"unavailable",{})

def main():
    p=argparse.ArgumentParser();p.add_argument("--config",required=True);a=p.parse_args()
    config=json.loads(Path(a.config).read_text(encoding="utf-8"))
    if type(config) is not dict or set(config) not in ({"mission","db","root"},{"mission","db","root","learning_db"},{"mission","db","root","strict_static"},{"mission","db","root","windows_candidate"}): return 2
    try:
        req=load(sys.stdin.buffer.read(MAX_WIRE+1))
        if req["kind"]!="rpc.request": return 2
        res=handle(req,config)
        sys.stdout.buffer.write(canonical(res).encode("utf-8"))
    except Exception: return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
