# Reporte de Evals y Graders — AuditaIPS (`v1.0.0`)

- **Fecha de ejecución:** `2026-12-13T16:42:00.327085+00:00`
- **Golden Dataset:** `20` tareas de ingeniería
- **Grader Determinista:** `PASSED`
- **Cobertura lógica de negocio (`domain/` + `application/`):** `94.88%` (meta ≥ 80%)
- **Grader LLM-as-a-Judge (calibrated_rubric_judge_offline):** generador `gemini-3.8-flash` vs. juez `gemini-4-hydrogen` · aprobación `100.0%`, acuerdo humano vs. juez `100.0%` (MAE `0.12`)

## Métricas de Latencia (NFR-01..NFR-03)

| NFR | P95 Medido (ms) | Meta P95 (ms) | P99 Medido (ms) | Meta P99 (ms) | Cumple |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **NFR-01** | 0.318 | ≤ 850 | 0.692 | ≤ 1500 | OK |
| **NFR-02** | 0.146 | ≤ 120 | 0.174 | ≤ 250 | OK |
| **NFR-03** | 0.633 | ≤ 8000 | 1.902 | ≤ 12000 | OK |

## Cobertura por Módulo de Negocio (`domain/` y `application/`)

| Módulo | Sentencias | Cubiertas | Cobertura |
| :--- | :---: | :---: | :---: |
| `src/audita_ips/bc1_ingesta/application/service.py` | 35 | 34 | 97.14% |
| `src/audita_ips/bc1_ingesta/domain/models.py` | 27 | 27 | 100.0% |
| `src/audita_ips/bc1_ingesta/domain/pii_anonymizer.py` | 65 | 62 | 95.38% |
| `src/audita_ips/bc1_ingesta/domain/rips_validator.py` | 58 | 48 | 82.76% |
| `src/audita_ips/bc2_conocimiento/application/service.py` | 36 | 33 | 91.67% |
| `src/audita_ips/bc2_conocimiento/domain/models.py` | 37 | 36 | 97.3% |
| `src/audita_ips/bc2_conocimiento/domain/normative_seed.py` | 1 | 1 | 100.0% |
| `src/audita_ips/bc3_preauditoria/application/service.py` | 24 | 23 | 95.83% |
| `src/audita_ips/bc3_preauditoria/domain/models.py` | 35 | 35 | 100.0% |
| `src/audita_ips/bc3_preauditoria/domain/tariff_catalog.py` | 37 | 37 | 100.0% |
| `src/audita_ips/bc4_glosas/application/service.py` | 61 | 54 | 88.52% |
| `src/audita_ips/bc4_glosas/domain/colombian_calendar.py` | 61 | 60 | 98.36% |
| `src/audita_ips/bc4_glosas/domain/models.py` | 50 | 50 | 100.0% |
