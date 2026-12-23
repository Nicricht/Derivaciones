# Requerimientos y reglas oficiales
| RF | Comportamiento | Regla |
|---|---|---|
| RF01 | Importar CSV oficial | R1 |
| RF02 | Anonimizar antes de motor y salida | R4 |
| RF03 | Especialidad de lista cerrada | R2 |
| RF04 | Urgente, Preferente, Regular o Revisión humana | R1, R3 |
| RF05 | Detectar alarma, negaciones e incertidumbre; revisión requerida | R3 |
| RF06 | Explicación con cita y máximo 30 palabras; confianza | R1 |
| RF07 | Baseline simple, simular fallo y marcar respaldo | R5, R6 |
| RF08 | Evaluación reproducible sobre 40 y comparación | R5 |
| RF09 | Decisión humana separada de propuesta | R7 |
| RF10 | CSV exacto de evaluación (120 registros) | formato oficial |
| RF11 | Bandeja, filtros, indicadores y revisión | complemento |
| RF12 | Persistir decisiones en SQLite | complemento |

## No funcionales propuestos
- Seguridad: cero Urgente→Regular en evaluación oficial; abstenerse ante duda.
- Privacidad: cero filtraciones de identificadores sintéticos en las propuestas y las entradas de motor; ningún servicio externo.
- Reproducibilidad: script con datos, sin semilla aleatoria ni entrenamiento.
- Resiliencia: respaldo ante excepción y protección de clasificación Regular.
- Explicabilidad: evidencia del texto anonimizado, confianza cualitativa.
- Usabilidad: interfaz sencilla, sin diagnóstico automático.
- Mantenibilidad: módulo de motor independiente de API, UI y evaluación.
- Economía: sin API pagada, coste de ejecución local no incluido.
- Interoperabilidad: CSV UTF-8 con columnas exactas.
