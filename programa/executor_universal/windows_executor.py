"""D21 candidato Windows: somente critérios estáticos de leitura, sem listagem.
Não ativado pelo perfil padrão. Identidade fornecida pelo operador em configuração local.
"""
import os
import time
from .core import Executor,CAPS
from .static_grants import StaticGrants
from .windows_native import NativeWindows,read_verified
from .windows_preflight import safe_basename

class WindowsExecutor(Executor):
    _caps=CAPS-{"files.list"}
    _adapter_id="windows-readonly-d21-candidate"
    _adapter_version="0.1.0"

    def __init__(self,db_path,root,mission,*,root_identity,approved=False,read_only=False):
        if approved is not True:raise PermissionError("candidato Windows exige autorização local")
        self._check_platform()
        if (type(root_identity) is not list or len(root_identity)!=2
                or type(root_identity[0]) is not int or not 0<=root_identity[0]<=0xffffffff
                or type(root_identity[1]) is not int or not 1<=root_identity[1]<=0xffffffffffffffff):
            raise ValueError("identidade NTFS explícita inválida")
        self._identity=tuple(root_identity)
        grants=StaticGrants(mission)
        if not grants.capabilities()<=self._caps:
            raise PermissionError("listagem e busca dinâmica fora do candidato Windows")
        for c in mission["criteria"]:
            if not safe_basename(c["arguments"].get("path")):
                raise PermissionError("nome fora do candidato Windows")
        self._native=NativeWindows()
        super().__init__(db_path,root,mission,strict_static=True,read_only=read_only)

    def _check_platform(self):
        if os.name!="nt":raise RuntimeError("Windows nativo necessário")

    def _open_root(self,root,strict_static):
        self.root=os.fspath(root)
        self.rootfd,info=self._native.open_root(self.root)
        if info.identity!=self._identity:
            self._close_root()
            raise PermissionError("identidade da raiz NTFS divergente")
        # Mesmo contrato e schema, mas não reutiliza banco de outra plataforma.
        # A criação ajuda a detectar substituição/reuso de ID ao reabrir.
        return ["windows-readonly-d21-candidate",self.root,*self._identity,info.created]

    def _close_root(self):
        self._native.close(self.rootfd)

    def _adapter_matches(self,receipt):
        return receipt["adapter_id"]==self._adapter_id and receipt["adapter_version"]==self._adapter_version

    def _check(self,cmd):
        super()._check(cmd)
        if not safe_basename(cmd["inputs"].get("path")):raise PermissionError("nome Windows inválido")

    def _observe_verified(self,cmd,deadline):
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError("prazo excedido antes da observação")
        i=cmd["inputs"]
        # Duas aberturas com o mesmo identificador e metadados verificadas na sonda.
        return read_verified(self.rootfd,self._identity,i["path"],cmd["capability"],
                             needle=i.get("needle"),timeout=remaining,api=self._native)
