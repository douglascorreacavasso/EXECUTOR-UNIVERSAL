"""D11: criação de texto e rollback restrito em sandbox POSIX privada.
Apenas configuração local confiável; sem worker, shell, catálogo ou D0 receipt.
A raiz pertence ao operador e precisa ser exclusiva: não protege de processo
hostil rodando com o mesmo UID, nem de mudanças externas durante unlink.
"""
import hashlib,json,os,re,sqlite3,stat
from pathlib import Path
from .protocolo import canonical,digest,validate

LIMIT=65536
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,75}\.txt\Z")
HEX=re.compile(r"[a-f0-9]{64}\Z")

class SandboxArtifacts:
    def __init__(self,db_path,root,mission):
        validate("mission",mission)
        if (os.name!="posix" or not hasattr(os,"O_NOFOLLOW") or not hasattr(os,"O_DIRECTORY") or
            not all(f in os.supports_dir_fd for f in (os.open,os.stat,os.unlink))):
            raise RuntimeError("sandbox POSIX necessária")
        if ("sandbox_write" not in mission["allowed_effects"] or "sandbox.text.create" not in mission["allowed_capabilities"]
            or len(mission["criteria"])>min(16,mission["budget"]["max_tasks"])):
            raise PermissionError("missão não autoriza sandbox")
        self._grants={}
        for i,c in enumerate(json.loads(canonical(mission["criteria"])),1):
            a=c["arguments"]
            if (c["predicate_id"]!="sandbox.text.created" or set(a)!={"name","sha256","max_bytes"} or
                not isinstance(a["name"],str) or not NAME.fullmatch(a["name"]) or
                not isinstance(a["sha256"],str) or not HEX.fullmatch(a["sha256"]) or
                type(a["max_bytes"]) is not int or not 0<=a["max_bytes"]<=LIMIT):
                raise PermissionError("critério fora do perfil sandbox")
            self._grants[f"task-{i:03d}"]=a
        names=[a["name"].casefold() for a in self._grants.values()]
        if len(set(names))!=len(names):raise ValueError("nomes duplicados")
        root=Path(root).absolute();db=Path(db_path).resolve()
        if db==root.resolve() or root.resolve() in db.parents:raise ValueError("journal deve ficar fora da sandbox")
        self.fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        self.db=None
        try:
            st=self._root()
            self.db=sqlite3.connect(db)
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS sandbox_binding(id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS artifacts(task TEXT PRIMARY KEY,name TEXT NOT NULL,sha TEXT NOT NULL,
                    bytes INTEGER NOT NULL,state TEXT NOT NULL,dev TEXT,ino TEXT,reason TEXT);
            """)
            value=digest([mission,str(root),st.st_dev,st.st_ino,"sandbox-text-d11"])
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO sandbox_binding VALUES(1,?)",(value,))
                if self.db.execute("SELECT value FROM sandbox_binding WHERE id=1").fetchone()[0]!=value:
                    raise PermissionError("journal vinculado a outra raiz/missão")
        except BaseException:
            if self.db is not None:self.db.close()
            os.close(self.fd);raise

    def _root(self):
        st=os.fstat(self.fd)
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or stat.S_IMODE(st.st_mode)!=0o700:
            raise PermissionError("raiz deve ser privada 0700 e do usuário local")
        return st

    def close(self):
        self.db.close();os.close(self.fd)

    def _grant(self,task):
        if not isinstance(task,str) or task not in self._grants:raise PermissionError("tarefa não autorizada")
        return self._grants[task]

    def report(self,task):
        self._grant(task)
        r=self.db.execute("SELECT task,name,sha,bytes,state,dev,ino,reason FROM artifacts WHERE task=?",(task,)).fetchone()
        if r is None:return None
        return dict(zip(("task_id","name","sha256","bytes","state","device","inode","reason"),r))

    def _verify(self,name,expected_hash,size,identity,*,durable=False):
        self._root()
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=self.fd)
        try:
            before=os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_uid!=os.geteuid()
                or stat.S_IMODE(before.st_mode)!=0o600 or before.st_size!=size or
                (str(before.st_dev),str(before.st_ino))!=identity):
                raise PermissionError("identidade/metadados da criação divergentes")
            h=hashlib.sha256();count=0
            while True:
                block=os.read(fd,65536)
                if not block:break
                count+=len(block)
                if count>size:raise PermissionError("tamanho divergente")
                h.update(block)
            after=os.fstat(fd)
            if (count!=size or h.hexdigest()!=expected_hash or
                (before.st_size,before.st_mtime_ns,before.st_ctime_ns,before.st_nlink)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns,after.st_nlink)):
                raise PermissionError("conteúdo mudou")
            if durable:os.fsync(fd)
        finally:os.close(fd)

    def create(self,task,text,*,approved=False):
        if approved is not True:raise PermissionError("escrita exige autorização explícita")
        a=self._grant(task);self._root()
        if not isinstance(text,str) or "\x00" in text:raise ValueError("texto inválido")
        raw=text.encode("utf-8")
        if len(raw)>a["max_bytes"] or hashlib.sha256(raw).hexdigest()!=a["sha256"]:
            raise PermissionError("conteúdo fora do grant")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old=self.report(task)
            if old is not None:
                if old["state"]=="created":
                    self._verify(a["name"],a["sha256"],len(raw),(old["device"],old["inode"]))
                return old  # histórico; prepared/uncertain nunca reexecuta
            self.db.execute("INSERT INTO artifacts VALUES(?,?,?,?,'prepared',NULL,NULL,NULL)",(task,a["name"],a["sha256"],len(raw)))
        # journal confirmado antes de O_EXCL; crash não permite repetir abertura.
        try:
            fd=os.open(a["name"],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=self.fd)
        except FileExistsError:
            with self.db:self.db.execute("UPDATE artifacts SET state='blocked',reason='name_exists' WHERE task=? AND state='prepared'",(task,))
            return self.report(task)
        try:
            try:
                os.fchmod(fd,0o600)
                st=os.fstat(fd);identity=(str(st.st_dev),str(st.st_ino))
                # D12: identidade própria persistida antes de começar a escrita.
                with self.db:
                    if self.db.execute("UPDATE artifacts SET dev=?,ino=? WHERE task=? AND state='prepared'",(*identity,task)).rowcount!=1:
                        raise PermissionError("journal mudou")
                view=memoryview(raw)
                while view:
                    n=os.write(fd,view)
                    if n<=0:raise OSError("gravação incompleta")
                    view=view[n:]
                os.fsync(fd)
            finally:os.close(fd)
            os.fsync(self.fd)
            self._verify(a["name"],a["sha256"],len(raw),identity)
            with self.db:
                self.db.execute("UPDATE artifacts SET state='created',dev=?,ino=? WHERE task=? AND state='prepared'",(*identity,task))
        except Exception:
            with self.db:self.db.execute("UPDATE artifacts SET state='uncertain',reason='create_not_verified' WHERE task=? AND state='prepared'",(task,))
            raise
        return self.report(task)

    def rollback(self,task,*,approved=False):
        if approved is not True:raise PermissionError("rollback exige autorização")
        a=self._grant(task);self._root()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.report(task)
            if row is None:raise PermissionError("criação não comprovada")
            if row["state"]=="rolled_back":return row
            if row["state"]!="created":raise PermissionError("estado incerto ou bloqueado")
            identity=(row["device"],row["inode"])
            self._verify(a["name"],a["sha256"],row["bytes"],identity)
            self.db.execute("UPDATE artifacts SET state='rollback_pending' WHERE task=?",(task,))
        try:
            self._verify(a["name"],a["sha256"],row["bytes"],identity)
            # Raiz privada, operadores confiáveis; unlink não é atômico com stat.
            st=os.stat(a["name"],dir_fd=self.fd,follow_symlinks=False)
            if (str(st.st_dev),str(st.st_ino))!=identity or st.st_nlink!=1:
                raise PermissionError("identidade alterada")
            os.unlink(a["name"],dir_fd=self.fd);os.fsync(self.fd)
            with self.db:self.db.execute("UPDATE artifacts SET state='rolled_back' WHERE task=? AND state='rollback_pending'",(task,))
        except Exception:
            with self.db:self.db.execute("UPDATE artifacts SET state='uncertain',reason='rollback_not_verified' WHERE task=? AND state='rollback_pending'",(task,))
            raise
        return self.report(task)

    def inspect_recovery(self,task):
        """D12: observação sem mutação; nunca adota identidade desconhecida."""
        a=self._grant(task);self._root()
        row=self.report(task)
        if row is None:raise PermissionError("sem journal")
        try:os.stat(a["name"],dir_fd=self.fd,follow_symlinks=False)
        except FileNotFoundError:status="absent"
        else:
            if row["device"] is None or row["inode"] is None:status="unproven"
            else:
                try:self._verify(a["name"],a["sha256"],row["bytes"],(row["device"],row["inode"]))
                except (OSError,PermissionError):status="mismatch"
                else:status="verified"
        return {"journal":row,"observation":status}

    def reconcile(self,task,*,approved=False,confirmed_stopped=False):
        """Reclassifica somente após confirmação externa; nunca escreve/apaga arquivo."""
        if approved is not True or confirmed_stopped is not True:
            raise PermissionError("reconciliação exige aprovação e operador anterior parado")
        a=self._grant(task);self._root()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            obs=self.inspect_recovery(task);row=obs["journal"];status=obs["observation"]
            if row["state"] not in ("prepared","rollback_pending","uncertain"):
                raise PermissionError("estado não requer reconciliação")
            rollback=row["state"]=="rollback_pending" or row["reason"]=="rollback_not_verified"
            if status=="absent":
                # Ausência observada, não prova autoria da remoção nem que nunca existiu.
                os.fsync(self.fd)
                state="rolled_back" if rollback else "abandoned"
                reason="reconciled_absent"
            elif status=="verified":
                self._verify(a["name"],a["sha256"],row["bytes"],(row["device"],row["inode"]),durable=True)
                os.fsync(self.fd)
                state="created";reason="reconciled_present"
            else:
                return {"journal":row,"observation":status,"reconciled":False}
            self.db.execute("UPDATE artifacts SET state=?,reason=? WHERE task=?",(state,reason,task))
        return {"journal":self.report(task),"observation":status,"reconciled":True}

    def preview_rollback(self,tasks):
        """D13: plano de rollback em grupo, sem efeitos; ordem explícita e hash."""
        if (type(tasks) is not list or not 1<=len(tasks)<=16 or not all(isinstance(t,str) for t in tasks)
            or len(set(tasks))!=len(tasks)):
            raise ValueError("lista de tarefas inválida")
        rows=[]
        for t in tasks:
            a=self._grant(t);row=self.report(t)
            if row is None:
                rows.append({"task_id":t,"name":a["name"],"state":"unrecorded","observation":"unproven","eligible":False})
                continue
            obs=self.inspect_recovery(t);row=obs["journal"];status=obs["observation"]
            eligible=(row["state"]=="created" and status=="verified") or (row["state"]=="rolled_back" and status=="absent")
            rows.append({"task_id":t,"name":a["name"],"state":row["state"],"observation":status,
                         "sha256":row["sha256"],"bytes":row["bytes"],"device":row["device"],"inode":row["inode"],"eligible":eligible})
        binding=self.db.execute("SELECT value FROM sandbox_binding WHERE id=1").fetchone()[0]
        return {"tasks":rows,"ready":all(r["eligible"] for r in rows),
                "plan_sha256":digest([binding,rows]),"atomic":False}

    def rollback_batch(self,tasks,plan_sha256,*,approved=False):
        """Rollback sequencial; revalida plano e cada item, para na primeira divergência.
        Sem atomicidade multi-arquivo, sem retry automático. Raiz exclusiva D11/D12.
        """
        if approved is not True:raise PermissionError("rollback em grupo exige aprovação")
        plan=self.preview_rollback(tasks)
        if plan["ready"] is not True or plan["plan_sha256"]!=plan_sha256:
            raise PermissionError("prévia incompleta ou desatualizada")
        completed=[]
        for item in plan["tasks"]:
            task=item["task_id"]
            try:
                current=self.preview_rollback([task])["tasks"][0]
                if current!=item or current["eligible"] is not True:
                    raise PermissionError("item mudou após prévia")
                row=self.rollback(task,approved=True)
                if row["state"]!="rolled_back" or self.inspect_recovery(task)["observation"]!="absent":
                    raise PermissionError("pós-condição não verificada")
                completed.append(task)
            except (OSError,PermissionError,ValueError,sqlite3.Error):
                return {"status":"partial","completed":completed,"failed":task,
                        "remaining":tasks[len(completed)+1:],"atomic":False}
        return {"status":"completed","completed":completed,"failed":None,"remaining":[],"atomic":False}
