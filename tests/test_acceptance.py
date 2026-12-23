import csv,io, tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from backend import main
from backend.engine import anonymize,propose,baseline,contextual,PII,SPECIALTIES,URGENCIES
from evaluation.evaluate import evaluate,rows,ROOT

class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=rows(ROOT/"data/derivaciones.csv")
        cls.result=evaluate()
    def test_ca1(self):
        self.assertEqual(self.result["nlp"]["urgente_a_regular"],0)
        self.assertEqual(self.result["nlp"]["captura_segura_urgente"],1)
        self.assertLess(self.result["nlp"]["revision_humana"],1)
    def test_ca2(self):
        # Verify every actually matched synthetic identifier, both before the model and in the output.
        captured=[]
        def spy(text):
            captured.append(text)
            return contextual(text)
        affected=0; names=0
        for r in self.data:
            raw=r["texto"]; safe,counts=anonymize(raw)
            if not any(counts.values()): continue
            affected+=1; names+=counts["nombre"]
            p=propose(raw,spy)
            self.assertEqual(captured[-1],safe)
            self.assertNotEqual(raw,safe)
            for pattern in PII.values():
                self.assertIsNone(pattern.search(safe))
                self.assertIsNone(pattern.search(p.explicacion))
            for pattern in PII.values():
                for match in pattern.finditer(raw):
                    self.assertNotIn(match.group(),p.explicacion)
        self.assertEqual(affected,10)
        self.assertEqual(names,2)
    def test_ca3_csv(self):
        output=rows(ROOT/"results/salida.csv")
        self.assertEqual(len(output),120)
        self.assertEqual(len({r["derivacion_id"] for r in output}),120)
        self.assertEqual(list(output[0]),["derivacion_id","especialidad","urgencia","explicacion","confianza"])
        texts={r["derivacion_id"]:anonymize(r["texto"])[0] for r in self.data}
        for r in output:
            self.assertIn(r["especialidad"],SPECIALTIES)
            self.assertIn(r["urgencia"],URGENCIES)
            self.assertLessEqual(len(r["explicacion"].split()),30)
            cited=r["explicacion"].split("«")[-1].split("»")[0].rstrip(".")
            self.assertIn(cited,texts[r["derivacion_id"]])
    def test_ca4(self):
        def fail(_): raise TimeoutError("Simulación")
        text="Dolor de pecho opresivo con sudoración."
        b=baseline(text); p=propose(text,fail)
        self.assertEqual((p.urgencia,p.especialidad),(b.urgencia,b.especialidad))
        self.assertIn("respaldo",p.origen)
        self.assertEqual(propose("Texto ambiguo",fail).urgencia,"Revisión humana")
    def test_negation_and_empty(self):
        self.assertEqual(propose("Control estable. Sin dolor de pecho ni palpitaciones.").urgencia,"Regular")
        self.assertEqual(propose("").urgencia,"Revisión humana")
        self.assertEqual(propose("Información ambigua.").urgencia,"Revisión humana")
    def test_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            original=main.DB; main.DB=Path(tmp)/"test.db"
            try:
                c=TestClient(main.app)
                self.assertEqual(c.get("/api/health").status_code,200)
                rr=c.get("/api/referrals").json()
                self.assertEqual(len(rr),120)
                self.assertTrue(all(x["decision"] is None for x in rr))
                self.assertEqual(len(list(csv.DictReader(io.StringIO(c.get("/api/export").text)))),120)
                d={"especialidad":"Otra","urgencia":"Preferente","motivo":"Revisión manual"}
                self.assertEqual(c.post("/api/referrals/DER-001/decision",json=d).status_code,200)
                self.assertEqual(c.get("/api/referrals").json()[0]["decision"],d)
                p=c.post("/api/propose",json={"texto":"Control estable. RUT 11.111.111-1."}).json()
                self.assertNotIn("11.111.111-1",p["explicacion"])
                self.assertEqual(c.get("/api/metrics").json()["total"],120)
            finally: main.DB=original
if __name__=="__main__": unittest.main()
