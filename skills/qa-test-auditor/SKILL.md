---
name: qa-test-auditor
description: >
  Gobierna la generación y auditoría de pruebas automatizadas con TDD por contratos,
  exigiendo cobertura real >= 80% sobre la lógica de negocio (domain/ y application/) y
  detectando explícitamente las 4 señales de "prueba engañosa" (Reward Hacking).
---

# Skill: QA Test Auditor (AuditaIPS — Anti-Reward-Hacking & Cobertura Real)

## Cuándo activar esta Skill

Actívala al crear o revisar suites de pruebas en `tests/` o rúbricas de evaluación en `evals/` para garantizar que las pruebas generadas por IA validen invariantes reales de negocio y no inflen métricas artificialmente.

## Reglas de Auditoría de Calidad de Pruebas

1. **TDD Guiado por Contratos:**
   - Derivar cada prueba directamente de los contratos SDD/BDD (`RF-01`..`RF-10`, `NFR-01`..`NFR-08`) y casos borde críticos (entradas vacías, montos cero/negativos, vigencias límite, fechas festivas Ley Emiliani, errores de red/LLM y roles no autorizados).
2. **Detección Obligatoria de las 4 Señales de "Prueba Engañosa" (*Reward Hacking*):**
   - **Señal A (Aserciones vacías o triviales):** rechazar pruebas cuya única verificación sea `assert res is not None`, `assert isinstance(res, dict)` o `assert status_code < 500`. Toda prueba debe verificar valores exactos de negocio (estado, montos `Decimal`, códigos causales, `firma_hash`, `blocked_ungrounded_count`).
   - **Señal B (Mocks que reemplazan la lógica bajo prueba):** nunca mockear el propio servicio o regla de dominio que se pretende probar; los dobles solo sustituyen puertos secundarios externos (LLM, BD remota).
   - **Señal C (Sesgo *happy-path*):** exigir al menos un caso negativo o de frontera por cada invariante crítica (PII residual, RIPS inválido, solapamiento `409`, HITL `403`, payload > límite `422`, API key inválida `401`).
   - **Señal D (Insensibilidad a mutaciones):** verificar mental o empíricamente que si se invierte una condición crítica de negocio (ej. cambiar `<= 3` por `> 3` en SLA o quitar el Guardrail de citas), la prueba **debe fallar**.
3. **Compuerta de Cobertura Real (≥ 80%):**
   - Ejecutar `uv run pytest -v --cov=src/audita_ips --cov-report=term-missing --cov-fail-under=80` enfocando los casos borde faltantes en `domain/` y `application/` sin añadir código muerto ni pruebas artificiales.
