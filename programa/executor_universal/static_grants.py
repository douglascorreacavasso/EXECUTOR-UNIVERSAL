"""D10: autorização independente por critério estático, sem importar ÍMPETO/EXEGESE."""
import re,json
from .protocolo import canonical,validate
from .goal_logic import goal_conflict
from .proof import observation_valid

LIMIT=1048576
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
def integer(v,lo=0,hi=LIMIT):return type(v) is int and lo<=v<=hi
def path(v):return isinstance(v,str) and bool(NAME.fullmatch(v))
def sha(v):return isinstance(v,str) and bool(re.fullmatch("[a-f0-9]{64}",v))
def needle(v):return isinstance(v,str) and 1<=len(v)<=80 and v.isprintable() and '"' not in v and bool(v.strip())

class StaticGrants:
    """Política opt-in, somente 1..16 critérios estáticos; dados copiados."""
    def __init__(self,mission):
        validate("mission",mission)
        self._mission=json.loads(canonical(mission))
        if "read_only" not in mission["allowed_effects"] or len(mission["criteria"])>min(16,mission["budget"]["max_tasks"]):
            raise PermissionError("orçamento/efeito fora do perfil estático")
        self._grants={}
        rules={
            "files.sha256.verified":("files.sha256",{}),
            "files.sha256.equals":("files.sha256",{"sha256":sha}),
            "files.stat.size_is":("files.stat",{"bytes":integer}),
            "files.stat.size_at_most":("files.stat",{"max_bytes":integer}),
            "files.text_count.at_least":("files.text_count",{"needle":needle,"min_count":lambda v:integer(v,1)}),
            "files.line_count.at_least":("files.line_count",{"min_lines":lambda v:integer(v,1)}),
            "files.word_count.at_least":("files.word_count",{"min_words":lambda v:integer(v,1)}),
            "files.text_stats.at_least":("files.text_stats",{"min_lines":lambda v:integer(v,1),"min_words":lambda v:integer(v,1)})}
        for i,c in enumerate(self._mission["criteria"],1):
            pred,a=c["predicate_id"],c["arguments"]
            if pred=="files.list.contains_any" and set(a)=={"min_count"} and integer(a["min_count"],1,50):
                cap,inputs="files.list",{"path":".","max_entries":50}
            elif pred in rules:
                cap,fields=rules[pred]
                if set(a)!={"path",*fields} or not path(a["path"]) or not all(fn(a[k]) for k,fn in fields.items()):
                    raise PermissionError("critério estático malformado")
                inputs={"path":a["path"]}
                if cap=="files.text_count":inputs["needle"]=a["needle"]
            else:raise PermissionError("critério não suportado no perfil estático")
            if cap not in mission["allowed_capabilities"]:raise PermissionError("capacidade não autorizada")
            self._grants[f"task-{i:03d}"]=(cap,inputs,pred,a)

        conflict=goal_conflict(self._mission["criteria"])
        if conflict is not None:
            raise PermissionError(f"critérios incompatíveis: {conflict[0]} e {conflict[1]}")

    def capabilities(self):return {x[0] for x in self._grants.values()}

    def check(self,cmd):
        validate("command",cmd)
        m=self._mission;g=self._grants.get(cmd["task_id"])
        if g is None:raise PermissionError("ID de tarefa não autorizado")
        cap,inputs,_,_=g
        verifier=cap+".receipt"
        if (cmd["scope"]!=m["scope"] or cmd["mission_id"]!=m["mission_id"]
            or cmd["capability"]!=cap or cmd["inputs"]!=inputs or cmd["effect_class"]!="read_only"
            or cmd["capability_version"]!="1.0.0" or not 1<=cmd["timeout_seconds"]<=min(30,m["budget"]["max_duration_seconds"])
            or cmd["verifier"]!=verifier or cmd["preconditions"]!=[{"predicate_id":"scope.root.authorized","arguments":{}}]
            or cmd["postconditions"]!=[{"predicate_id":verifier,"arguments":inputs}]
            or cmd["task_id"] in cmd["depends_on"] or not set(cmd["depends_on"])<=self._grants.keys()):
            raise PermissionError("comando fora do critério autorizado")
        return g

    def criterion_met(self,cmd,e):
        return self._criterion_met(self.check(cmd),e)

    def verified_predecessor(self,task_id,capability,evidence):
        """Revalidar observação e critério pela política independente persistida."""
        grant=self._grants.get(task_id)
        return (grant is not None and grant[0]==capability
                and observation_valid({"capability":capability,"inputs":grant[1]},evidence)
                and self._criterion_met(grant,evidence))

    @staticmethod
    def _criterion_met(grant,e):
        cap,inputs,pred,a=grant
        if type(e) is not dict:return False
        if cap=="files.list":
            xs=e.get("entries")
            return set(e)=={"entries"} and type(xs) is list and all(type(x) is str for x in xs) and xs==sorted(set(xs)) and a["min_count"]<=len(xs)<=50
        if e.get("path")!=inputs["path"] or not integer(e.get("bytes")):return False
        size=e["bytes"]
        if cap=="files.stat":
            return set(e)=={"path","bytes"} and (size==a["bytes"] if pred=="files.stat.size_is" else size<=a["max_bytes"])
        if not sha(e.get("sha256")):return False
        base={"path","bytes","sha256"}
        if cap=="files.sha256":
            return set(e)==base and (pred!="files.sha256.equals" or e["sha256"]==a["sha256"])
        if cap=="files.text_count":return set(e)==base|{"matches"} and integer(e.get("matches"),a["min_count"],size)
        if cap=="files.line_count":return set(e)==base|{"lines"} and integer(e.get("lines"),a["min_lines"],size)
        if cap=="files.word_count":return set(e)==base|{"words"} and integer(e.get("words"),a["min_words"],size)
        return (set(e)==base|{"lines","words","chars"} and integer(e.get("chars"),0,size)
                and integer(e.get("lines"),a["min_lines"],e["chars"]) and integer(e.get("words"),a["min_words"],e["chars"]))
