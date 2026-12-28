"""Bancada opt-in: reúne sondas nativas D9/D10 em subprocessos fixos.
Somente Windows real + aprovação explícita; não emite receipt ou instala nada.
"""
import argparse,json,os,platform,subprocess,sys
from pathlib import Path

LABS=("windows_native_lab.py","windows_mission_lab.py")

def run_labs(*,approved=False):
    if approved is not True:raise PermissionError("autorize a bancada com --allow-native")
    if os.name!="nt":raise RuntimeError("Windows nativo necessário; nenhuma sonda executada")
    folder=Path(__file__).resolve().parent
    results=[]
    for name in LABS:
        try:
            r=subprocess.run([sys.executable,"-I",str(folder/name)],cwd=folder,
                capture_output=True,text=True,timeout=120,check=False)
            results.append({"lab":name,"status":"passed" if r.returncode==0 else "failed","returncode":r.returncode})
        except subprocess.TimeoutExpired:results.append({"lab":name,"status":"timeout","returncode":None})
        except OSError:results.append({"lab":name,"status":"unavailable","returncode":None})
    return {"platform":platform.system(),"python":platform.python_version(),"labs":results,
            "passed":all(r["status"]=="passed" for r in results),"homologated":False}

def main():
    p=argparse.ArgumentParser();p.add_argument("--allow-native",action="store_true");a=p.parse_args()
    try:r=run_labs(approved=a.allow_native)
    except (PermissionError,RuntimeError) as exc:
        print(json.dumps({"executed":False,"reason":str(exc),"homologated":False},ensure_ascii=False))
        return 2
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r["passed"] else 1

if __name__=="__main__":raise SystemExit(main())
