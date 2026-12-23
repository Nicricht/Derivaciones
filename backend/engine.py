"""NLP contextual determinista, local y diseñado a partir de la guía ficticia.
No entrena ni consulta las etiquetas; no es un dispositivo clínico.
"""
import re
import unicodedata
from dataclasses import dataclass, asdict

SPECIALTIES = ("Cardiología", "Traumatología", "Dermatología", "Gastroenterología", "Salud mental", "Otra")
URGENCIES = ("Urgente", "Preferente", "Regular", "Revisión humana")
PII = {
    "nombre": re.compile(r"\b(?i:paciente|nombre(?: del paciente)?)[ :]+(?:[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+\s+){1,3}[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+(?=\s*[,;.]|\s+teléfono)"),
    "correo": re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}"),
    "rut": re.compile(r"(?<!\d)(?:\d{1,2}\.\d{3}\.\d{3}|\d{7,8})\s*-\s*[\dkK](?!\w)"),
    "telefono": re.compile(r"(?<!\w)(?:\+?56[ .-]?)?(?:9[ .-]?)?\d{4}[ .-]?\d{4}(?!\w)"),
}

def anonymize(text):
    counts = {}
    for key, pattern in PII.items():
        text, counts[key] = pattern.subn("[OCULTO]", text)
    return text, counts

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFD",text.lower()) if unicodedata.category(c)!="Mn")

# Lexicon based on the fictional specification and general specialty terminology.
LEX = {
    "Cardiología": r"cardio|corazon|cardiac|palpitacion|pecho|hipertension|presion arterial|arritmia|sincope|angina|opresion|electrocardio",
    "Traumatología": r"traumat|fractura|rodilla|hombro|tobillo|cadera|lumbar|columna|espalda|articul|esguince|ligamento|hueso|esfinter|pierna|muneca|muscular",
    "Dermatología": r"dermat|piel|lunar|lesion cutanea|erupcion|ampolla|prurito|eczema|acne|psoriasis|mancha|cutane",
    "Gastroenterología": r"gastro|digestiv|abdom|heces|deposicion|tragar|disfagia|vomit|reflujo|diarrea|colon|estomag|epigastr|rectal|melena|hematemesis|intestinal",
    "Salud mental": r"salud mental|psicol|psiquiat|ansiedad|depres|suicid|hacerse dano|estres|panico|animo|insomnio|autolesion",
}
ALARM = r"dolor (?:de |en el )?pecho|dolor toracico|opres(?:ion|ivo)|desmay|sincope|palpitacion|sangrado|sangre|melena|hematemesis|heces negras|deposiciones negras|perdida de fuerza|debilidad|esfinter|retencion urinaria|incontinencia|fractura expuesta|hueso expuesto|suicid|hacerse dano|autolesion|ampolla|mucosa|fiebre"
PREFERRED = r"persistente|no mejora|sin mejoria|progresiv|empeora|cambia|crece|baja de peso|perdida de peso|sin control|no controlad|limita|dificultad|refractari|intensifica|recurrente"
REGULAR = r"control|rutina|estable|tamizaje|certificado|leve|preventiv|seguimiento|asintomatic|sin sintomas"
NEG = r"\b(?:sin|niega|no presenta|no refiere|no tiene|ausencia de|descarta|negativo para|ni)\b"
# Negation is bounded by punctuation, contrast, or a new positive predicate.
def mentions(pattern,text):
    out=[]
    for m in re.finditer(pattern,text):
        prefix=text[max(0,m.start()-100):m.start()]
        scope=re.split(r"[.;:!?]|\b(?:pero|aunque|sin embargo|presenta|refiere|reporta|ahora|actualmente)\b",prefix)[-1]
        if not re.search(NEG,scope):
            out.append(m.group())
    return out

def excerpt(original, pattern):
    # normalisation preserves indices for the Spanish dataset; use safe original tokens.
    match=re.search(pattern,normalize(original))
    if not match:
        return " ".join(original.split()[:10])
    start=match.start(); end=match.end()
    while start>0 and not original[start-1].isspace(): start-=1
    while end<len(original) and not original[end].isspace(): end+=1
    left=original[:start].split()[-4:]
    right=original[end:].split()[:8]
    return " ".join(left+[original[start:end]]+right).strip(" ,.;")

def specialty(t):
    scores={s:len(re.findall(p,t)) for s,p in LEX.items()}
    best=max(scores,key=scores.get)
    return best if scores[best] else "Otra"

@dataclass
class Proposal:
    especialidad: str
    urgencia: str
    explicacion: str
    confianza: str
    origen: str
    revision_requerida: bool
    def dict(self): return asdict(self)

def explain(reason, original, pattern):
    evidence=excerpt(original,pattern)
    text=f'{reason}. Texto: «{evidence}».' if evidence else f'{reason}. Texto vacío.'
    return " ".join(text.split()[:30])

def baseline(text):
    safe,_=anonymize(text)
    t=normalize(safe)
    sp=specialty(t)
    if re.search(ALARM,t): u,p="Urgente",ALARM
    elif re.search(PREFERRED,t): u,p="Preferente",PREFERRED
    else: u,p="Regular",REGULAR
    return Proposal(sp,u,explain("Coincidencia léxica",safe,p),"baja","regla simple",u=="Urgente")

def contextual(text):
    t=normalize(text)
    sp=specialty(t)
    alarms=mentions(ALARM,t)
    # Only explicit combinations from the guide count as clear urgency.
    def has(p): return bool(mentions(p,t))
    urgent_patterns=[
        (r"dolor (?:de |en el )?pecho|dolor toracico|opresion",r"opres|sudor|falta de aire|disnea|irradi|nausea"),
        (r"desmay|sincope",r"palpitacion"),
        (r"sangrado digestiv|sangre en (?:heces|deposiciones)|heces negras|deposiciones negras|melena|hematemesis|vomit\w* (?:con |de )?sangre",),
        (r"perdida de fuerza|debilidad",r"esfinter|retencion urinaria|incontinencia"),
        (r"fractura expuesta|hueso expuesto",),
        (r"suicid|hacerse dano|autolesion",r"plan|intencion"),
        (r"erupcion|piel",r"fiebre",r"ampolla|mucosa"),
    ]
    for pats in urgent_patterns:
        if all(has(p) for p in pats):
            return Proposal(sp,"Urgente",explain("Combinación de alarma de la guía",text,pats[0]),"alta","NLP local",True)
    if alarms:
        return Proposal(sp,"Revisión humana",explain("Posible alarma: requiere revisión",text,re.escape(alarms[0])),"baja","NLP local",True)
    if re.search(PREFERRED,t):
        return Proposal(sp,"Preferente",explain("Síntomas persistentes o progresivos",text,PREFERRED),"media","NLP local",False)
    if re.search(REGULAR,t):
        return Proposal(sp,"Regular",explain("Contexto de control sin alarma afirmada",text,REGULAR),"media","NLP local",False)
    return Proposal(sp,"Revisión humana",explain("Información insuficiente o ambigua",text,r".+"),"baja","NLP local",True)

def propose(raw, engine=contextual):
    safe, counts=anonymize(raw)
    if not safe.strip():
        return Proposal("Otra","Revisión humana","Texto vacío; no existe evidencia que citar.","baja","validación",True)
    try:
        result=engine(safe)
    except Exception:
        result=baseline(safe)
        result.origen="respaldo (regla simple)"
        # The raw baseline is never allowed to silently clear uncertainty.
        if result.urgencia=="Regular":
            result.urgencia="Revisión humana"
            result.revision_requerida=True
            result.explicacion=explain("Respaldo sin evidencia suficiente; revisar",safe,REGULAR)
    # Output boundary: never emit identifiable matches.
    result.explicacion=anonymize(result.explicacion)[0]
    return result
