"""Preparação D8: validação sintática conservadora, sem abrir arquivos ou habilitar execução.
A aprovação de nome NÃO comprova identidade, ausência de reparse point ou segurança da raiz.
"""
import re
import os

NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
RESERVED={"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}

def safe_basename(name):
    return (isinstance(name,str) and bool(NAME.fullmatch(name)) and not name.endswith(".")
            and name.split(".",1)[0].upper() not in RESERVED)

def preflight(names):
    if type(names) is not list or len(names)>50 or not all(isinstance(n,str) and len(n)<=256 for n in names):
        raise ValueError("lista de nomes inválida")
    accepted=[];rejected=[]
    counts={}
    for name in names:counts[name.casefold()]=counts.get(name.casefold(),0)+1
    for name in names:
        (accepted if safe_basename(name) and counts[name.casefold()]==1 else rejected).append(name)
    return {"platform":os.name,"adapter_available":False,"accepted_syntax":accepted,"rejected":rejected,
            "required_gate":"handles, identidade de volume/raiz, reparse points, hardlinks e ensaio Windows real"}
