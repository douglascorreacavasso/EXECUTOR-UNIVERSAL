"""Ensaio nativo opt-in: execute somente em Windows autorizado, em pasta temporária.
Não promove catálogo ou produz recibos de produção. Falhas devem bloquear homologação.
"""
import ctypes as C
import os
import sys
import tempfile
from pathlib import Path

def main():
    if os.name!="nt":raise SystemExit("Windows real necessário; ensaio não executado.")
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"programa"))
    from ctypes import wintypes as W
    from executor_universal.windows_native import NativeWindows,read_verified
    api=NativeWindows()
    open_root=api.k.CreateFileW
    open_root.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE]
    open_root.restype=W.HANDLE
    with tempfile.TemporaryDirectory(prefix="executor-d9-") as tmp:
        root=Path(tmp);(root/"a.txt").write_bytes(b"one\ntwo")
        # GENERIC_READ, FILE_SHARE_READ|WRITE, OPEN_EXISTING,
        # BACKUP_SEMANTICS|OPEN_REPARSE_POINT. Raiz criada por este ensaio.
        h=open_root(str(root),0x80000000,3,None,3,0x02200000,None)
        if h in (None,C.c_void_p(-1).value):raise C.WinError(C.get_last_error())
        try:
            ident=api.inspect(h).identity
            def check(name,identity=ident):
                return read_verified(h,identity,name,"files.text_stats",api=api)
            def rejected(name,identity=ident):
                try:check(name,identity)
                except (ValueError,OSError):return
                raise AssertionError("entrada insegura aceita: "+name)
            r=check("a.txt")
            assert (r["lines"],r["words"],r["bytes"])==(2,2,7)
            rejected("../a.txt");rejected("NUL");rejected("a.txt",(ident[0],ident[1]+1))
            os.link(root/"a.txt",root/"hard.txt")
            rejected("hard.txt");rejected("a.txt")
            (root/"hard.txt").unlink()
            assert check("a.txt")==r
            # Reparse/symlink precisa de suporte e permissão local: falha fica explícita.
            os.symlink(root/"a.txt",root/"link.txt")
            rejected("link.txt")
            print("Leitura nativa, identidade, traversal, hardlink e symlink: OK. Não equivale a homologação.")
        finally:api.close(h)
if __name__=="__main__":main()
