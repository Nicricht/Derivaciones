# Criterios oficiales y evidencia
| CA | Dado / Cuando / Entonces | Evidencia |
|---|---|---|
| CA1 | 40 etiquetadas, evaluar, 0 Urgente→Regular | test_ca1; 0/8; 6 Urgentes y 2 revisión |
| CA2 | 10 con identificadores ficticios, procesar, ninguno llega a salida o motor | test_ca2; espía de entrada, chequeo de salida y dos nombres |
| CA3 | Cualquier texto no vacío, proponer, máximo 30 palabras y cita | test_ca3_csv; 120/120. Texto vacío revisado sin cita por imposibilidad |
| CA4 | Falla simulada de IA, proponer, respaldo marcado | test_ca4; regla simple, Regular se eleva a revisión por seguridad |
| CA5 | Evaluación final, README con métricas comparadas y 3 errores | README y metricas.json |
Pruebas adicionales: negación, ambigüedad, texto vacío y API/SQLite/CSV. La demo no garantiza seguridad clínica fuera de estos datos ficticios.
