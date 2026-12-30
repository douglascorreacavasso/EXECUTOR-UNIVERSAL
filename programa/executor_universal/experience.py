"""Telemetria própria de adaptadores a partir de recibos persistidos."""
import sqlite3
from fractions import Fraction
from .protocolo import canonical,digest,validate
from .core import Executor
from .proof import receipt_correlated, verified_observation, unverified_outcome_valid

def context(m):
    s=m["scope"];return digest([s["receptor_id"],s["project_id"],s["scope_ref"]])

class OperationalExecutor:
    def __init__(self,db_path,root,mission,learning_db):
        self.base=Executor(db_path,root,mission)
        self.db=sqlite3.connect(learning_db)
        self.db.execute("""CREATE TABLE IF NOT EXISTS observations (receipt TEXT PRIMARY KEY,space TEXT NOT NULL,capability TEXT NOT NULL,version TEXT NOT NULL,adapter TEXT NOT NULL,success INTEGER NOT NULL,proof TEXT NOT NULL)""")
        self.db.commit()

    def close(self):self.base.close();self.db.close()
    def catalog(self):return self.base.catalog()

    def _observe(self,cmd,outcome):
        if outcome is None:return None
        receipt,evidence=outcome
        if not receipt_correlated(cmd,receipt):
            raise ValueError("recibo não correlacionado")
        ok=receipt["status"]=="succeeded"
        if ok:
            if not verified_observation(cmd,receipt,evidence):
                raise ValueError("evidência incompatível")
        elif (receipt["status"]!="failed" or receipt["effect_status"]!="none"
              or not unverified_outcome_valid(receipt,evidence)):
            raise ValueError("resultado indeterminado não é amostra de falha")
        proof=digest([cmd,receipt,evidence])
        record=(context(self.base.policy),cmd["capability"],cmd["capability_version"],receipt["adapter_id"],int(ok),proof)
        with self.db:
            old=self.db.execute("SELECT space,capability,version,adapter,success,proof FROM observations WHERE receipt=?",(receipt["receipt_id"],)).fetchone()
            if old is not None and old!=record:raise ValueError("recibo histórico conflitante")
            self.db.execute("INSERT OR IGNORE INTO observations VALUES(?,?,?,?,?,?,?)",(receipt["receipt_id"],*record))
        return outcome

    def execute(self,cmd):return self._observe(cmd,self.base.execute(cmd))
    def lookup(self,cmd):return self._observe(cmd,self.base.lookup(cmd))

    def rank(self,alternatives):
        if type(alternatives) is not list or not alternatives or not all(isinstance(c,str) for c in alternatives) or len(set(alternatives))!=len(alternatives):
            raise ValueError("alternativas inválidas")
        catalog=self.catalog()
        if set(alternatives)-set(catalog):raise PermissionError("capacidade não autorizada")
        stats={}
        for cap in alternatives:
            total,hits=self.db.execute("SELECT count(*),coalesce(sum(success),0) FROM observations WHERE space=? AND capability=? AND version=?",
                (context(self.base.policy),cap,catalog[cap]["version"])).fetchone()
            stats[cap]=(total,hits)
        rank=sorted(alternatives,key=lambda c:(-Fraction(stats[c][1]+1,stats[c][0]+2),c))
        return {"ranking":rank,"stats":{k:{"observations":n,"successes":h} for k,(n,h) in stats.items()}}
