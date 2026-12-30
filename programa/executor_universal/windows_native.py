"""D9: candidato isolado de leitura relativa a handle Windows confiável.
Não é adaptador anunciado pelo Executor; requer laboratório Windows real.
O operador deve fornecer handle de diretório local já autorizado, sem herdar
de um RPC, e identidade obtida de configuração confiável. O handle permanece
válido e sob controle do chamador durante toda a leitura.
"""
import ctypes as C
import hashlib
import os
import time
import ntpath
import re
import struct
from dataclasses import dataclass
from .windows_preflight import safe_basename
from .text_metrics import measure_text

MAX_FILE=1024*1024
DIRECTORY=0x10
REPARSE=0x400
OFFLINE=0x1000

@dataclass(frozen=True)
class Info:
    volume:int
    index:int
    attrs:int
    links:int
    size:int
    modified:int
    created:int
    @property
    def identity(self):return (self.volume,self.index)

class NativeWindows:
    """FFI candidata; instanciação fora do Windows falha antes de qualquer I/O."""
    def __init__(self):
        if os.name!="nt":raise RuntimeError("laboratório Windows necessário")
        from ctypes import wintypes as W
        class UnicodeString(C.Structure):
            _fields_=[("Length",W.USHORT),("MaximumLength",W.USHORT),("Buffer",C.c_void_p)]
        class ObjectAttributes(C.Structure):
            _fields_=[("Length",W.ULONG),("RootDirectory",W.HANDLE),("ObjectName",C.POINTER(UnicodeString)),
                      ("Attributes",W.ULONG),("SecurityDescriptor",C.c_void_p),("SecurityQualityOfService",C.c_void_p)]
        class IoStatusBlock(C.Structure):
            _fields_=[("StatusOrPointer",C.c_void_p),("Information",C.c_size_t)]
        class HandleInfo(C.Structure):
            _fields_=[("attrs",W.DWORD),("created",W.FILETIME),("accessed",W.FILETIME),("modified",W.FILETIME),
                        ("volume",W.DWORD),("size_high",W.DWORD),("size_low",W.DWORD),
                        ("links",W.DWORD),("index_high",W.DWORD),("index_low",W.DWORD)]
        self.W=W;self.US=UnicodeString;self.OA=ObjectAttributes;self.IOS=IoStatusBlock;self.HI=HandleInfo
        self.k=C.WinDLL("kernel32",use_last_error=True);self.nt=C.WinDLL("ntdll")
        self.nt.NtCreateFile.argtypes=[C.POINTER(W.HANDLE),W.ULONG,C.POINTER(ObjectAttributes),C.POINTER(IoStatusBlock),
                   C.c_void_p,W.ULONG,W.ULONG,W.ULONG,W.ULONG,C.c_void_p,W.ULONG]
        self.nt.NtCreateFile.restype=C.c_long
        self.k.GetFileInformationByHandle.argtypes=[W.HANDLE,C.POINTER(HandleInfo)]
        self.k.GetFileInformationByHandle.restype=W.BOOL
        self.k.GetFileInformationByHandleEx.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD]
        self.k.GetFileInformationByHandleEx.restype=W.BOOL
        self.k.GetFileType.argtypes=[W.HANDLE];self.k.GetFileType.restype=W.DWORD
        self.k.ReadFile.argtypes=[W.HANDLE,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p]
        self.k.ReadFile.restype=W.BOOL
        self.k.CloseHandle.argtypes=[W.HANDLE];self.k.CloseHandle.restype=W.BOOL
        self.k.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE]
        self.k.CreateFileW.restype=W.HANDLE
        self.k.GetFinalPathNameByHandleW.argtypes=[W.HANDLE,W.LPWSTR,W.DWORD,W.DWORD]
        self.k.GetFinalPathNameByHandleW.restype=W.DWORD
        self.k.GetDriveTypeW.argtypes=[W.LPCWSTR];self.k.GetDriveTypeW.restype=W.UINT
        self.k.GetVolumeInformationByHandleW.argtypes=[W.HANDLE,W.LPWSTR,W.DWORD,C.POINTER(W.DWORD),
              C.POINTER(W.DWORD),C.POINTER(W.DWORD),W.LPWSTR,W.DWORD]
        self.k.GetVolumeInformationByHandleW.restype=W.BOOL

    def final_path(self,handle):
        # Caminho normalizado DOS do objeto aberto, sem reabrir pelo nome.
        buf=C.create_unicode_buffer(32768)
        n=self.k.GetFinalPathNameByHandleW(handle,buf,len(buf),0)
        if not 0<n<len(buf):raise OSError("caminho final indisponível")
        return buf.value

    def open_root(self,path,*,listing=False):
        """Abre raiz configurada em disco fixo NTFS, sem seguir reparse final.
        A identidade de autorização é conferida pelo chamador, não inferida daqui.
        """
        path=os.fspath(path)
        drive,tail=ntpath.splitdrive(path)
        # Sem UNC, caminhos de dispositivo, caminhos relativos ou navegação.
        if (not re.fullmatch(r"[A-Za-z]:",drive) or not tail.startswith("\\")
                or "/" in path or ":" in tail or "\x00" in path
                or ntpath.normpath(path)!=path or tail=="\\"
                or any(not part or part.endswith(("."," ")) for part in tail[1:].split("\\"))):
            raise ValueError("raiz deve ser diretório absoluto local canônico")
        if self.k.GetDriveTypeW(drive+"\\")!=3:raise PermissionError("unidade não é disco fixo")
        # FILE_TRAVERSE | FILE_READ_ATTRIBUTES | SYNCHRONIZE, compartilhar leitura e escrita,
        # sem FILE_SHARE_DELETE; OPEN_EXISTING; BACKUP_SEMANTICS | OPEN_REPARSE_POINT.
        if type(listing) is not bool:raise ValueError("perfil de listagem inválido")
        h=self.k.CreateFileW(path,0x1000a0 | (1 if listing else 0),3,None,3,0x02200000,None)
        if h in (None,C.c_void_p(-1).value):raise C.WinError(C.get_last_error())
        try:
            # Normalização do handle deve confirmar o caminho DOS local.
            # Não autorizar junction para outro caminho, UNC ou dispositivo.
            if self.final_path(h).casefold()!=('\\\\?\\'+path).casefold():
                raise PermissionError("caminho final da raiz divergente")
            fs=C.create_unicode_buffer(32)
            if not self.k.GetVolumeInformationByHandleW(h,None,0,None,None,None,fs,len(fs)):
                raise C.WinError(C.get_last_error())
            if fs.value.upper()!="NTFS":raise PermissionError("somente NTFS no candidato D21")
            info=self.inspect(h)
            if not info.index or not info.attrs&DIRECTORY or info.attrs&(REPARSE|OFFLINE):
                raise PermissionError("raiz não é diretório regular local")
            return h,info
        except BaseException:
            self.close(h)
            raise


    def inspect(self,handle):
        h=self.HI()
        if self.k.GetFileType(handle)!=1 or not self.k.GetFileInformationByHandle(handle,C.byref(h)):
            raise OSError("handle não é disco ou metadados indisponíveis")
        def merge(hi,lo):return (hi<<32)|lo
        def stamp(t):return merge(t.dwHighDateTime,t.dwLowDateTime)
        return Info(h.volume,merge(h.index_high,h.index_low),h.attrs,h.links,merge(h.size_high,h.size_low),
                    stamp(h.modified),stamp(h.created))

    def directory_entries(self,handle,deadline):
        """Enumeração pela raiz aberta: sem glob, caminho reaberto ou recursão."""
        information_class=11  # FileIdBothDirectoryRestartInfo
        while True:
            if time.monotonic()>=deadline:raise TimeoutError("prazo da listagem")
            buf=C.create_string_buffer(65536)
            if not self.k.GetFileInformationByHandleEx(handle,information_class,buf,len(buf)):
                error=C.get_last_error()
                if error==18:return  # ERROR_NO_MORE_FILES
                raise C.WinError(error)
            information_class=10  # FileIdBothDirectoryInfo
            yield from parse_directory_buffer(buf.raw)

    def open_relative(self,root_handle,name):
        if not safe_basename(name):raise ValueError("nome fora do perfil")
        w=self.W;buf=C.create_unicode_buffer(name);length=len(name.encode("utf-16-le"))
        src=self.US(length,length+2,C.cast(buf,C.c_void_p))
        attrs=self.OA(C.sizeof(self.OA),root_handle,C.pointer(src),0x40,None,None)
        ios=self.IOS();out=w.HANDLE()
        # FILE_READ_DATA | FILE_READ_ATTRIBUTES | SYNCHRONIZE; somente compartilhamento
        # de leitura, FILE_OPEN, NON_DIRECTORY | SYNCHRONOUS_NONALERT | OPEN_REPARSE_POINT.
        status=self.nt.NtCreateFile(C.byref(out),0x100081,C.byref(attrs),C.byref(ios),None,0,1,1,0x200060,None,0)
        if status!=0 or not out.value:
            if out.value:self.close(out)
            raise OSError("abertura relativa recusada")
        try:
            if ntpath.basename(self.final_path(out))!=name:
                raise ValueError("nome real do arquivo diverge do autorizado")
            return out
        except BaseException:
            self.close(out)
            raise

    def read(self,handle,size):
        data=C.create_string_buffer(size);n=self.W.DWORD()
        if not self.k.ReadFile(handle,data,size,C.byref(n),None):raise C.WinError(C.get_last_error())
        return data.raw[:n.value]

    def close(self,handle):
        if not self.k.CloseHandle(handle):raise C.WinError(C.get_last_error())

def read_verified(root_handle,root_identity,name,capability,*,needle=None,timeout=30,api=None):
    """Duas observações por handles distintos; API injetável só para testes.
    Não retorna recibo de produção. Timeout de cooperação entre chamadas síncronas.
    """
    if not safe_basename(name) or capability not in {"files.sha256","files.stat","files.text_count","files.line_count","files.word_count","files.text_stats"}:
        raise ValueError("nome ou capacidade fora da sonda")
    if (not isinstance(root_identity,tuple) or len(root_identity)!=2 or
        any(type(x) is not int or x<0 for x in root_identity) or not root_identity[1] or
        type(timeout) not in (int,float) or not 0<timeout<=30):
        raise ValueError("identidade ou prazo inválido")
    if capability=="files.text_count":
        if not isinstance(needle,str) or not 1<=len(needle)<=80 or not needle.isprintable() or '"' in needle or not needle.strip():
            raise ValueError("literal inválido")
    elif needle is not None:raise ValueError("literal não aplicável")
    backend=NativeWindows() if api is None else api
    deadline=time.monotonic()+timeout
    def check_time():
        if time.monotonic()>=deadline:raise TimeoutError("prazo da sonda excedido")
    def check_root():
        check_time();root=backend.inspect(root_handle)
        if (root.identity!=root_identity or not root.attrs&DIRECTORY or root.attrs&(REPARSE|OFFLINE)):
            raise ValueError("identidade ou atributos da raiz divergentes")
    def observe():
        check_root();h=backend.open_relative(root_handle,name)
        try:
            before=backend.inspect(h)
            if (before.volume!=root_identity[0] or not before.index or before.attrs&(DIRECTORY|REPARSE|OFFLINE)
                or before.links!=1 or not 0<=before.size<=MAX_FILE):
                raise ValueError("arquivo inseguro ou tamanho excedido")
            raw=bytearray()
            if capability!="files.stat":
                while True:
                    check_time();block=backend.read(h,min(65536,MAX_FILE+1-len(raw)))
                    if not isinstance(block,bytes):raise ValueError("bloco inválido")
                    if not block:break
                    raw.extend(block)
                    if len(raw)>MAX_FILE:raise ValueError("limite de bytes excedido")
                if len(raw)!=before.size:raise ValueError("tamanho divergente")
            after=backend.inspect(h)
            if before!=after:raise ValueError("arquivo mudou durante observação")
            check_root()
            result={"path":name,"bytes":before.size}
            if capability!="files.stat":
                result["sha256"]=hashlib.sha256(raw).hexdigest()
                if capability!="files.sha256":result.update(measure_text(raw,capability,needle))
            return before,result
        finally:backend.close(h)
    first=observe();second=observe();check_time()
    if first!=second:raise ValueError("observações divergentes")
    return second[1]


@dataclass(frozen=True)
class DirectoryEntry:
    name:str
    index:int
    attrs:int
    size:int
    modified:int
    created:int


def parse_directory_buffer(raw):
    """FILE_ID_BOTH_DIR_INFO (ABI Win32), dados UTF-16LE sem terminador.
    O último registro tem NextEntryOffset zero. Nunca interpretar padding.
    """
    pos=0
    while True:
        # FileName começa no offset 104; FileId no 96 (alinhamento de 8).
        if pos+104>len(raw):raise ValueError("registro de diretório truncado")
        nxt,_,created,_,modified,_,size,_,attrs,length=struct.unpack_from("<IIqqqqqqII",raw,pos)
        if not 0<length<=510 or length%2:raise ValueError("comprimento de nome inválido")
        end=pos+104+length
        if end>len(raw) or (nxt and (nxt%8 or pos+nxt<end or pos+nxt+104>len(raw))):
            raise ValueError("offset de diretório inválido")
        name=raw[pos+104:end].decode("utf-16-le")
        if "\x00" in name or "\\" in name or "/" in name:raise ValueError("nome de diretório malformado")
        index=struct.unpack_from("<Q",raw,pos+96)[0]
        yield DirectoryEntry(name,index,attrs,size,modified,created)
        if not nxt:return
        pos+=nxt


def list_verified(root_handle,root_identity,max_entries,*,timeout=30,api=None):
    """D28: duas enumerações completas e verificações de identidade por handle.
    O limite conta também diretórios e entradas rejeitadas, exceto . e ...
    Não promete snapshot atômico nem identidade do arquivo entre tarefas.
    """
    if type(max_entries) is not int or not 1<=max_entries<=50 or type(timeout) not in (int,float) or not 0<timeout<=30:
        raise ValueError("limite de listagem inválido")
    if (type(root_identity) is not tuple or len(root_identity)!=2 or
        any(type(x) is not int or x<0 for x in root_identity) or not root_identity[1]):
        raise ValueError("identidade de raiz inválida")
    backend=NativeWindows() if api is None else api
    deadline=time.monotonic()+timeout
    def check_time():
        if time.monotonic()>=deadline:raise TimeoutError("prazo de listagem excedido")
    def root_info():
        check_time();root=backend.inspect(root_handle)
        if root.identity!=root_identity or not root.attrs&DIRECTORY or root.attrs&(REPARSE|OFFLINE):
            raise ValueError("identidade ou atributos da raiz divergentes")
        return root
    def scan():
        before=root_info();entries=[]
        for item in backend.directory_entries(root_handle,deadline):
            check_time()
            if item.name in (".",".."):continue
            if len(entries)>=max_entries:raise ValueError("limite de entradas excedido")
            entries.append(item)
        counts={}
        for item in entries:counts[item.name.casefold()]=counts.get(item.name.casefold(),0)+1
        observed=[]
        for item in sorted(entries,key=lambda x:x.name):
            check_time()
            info=None
            if (safe_basename(item.name) and counts[item.name.casefold()]==1 and
                not item.attrs&(DIRECTORY|REPARSE|OFFLINE) and item.index and 0<=item.size<=MAX_FILE):
                h=backend.open_relative(root_handle,item.name)
                try:
                    info=backend.inspect(h)
                    if ((info.volume,info.index)!=(root_identity[0],item.index)
                        or (info.attrs,info.size,info.modified,info.created)!=(item.attrs,item.size,item.modified,item.created)
                        or info.attrs&(DIRECTORY|REPARSE|OFFLINE)):
                        raise ValueError("entrada mudou entre enumeração e abertura")
                finally:backend.close(h)
            observed.append((item,info))
        if root_info()!=before:raise ValueError("raiz mudou durante listagem")
        return before,observed
    first=scan();second=scan();check_time()
    if first!=second:raise ValueError("enumerações divergentes")
    return {"entries":[item.name for item,info in second[1] if info is not None and info.links==1]}
