"""Adaptador de laboratório POSIX, leitura limitada; sem shell ou efeitos externos."""
import hashlib
import json
import os
import re
import sqlite3
import stat
import time
from pathlib import Path
from .protocolo import canonical, digest, utc, validate
from .text_metrics import measure_text
from .proof import observation_valid, receipt_correlated, proof_hash_valid, verified_observation, unverified_outcome_valid

CAPS = {"files.list", "files.sha256", "files.stat", "files.text_count", "files.line_count", "files.word_count", "files.text_stats"}
MAX_FILE = 1024 * 1024
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")

def platform_profile():
    """Detecta pré-requisitos, não simula Windows nem atesta homologação."""
    supported = (os.name == "posix" and hasattr(os,"O_NOFOLLOW") and hasattr(os,"O_DIRECTORY")
                 and os.open in os.supports_dir_fd and os.scandir in os.supports_fd)
    return {"platform": os.name, "adapter": "posix-readonly" if supported else None,
            "available": supported, "capabilities": sorted(CAPS) if supported else []}

def valid_needle(needle):
    return isinstance(needle,str) and 1 <= len(needle) <= 80 and needle.isprintable() and '"' not in needle and bool(needle.strip())

class Executor:
    # Perfil padrão D20 preservado; subclasses candidatas têm vínculo distinto.
    _caps = CAPS
    _adapter_id = "posix-readonly-d8"
    _adapter_version = "1.6.0"

    def _check_platform(self):
        if not platform_profile()["available"]:
            raise RuntimeError("adaptador não homologado nesta plataforma")

    def _open_root(self,root,strict_static):
        self.root = Path(root).resolve(strict=True)
        self.rootfd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            st = os.fstat(self.rootfd)
            return [str(self.root),st.st_dev,st.st_ino]+(["strict-static-d10"] if strict_static else [])
        except BaseException:
            self._close_root()
            raise

    def _close_root(self):
        os.close(self.rootfd)

    def __init__(self, db_path, root, authorized_mission, *, strict_static=False, read_only=False):
        # A configuração local confiável é independente da mensagem EXEGESE.
        validate("mission", authorized_mission)
        self._check_platform()
        self.policy = json.loads(canonical(authorized_mission))
        if type(strict_static) is not bool or type(read_only) is not bool:raise ValueError("perfil inválido")
        self.read_only=read_only
        from .static_grants import StaticGrants
        self.grants=StaticGrants(self.policy) if strict_static else None
        search=[c for c in self.policy["criteria"] if c["predicate_id"] in ("files.locate_sha256","files.locate_text","files.locate_lines")]
        self.search=None
        if search:
            a=search[0]["arguments"];pred=search[0]["predicate_id"]
            if (len(self.policy["criteria"])!=1 or type(a.get("max_candidates")) is not int
                or not 1<=a["max_candidates"]<=49 or a["max_candidates"]+1>self.policy["budget"]["max_tasks"]):
                raise PermissionError("limite de busca inválido")
            if pred=="files.locate_sha256":
                if set(a)!={"sha256","max_candidates"} or not isinstance(a["sha256"],str) or not re.fullmatch("[a-f0-9]{64}",a["sha256"]):
                    raise PermissionError("digest inválido")
                cap="files.sha256"
            elif pred=="files.locate_lines":
                if (set(a)!={"min_lines","max_candidates","wave_size"} or type(a["min_lines"]) is not int
                    or not 1<=a["min_lines"]<=MAX_FILE or type(a["wave_size"]) is not int
                    or not 1<=a["wave_size"]<=a["max_candidates"]):
                    raise PermissionError("critério de linhas ou onda inválido")
                cap="files.line_count"
            else:
                if set(a)!={"needle","min_count","max_candidates"} or not valid_needle(a["needle"]) or type(a["min_count"]) is not int or not 1<=a["min_count"]<=1048576:
                    raise PermissionError("critério textual inválido")
                cap="files.text_count"
            if not {"files.list",cap}<=set(self.policy["allowed_capabilities"]) or "read_only" not in self.policy["allowed_effects"]:
                raise PermissionError("política de busca inválida")
            self.search={**a,"capability":cap}
        binding = digest([self.policy,*self._open_root(root,strict_static)])
        self.db = None
        try:
            if read_only:
                path=Path(db_path).resolve(strict=True)
                self.db=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=2)
                # Observador não cria journal nem vínculo e não registra telemetria.
                row=self.db.execute("SELECT config FROM binding WHERE id=1").fetchone()
                if row is None or row[0]!=binding:
                    raise PermissionError("banco vinculado a outra missão ou raiz")
                self.db.execute("SELECT id FROM receipts LIMIT 0")
            else:
                self.db = sqlite3.connect(db_path)
                self.db.execute("CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, request TEXT NOT NULL, receipt TEXT NOT NULL, evidence TEXT)")
                self.db.execute("CREATE TABLE IF NOT EXISTS binding (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL)")
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO binding VALUES(1,?)", (binding,))
                    if self.db.execute("SELECT config FROM binding WHERE id=1").fetchone()[0] != binding:
                        raise PermissionError("banco vinculado a outra missão ou raiz")
        except BaseException:
            try:
                if self.db is not None:self.db.close()
            finally:self._close_root()
            raise

    def close(self):
        try:self.db.close()
        finally:self._close_root()

    def _check(self, cmd):
        m = self.policy
        if self.grants is not None:self.grants.check(cmd)
        c = cmd["capability"]
        if cmd["scope"] != m["scope"] or cmd["mission_id"] != m["mission_id"]:
            raise PermissionError("escopo não autorizado localmente")
        if c not in self._caps or c not in m["allowed_capabilities"] or cmd["effect_class"] != "read_only" or "read_only" not in m["allowed_effects"]:
            raise PermissionError("capacidade/efeito não autorizado")
        if cmd["capability_version"] != "1.0.0" or cmd["timeout_seconds"] > min(30, m["budget"]["max_duration_seconds"]):
            raise PermissionError("versão ou orçamento incompatível")
        i = cmd["inputs"]
        if c == "files.list":
            valid = set(i) == {"path", "max_entries"} and i["path"] == "." and type(i["max_entries"]) is int and 1 <= i["max_entries"] <= 50
        elif c == "files.text_count":
            valid = set(i) == {"path","needle"} and isinstance(i["path"],str) and NAME.fullmatch(i["path"]) and valid_needle(i["needle"])
        else:
            valid = set(i) == {"path"} and isinstance(i["path"], str) and NAME.fullmatch(i["path"])
        if not valid:
            raise PermissionError("entrada fora do adaptador de laboratório")
        verifier = c + ".receipt"
        if (cmd["verifier"] != verifier or
            cmd["preconditions"] != [{"predicate_id": "scope.root.authorized", "arguments": {}}] or
            cmd["postconditions"] != [{"predicate_id": verifier, "arguments": i.copy()}]):
            raise PermissionError("declaração de verificação incompatível")
        if cmd["task_id"] in cmd["depends_on"]:
            raise PermissionError("dependência própria")
        if self.search is not None:
            if c=="files.list":
                if cmd["task_id"]!="task-001" or cmd["depends_on"] or i!={"path":".","max_entries":50}:
                    raise PermissionError("listagem fora do plano de busca")
            elif c==self.search["capability"]:
                if c=="files.text_count" and i["needle"]!=self.search["needle"]:raise PermissionError("literal fora da busca")
                tid=cmd["task_id"]
                if (not re.fullmatch(r"task-[0-9]{3}",tid) or not 2<=int(tid[5:])<=self.search["max_candidates"]+1
                    or cmd["depends_on"]!=["task-001"]):
                    raise PermissionError("candidato fora do plano de busca")
            else:
                raise PermissionError("capacidade fora da busca")
        # O Executor exige recibos locais dos predecessores; ÍMPETO verifica critérios.

    def catalog(self):
        if "read_only" not in self.policy["allowed_effects"]:
            return {}
        caps=self._caps if self.grants is None else self._caps & self.grants.capabilities()
        return {c: {"version": "1.0.0", "effect": "read_only"} for c in sorted(caps)
                if c in self.policy["allowed_capabilities"]}

    def _rows(self):
        return [json.loads(row[0]) for row in self.db.execute("SELECT receipt FROM receipts")]

    def _adapter_matches(self,receipt):
        return True  # preserve the legacy POSIX receipt acceptance profile

    def _saved_outcome(self, cmd, key, row):
        """Reconciliar recibo já persistido; nunca executar para reparar prova."""
        if row[0] != digest(cmd):
            raise ValueError("colisão de idempotência")
        try:
            r=json.loads(row[1]);e=json.loads(row[2]) if row[2] else None
            if not receipt_correlated(cmd,r) or r["receipt_id"]!="receipt-"+key or not self._adapter_matches(r):
                raise ValueError("recibo persistido divergente")
            if r["status"]=="succeeded":
                if not verified_observation(cmd,r,e):
                    raise ValueError("evidência persistida inválida")
                if self.grants is not None and not self.grants.criterion_met(cmd,e):
                    raise ValueError("critério persistido divergente")
            elif (not unverified_outcome_valid(r,e)
                  or r["status"]!="failed" or r["effect_status"]!="none"):
                raise ValueError("estado persistido incompatível")
            return r,e
        except Exception as exc:
            raise ValueError("recibo armazenado não pode ser reconciliado") from exc

    def _dependencies(self, cmd):
        if not cmd["depends_on"]:
            return
        completed={}
        ambiguous=set()
        for key,request,body,stored in self.db.execute("SELECT id,request,receipt,evidence FROM receipts"):
            try:
                r=json.loads(body)
                if r["task_id"] not in cmd["depends_on"]:
                    continue
                validate("result",r)
                e=json.loads(stored) if stored else None
                v=r["verification"]
                cap=v["verifier"].removesuffix(".receipt")
                if (r["scope"]!=cmd["scope"] or r["mission_id"]!=cmd["mission_id"]
                    or r["receipt_id"]!="receipt-"+key or r["command_sha256"]!=request
                    or cap not in self.catalog() or v["verifier"]!=cap+".receipt"
                    or not self._adapter_matches(r) or not proof_hash_valid(r,e)):
                    continue
                # No perfil estático, a política local conhece os inputs e o
                # critério do predecessor, mesmo sem reconstituir seu comando.
                if self.grants is not None and not self.grants.verified_predecessor(r["task_id"],cap,e):
                    continue
                # O banco anterior guarda o digest do comando, não seus inputs.
                # Validar o que a prova permite sem reconstruir uma autorização.
                if cap=="files.list":
                    inputs={"max_entries":50}
                else:
                    path=e.get("path")
                    if not isinstance(path,str) or NAME.fullmatch(path) is None:
                        continue
                    # Sem literal original, só testamos o limite físico mais
                    # permissivo (um byte por ocorrência), nunca reautorizamos.
                    inputs={"path":path,"needle":"x"}
                if not observation_valid({"capability":cap,"inputs":inputs},e):
                    continue
                if r["task_id"] in completed:
                    ambiguous.add(r["task_id"])
                completed[r["task_id"]]=(r,e)
            except Exception:
                # Um recibo inválido nunca habilita uma dependência.
                continue
        if ambiguous or not set(cmd["depends_on"]).issubset(completed):
            raise PermissionError("predecessor sem recibo local verificado")
        if self.search is not None and cmd["capability"]==self.search["capability"]:
            r,e=completed["task-001"]
            if (r["verification"]["verifier"]!="files.list.receipt"
                or cmd["inputs"]["path"] not in e["entries"]):
                raise PermissionError("nome não consta da listagem comprovada")

    def lookup(self, cmd):
        """Reconciliação sem executar, com mesmo escopo e hash do comando."""
        validate("command", cmd)
        self._check(cmd)
        key = digest([cmd["scope"], cmd["mission_id"], cmd["idempotency_key"]])
        # Consulta consistente: None somente se não existe recibo da
        # tarefa, não apenas porque a chave solicitada é diferente.
        self.db.execute("SAVEPOINT receipt_lookup")
        try:
            row = self.db.execute("SELECT request,receipt,evidence FROM receipts WHERE id=?", (key,)).fetchone()
            count=sum(r["task_id"]==cmd["task_id"] for r in self._rows())
            if count > 1 or (row is None and count):
                raise ValueError("identidade de recibo da tarefa divergente")
            if row is None:
                return None
            outcome = self._saved_outcome(cmd,key,row)
            self._dependencies(cmd)
            return outcome
        finally:
            self.db.execute("RELEASE receipt_lookup")

    def _observe(self, cmd, deadline):
        i = cmd["inputs"]
        def check_time():
            if time.monotonic() >= deadline:
                raise TimeoutError("limite de observação")
        check_time()
        if cmd["capability"] == "files.list":
            names = []
            with os.scandir(self.rootfd) as scan:
                for index, item in enumerate(scan):
                    check_time()
                    if index >= i["max_entries"]:
                        raise ValueError("limite de entradas excedido")
                    if item.is_file(follow_symlinks=False):
                        names.append(item.name)
            return {"entries": sorted(names)}
        # Nome simples relativo ao descritor aberto; não segue links.
        fd = os.open(i["path"], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.rootfd)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > MAX_FILE:
                raise ValueError("arquivo não regular, hardlink ou tamanho excedido")
            if cmd["capability"] == "files.stat":
                check_time()
                return {"path": i["path"], "bytes": before.st_size}
            h = hashlib.sha256()
            buffer = bytearray() if cmd["capability"] in {"files.text_count","files.line_count","files.word_count","files.text_stats"} else None
            size = 0
            while True:
                check_time()
                block = os.read(fd, 65536)
                if not block:
                    break
                size += len(block)
                if size > MAX_FILE:
                    raise ValueError("limite de bytes excedido")
                h.update(block)
                if buffer is not None: buffer.extend(block)
            after = os.fstat(fd)
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_ino) or size != after.st_size:
                raise ValueError("arquivo mudou durante leitura")
            if buffer is not None:
                metrics=measure_text(buffer,cmd["capability"],i.get("needle"))
                check_time()
                return {"path":i["path"],**metrics,"bytes":size,"sha256":h.hexdigest()}
            return {"path": i["path"], "sha256": h.hexdigest(), "bytes": size}
        finally:
            os.close(fd)

    def _observe_verified(self,cmd,deadline):
        first=self._observe(cmd,deadline)
        second=self._observe(cmd,deadline)
        if first!=second:raise ValueError("observações divergentes")
        return second

    def execute(self, cmd):
        if self.read_only:raise PermissionError("observador não executa")
        validate("command", cmd)
        self._check(cmd)  # antes inclusive da leitura de recibos
        key = digest([cmd["scope"], cmd["mission_id"], cmd["idempotency_key"]])
        request = digest(cmd)
        # Serialização SQLite do adaptador D1; somente leitura de arquivos.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self._dependencies(cmd)
            row = self.db.execute("SELECT request,receipt,evidence FROM receipts WHERE id=?", (key,)).fetchone()
            if row:
                if sum(r["task_id"] == cmd["task_id"] for r in self._rows()) > 1:
                    raise ValueError("identidade de recibo da tarefa divergente")
                return self._saved_outcome(cmd,key,row)
            if any(r["task_id"] == cmd["task_id"] for r in self._rows()):
                raise ValueError("tarefa já possui recibo sob outra chave")
            count = self.db.execute("SELECT count(*) FROM receipts").fetchone()[0]
            # Banco dedicado por missão/escopo na configuração piloto.
            if count >= self.policy["budget"]["max_tasks"]:
                raise PermissionError("orçamento local esgotado")
            started = utc()
            evidence = None
            verification = {"verifier": cmd["verifier"], "status": "not_run", "checks": []}
            try:
                deadline = time.monotonic() + cmd["timeout_seconds"]
                second = self._observe_verified(cmd, deadline)
                if (time.monotonic() >= deadline
                    or not observation_valid(cmd,second)):
                    raise ValueError("observações divergentes, inválidas ou prazo excedido")
                if self.grants is not None and not self.grants.criterion_met(cmd,second):
                    raise ValueError("critério estático não comprovado")
                evidence = second
                fingerprint = digest(evidence)
                verification.update(status="passed", evidence_sha256=fingerprint,
                    checks=[{"predicate_id": cmd["verifier"], "passed": True, "evidence_ref": "sha256:" + fingerprint}])
                status, effects, summary = "succeeded", "verified", "Duas observações compatíveis."
            except (OSError, ValueError, TimeoutError):
                status, effects, summary = "failed", "none", "Observação não pôde ser verificada."
                verification["status"] = "failed"
            receipt = {
                **{k: cmd[k] for k in ("schema_version", "mission_id", "task_id", "command_id")},
                "scope": cmd["scope"].copy(),
                "receipt_id": "receipt-" + key, "command_sha256": request,
                "adapter_id": self._adapter_id, "adapter_version": self._adapter_version,
                "status": status, "effect_status": effects, "verification": verification,
                "result_summary": summary, "started_at": started, "ended_at": utc(), "fixture": False,
            }
            if not receipt_correlated(cmd,receipt):
                # Relógio civil pode regredir; não persistir um recibo incoerente.
                # O prazo monotônico e a autorização permanecem independentes.
                raise ValueError("recibo produzido sem cronologia coerente")
            self.db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (key, request, canonical(receipt), canonical(evidence) if evidence is not None else None))
            return receipt, evidence
