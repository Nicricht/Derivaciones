from contextlib import contextmanager
import csv,io,json,os,sqlite3
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from backend.engine import propose,anonymize

ROOT=Path(__file__).resolve().parents[1]
DB=Path(os.getenv("DERIVA_DB",str(ROOT/"data"/"demo.sqlite3")))
app=FastAPI(title="Deriva · apoyo a revisión",version="1.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_methods=["GET","POST"],allow_headers=["Content-Type"])

@contextmanager
def db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(DB)
    con.row_factory=sqlite3.Row
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS referrals(id TEXT PRIMARY KEY, texto TEXT NOT NULL, edad TEXT NOT NULL, proposal TEXT NOT NULL, decision TEXT)""")
        yield con
        con.commit()
    finally: con.close()

def seed():
    with db() as con:
        if con.execute("SELECT COUNT(*) FROM referrals").fetchone()[0]: return
        with (ROOT/"data/derivaciones.csv").open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                safe,_=anonymize(r["texto"])
                con.execute("INSERT OR IGNORE INTO referrals VALUES(?,?,?,?,NULL)",(r["derivacion_id"],safe,r["edad_rango"],json.dumps(propose(safe).dict(),ensure_ascii=False)))

def decode(row):
    return dict(id=row["id"],texto=row["texto"],edad=row["edad"],**json.loads(row["proposal"]),decision=json.loads(row["decision"]) if row["decision"] else None)

@app.get("/api/health")
def health(): return {"status":"ok","motor":"local"}

@app.get("/api/referrals")
def referrals():
    seed()
    with db() as con: return [decode(r) for r in con.execute("SELECT * FROM referrals ORDER BY id")]

class TextInput(BaseModel):
    texto:str=Field(max_length=12000)

@app.post("/api/propose")
def classify(body:TextInput): return propose(body.texto).dict()

class Decision(BaseModel):
    especialidad:Literal["Cardiología","Traumatología","Dermatología","Gastroenterología","Salud mental","Otra"]
    urgencia:Literal["Urgente","Preferente","Regular"]
    motivo:str=Field(min_length=3,max_length=500)

@app.post("/api/referrals/{rid}/decision")
def decide(rid:str,body:Decision):
    seed()
    decision=body.model_dump()
    decision["motivo"]=anonymize(decision["motivo"])[0]
    with db() as con:
        if not con.execute("SELECT 1 FROM referrals WHERE id=?",(rid,)).fetchone(): raise HTTPException(404,"Derivación no encontrada")
        con.execute("UPDATE referrals SET decision=? WHERE id=?",(json.dumps(decision,ensure_ascii=False),rid))
    return {"decision":decision}

@app.get("/api/metrics")
def metrics():
    return json.loads((ROOT/"results/metricas.json").read_text())

@app.get("/api/export")
def export():
    seed()
    f=io.StringIO()
    fields=["derivacion_id","especialidad","urgencia","explicacion","confianza"]
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
    with db() as con:
        for row in con.execute("SELECT * FROM referrals ORDER BY id"):
            p=decode(row)
            w.writerow(dict(derivacion_id=p["id"],**{k:p[k] for k in fields[1:]}))
    return StreamingResponse(iter([f.getvalue()]),media_type="text/csv; charset=utf-8",headers={"Content-Disposition":"attachment; filename=salida.csv"})

if (ROOT/"frontend/dist").exists():
    app.mount("/",StaticFiles(directory=ROOT/"frontend/dist",html=True),name="frontend")
