# Arquitectura
```mermaid
flowchart TD
 A[CSV o texto ficticio] --> B[Anonimizador]
 B --> C[NLP local: léxico y negación]
 C --> D[Reglas de alarma y abstención]
 C -->|Fallo| E[Regla simple + protección]
 D --> F[Propuesta]
 E --> F
 F --> G[FastAPI / SQLite: solo texto saneado]
 G <--> H[React Vite]
 H --> I[Decisión humana]
 I --> G
 F --> J[CSV y evaluación]
 K[40 etiquetas] --> J
 B --> L[Baseline independiente]
 L --> J
```
Python 3.11+, FastAPI y sqlite3 estándar; React 19, TypeScript y Vite. No descarga ni inferencia remota. El motor recibe texto previamente ocultado y devuelve una estructura cerrada. SQLite contiene id, edad, texto saneado, propuesta JSON y decisión JSON. La revisión humana es una cola de propuestas urgentes o inciertas pendientes. El CSV exporta las propuestas originales, conservando las métricas de evaluación. No se usa ninguna etiqueta como entrada del clasificador.
