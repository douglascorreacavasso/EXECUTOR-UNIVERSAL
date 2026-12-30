"""D10 opt-in: ensaio nativo em raiz temporária Windows autorizada.
Não cria recibos/catálogo; falha fora do Windows. Não executado no laboratório Linux.
"""
import ctypes as C
import hashlib,json,os,sys,tempfile
from pathlib import Path

def main():
    if os.name!="nt":raise SystemExit("Windows real necessário; ensaio não executado.")
    rootrepo=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(rootrepo/"programa"))
    from ctypes import wintypes as W
    from executor_universal.windows_native import NativeWindows
    from executor_universal.windows_mission import WindowsMissionProbe
    api=NativeWindows()
    open_root=api.k.CreateFileW
    open_root.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE]
    open_root.restype=W.HANDLE
    m=json.loads((rootrepo/"exemplos/mission.json").read_text())
    raw=b"authorized"
    m["allowed_capabilities"]=["files.sha256"]
    m["criteria"]=[{"predicate_id":"files.sha256.equals","arguments":{"path":"a.txt","sha256":hashlib.sha256(raw).hexdigest()}}]
    c=json.loads((rootrepo/"exemplos/command.json").read_text())
    c.update(task_id="task-001",capability="files.sha256",inputs={"path":"a.txt"},verifier="files.sha256.receipt",
             postconditions=[{"predicate_id":"files.sha256.receipt","arguments":{"path":"a.txt"}}],depends_on=[])
    with tempfile.TemporaryDirectory(prefix="executor-d10-") as tmp:
        root=Path(tmp);(root/"a.txt").write_bytes(raw);(root/"b.txt").write_bytes(b"not granted")
        h=open_root(str(root),0x80000000,3,None,3,0x02200000,None)
        if h in (None,C.c_void_p(-1).value):raise C.WinError(C.get_last_error())
        try:
            probe=WindowsMissionProbe(m,h,api.inspect(h).identity)
            r=probe.observe(c)
            assert r["candidate"] and r["criterion_met"]
            bad=json.loads(json.dumps(c));bad["inputs"]["path"]="b.txt";bad["postconditions"][0]["arguments"]["path"]="b.txt"
            try:probe.observe(bad)
            except PermissionError:pass
            else:raise AssertionError("caminho não autorizado aceito")
            print("Sonda nativa autorizada e caminho não concedido recusado; não equivale a homologação.")
        finally:api.close(h)
if __name__=="__main__":main()
