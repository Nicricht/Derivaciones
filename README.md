# Deriva — Derivaciones: clasificar y priorizar con IA

Prototipo del problema 6 de UC CHRISTUS, con datos íntegramente ficticios. Apoyo a la decisión, nunca decisión clínica autónoma. No apto para uso asistencial real.

## Ejecutar

Desde la raíz, con Python 3.11+ y Node 20+:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m evaluation.evaluate
python -m unittest discover -s tests -v
cd frontend
npm ci
npm run build
cd ..
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Abrir http://localhost:8000 (o el puerto 8000 en Codespaces). FastAPI sirve la compilación de React y la API. Para desarrollo, usar `npm run dev` en frontend y uvicorn en otra terminal.

## Entregables

- Motor contextual local en `backend/engine.py`, baseline y respaldo explícito.
- Evaluación reproducible: `python -m evaluation.evaluate`; resultados en `results/metricas.json` y `results/salida.csv`.
- Dataset oficial ficticio en `data/`; los originales son exclusivamente fixtures de evaluación, no se sirven por API.
- React/TypeScript/Vite, API FastAPI, decisiones humanas persistidas en SQLite local.
- Especificación y trazabilidad: [requerimientos](docs/REQUERIMIENTOS.md), [arquitectura](docs/ARQUITECTURA.md), [aceptación](docs/CRITERIOS_ACEPTACION.md).

## Resultados reales sobre 40 etiquetas

| Métrica | NLP contextual | Regla simple |
|---|---:|---:|
| Exactitud especialidad | 80% (32/40) | 80% (32/40) |
| Exactitud urgencia (revisión equivale a no coincidencia) | 72,5% (29/40) | 57,5% (23/40) |
| Urgentes clasificadas Regular | **0/8** | 1/8 |
| Urgentes capturadas (Urgente o Revisión humana) | **100% (8/8)** | 87,5% (7/8) |
| Revisión humana | 12,5% (5/40) | 0% |

El indicador crítico es Urgente→Regular; la captura segura complementa la exactitud, y la tasa de revisión evita ocultar una estrategia de abstención masiva. Se obtienen 120 propuestas. No se entrenó con las etiquetas: la guía ficticia y un léxico general definen el motor, y el script predice antes de cargar las etiquetas. Tras evaluar se corrigió el ocultamiento de nombres y los límites de la cita, no las reglas clasificadoras. No hay conjunto de validación externo: resultados descriptivos sobre los 40 ejemplos, sin afirmar generalización clínica.

### Tres errores del motor contextual

| Caso | Esperado | Propuesto | Explicación y mejora futura |
|---|---|---|---|
| DER-014 | Dermatología / Regular | Otra / Regular | Verrugas no está en el léxico de especialidades. Incorporar vocabulario dermatológico independiente. |
| DER-024 | Traumatología / Preferente | Traumatología / Regular | El motor no reconoce suficientemente la limitación funcional y se apoya en el texto rutinario de controles. Extraer motivo principal y diferenciarlo del texto de plantilla. |
| DER-036 | Otra / Preferente | Gastroenterología / Preferente | Dificultad para tragar obtiene coincidencias gastroenterológicas aunque el destino explícito es endocrinología (fuera de lista). Priorizar destino solicitado cuando sea inequívoco. |

Se conservan estos errores, sin ajustar usando la evaluación etiquetada. `metricas.json` incluye todos los desaciertos y una matriz de confusión por urgencia.

## Decisiones y resguardos

- Modelo NLP local simbólico: expresiones regulares, normalización, alcance de negación y combinaciones de alarma; no LLM generativo ni entrenamiento. La confianza alta/media/baja es heurística, no probabilidad calibrada.
- La regla simple no interpreta negaciones y evalúa independientemente; si falla el motor contextual, se indica respaldo. Una clasificación Regular del respaldo se eleva a revisión humana por seguridad.
- Anonimización previa a cualquier motor: teléfono, correo, RUT y nombres con patrones reconocidos. Prueba de los 10 casos ficticios y los dos nombres; no se usa servicio externo ni se persiste texto crudo en SQLite. El texto mostrado y las explicaciones pasan por ocultamiento. Los datos originales, ficticios y provistos por el desafío, quedan como fixtures para reproducir pruebas.
- La decisión humana (especialidad, urgencia, motivo) se registra separada de la propuesta. Las alertas requieren revisión. La exportación contiene propuestas, no sustituye la decisión.
- Costo de IA externa: $0 por derivación. El cómputo/hosting tiene un costo según infraestructura.
- Limitaciones: patrones y negaciones no cubren todas las formas lingüísticas ni identificadores arbitrarios; casos nuevos pueden quedar mal clasificados. Las 80 derivaciones sin etiquetas no tienen verdad de referencia. El texto vacío no puede aportar cita y se envía a revisión humana. No hay autenticación, gestión de roles ni auditoría inmutable: demo local con datos ficticios únicamente. La guía no es protocolo médico; para producción se requiere validación independiente, seguridad y supervisión clínica.

## API

- GET /api/referrals — propuestas y texto anonimizado
- POST /api/propose — propuesta a partir de texto ficticio
- POST /api/referrals/{id}/decision — decisión humana
- GET /api/metrics — comparación reproducible
- GET /api/export — CSV oficial
- GET /api/health — disponibilidad
