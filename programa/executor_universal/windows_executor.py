"""D21 e D28: perfis nativos Windows separados, somente leitura.
Não ativado pelo perfil padrão. Identidade fornecida pelo operador em configuração local.
"""
import os
import time
from .core import Executor,CAPS
from .static_grants import StaticGrants
from .windows_native import NativeWindows,read_verified,list_verified
from .protocolo import validate
from .windows_preflight import safe_basename

class WindowsExecutor(Executor):
    _caps=CAPS-{"files.list"}
    _adapter_id="windows-readonly-d21-candidate"
    _adapter_version="0.1.0"
    _dynamic=False

    def __init__(self,db_path,root,mission,*,root_identity,approved=False,read_only=False):
        if approved is not True:raise PermissionError("candidato Windows exige autorização local")
        self._check_platform()
        if (type(root_identity) is not list or len(root_identity)!=2
                or type(root_identity[0]) is not int or not 0<=root_identity[0]<=0xffffffff
                or type(root_identity[1]) is not int or not 1<=root_identity[1]<=0xffffffffffffffff):
            raise ValueError("identidade NTFS explícita inválida")
        self._identity=tuple(root_identity)
        validate("mission",mission)
        if self._dynamic:
            if len(mission["criteria"])!=1 or mission["criteria"][0]["predicate_id"] not in (
                    "files.locate_sha256","files.locate_text","files.locate_lines"):
                raise PermissionError("perfil D28 somente para missão de busca dinâmica")
        else:
            grants=StaticGrants(mission)
            if not grants.capabilities()<=self._caps:
                raise PermissionError("listagem e busca dinâmica fora do candidato D21")
            for c in mission["criteria"]:
                if not safe_basename(c["arguments"].get("path")):
                    raise PermissionError("nome fora do candidato Windows")
        self._native=NativeWindows()
        super().__init__(db_path,root,mission,strict_static=not self._dynamic,read_only=read_only)

    def _check_platform(self):
        if os.name!="nt":raise RuntimeError("Windows nativo necessário")

    def _open_root(self,root,strict_static):
        self.root=os.fspath(root)
        self.rootfd,info=(self._native.open_root(self.root,listing=True) if self._dynamic else self._native.open_root(self.root))
        if info.identity!=self._identity:
            self._close_root()
            raise PermissionError("identidade da raiz NTFS divergente")
        # Mesmo contrato e schema, mas não reutiliza banco de outra plataforma.
        # A criação ajuda a detectar substituição/reuso de ID ao reabrir.
        return [self._adapter_id,self.root,*self._identity,info.created]

    def _close_root(self):
        self._native.close(self.rootfd)

    def _adapter_matches(self,receipt):
        return receipt["adapter_id"]==self._adapter_id and receipt["adapter_version"]==self._adapter_version

    def _check(self,cmd):
        super()._check(cmd)
        if not (self._dynamic and cmd["capability"]=="files.list"):
            if not safe_basename(cmd["inputs"].get("path")):raise PermissionError("nome Windows inválido")

    def _observe_verified(self,cmd,deadline):
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError("prazo excedido antes da observação")
        i=cmd["inputs"]
        if self._dynamic and cmd["capability"]=="files.list":
            return list_verified(self.rootfd,self._identity,i["max_entries"],timeout=remaining,api=self._native)
        # Duas aberturas com o mesmo identificador e metadados verificadas na sonda.
        return read_verified(self.rootfd,self._identity,i["path"],cmd["capability"],
                             needle=i.get("needle"),timeout=remaining,api=self._native)

class WindowsDynamicExecutor(WindowsExecutor):
    """D28 opt-in: somente busca limitada na raiz, com predecessor comprovado."""
    _caps=CAPS
    _adapter_id="windows-readonly-d28-candidate"
    _adapter_version="0.1.0"
    _dynamic=True

    def catalog(self):
        return {k:v for k,v in super().catalog().items()
                if k in {"files.list",self.search["capability"]}}


def windows_profile(config):
    """Seleciona apenas a partir de configuração local. D21 permanece default."""
    if type(config) is not dict:raise ValueError("configuração Windows inválida")
    if set(config)=={"approved","root_identity"}:
        return WindowsExecutor,config.copy()
    if set(config)=={"approved","root_identity","profile"} and config["profile"]=="dynamic-d28":
        return WindowsDynamicExecutor,{k:v for k,v in config.items() if k!="profile"}
    raise ValueError("perfil Windows inválido")
