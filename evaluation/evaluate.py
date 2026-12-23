import csv,json,collections
from pathlib import Path
from backend.engine import propose, baseline, anonymize
ROOT=Path(__file__).resolve().parents[1]
FIELDS=["derivacion_id","especialidad","urgencia","explicacion","confianza"]
def rows(path):
    with open(path,encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def evaluate():
    data=rows(ROOT/"data/derivaciones.csv")
    # Predictions are produced before reading labels. No fit or per-ID rules.
    preds={r["derivacion_id"]:propose(r["texto"]).dict() for r in data}
    base={r["derivacion_id"]:baseline(r["texto"]).dict() for r in data}
    labels=rows(ROOT/"data/etiquetas.csv")
    def metrics(pr):
        n=len(labels); urgent=[r for r in labels if r["urgencia"]=="Urgente"]
        return dict(n=n,especialidad=sum(pr[r["derivacion_id"]]["especialidad"]==r["especialidad"] for r in labels)/n,
            exactitud_urgencia=sum(pr[r["derivacion_id"]]["urgencia"]==r["urgencia"] for r in labels)/n,
            urgente_a_regular=sum(pr[r["derivacion_id"]]["urgencia"]=="Regular" for r in urgent),
            captura_segura_urgente=sum(pr[r["derivacion_id"]]["urgencia"] in ("Urgente","Revisión humana") for r in urgent)/len(urgent),
            revision_humana=sum(pr[r["derivacion_id"]]["urgencia"]=="Revisión humana" for r in labels)/n,
            matriz={u:dict(collections.Counter(pr[r["derivacion_id"]]["urgencia"] for r in labels if r["urgencia"]==u)) for u in ("Urgente","Preferente","Regular")})
    errors=[]
    for label in labels:
        k=label["derivacion_id"]
        for name,pr in [("NLP",preds),("Regla simple",base)]:
            p=pr[k]
            if any(p[f]!=label[f] for f in ("especialidad","urgencia")):
                errors.append(dict(id=k,modelo=name,esperado=label["especialidad"]+" / "+label["urgencia"],propuesta=p["especialidad"]+" / "+p["urgencia"],motivo=p["explicacion"]))
    result=dict(nlp=metrics(preds),baseline=metrics(base),total=len(data),privacidad_casos=sum(any(anonymize(r["texto"])[1].values()) for r in data),errores=errors)
    out=ROOT/"results";out.mkdir(exist_ok=True)
    with (out/"salida.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,extrasaction="ignore");w.writeheader()
        for k,p in preds.items(): w.writerow(dict(derivacion_id=k,**p))
    (out/"metricas.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="errores"},ensure_ascii=False,indent=2))
    return result
if __name__=="__main__": evaluate()
