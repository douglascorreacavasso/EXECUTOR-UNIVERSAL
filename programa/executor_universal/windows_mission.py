"""D10: sonda Windows autorizada por missão, ainda fora do catálogo/recibos/RPC."""
from .static_grants import StaticGrants
from .windows_native import read_verified

class WindowsMissionProbe:
    def __init__(self,mission,root_handle,root_identity,*,api=None):
        self._grants=StaticGrants(mission)
        self._root=root_handle;self._identity=root_identity;self._api=api

    def observe(self,cmd):
        cap,inputs,_,_=self._grants.check(cmd)
        if cap=="files.list" or cmd["depends_on"]:
            raise PermissionError("sonda não possui listagem ou prova de predecessores")
        evidence=read_verified(self._root,self._identity,inputs["path"],cap,
             needle=inputs.get("needle"),timeout=cmd["timeout_seconds"],api=self._api)
        return {"candidate":True,"criterion_met":self._grants.criterion_met(cmd,evidence),"evidence":evidence}
