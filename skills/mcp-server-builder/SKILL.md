---
name: mcp-server-builder
description: >
  Guía contractual para implementar adaptadores primarios MCP (MCPServer v2 sobre stdio)
  y herramientas determinísticas en AuditaIPS garantizando transporte stdio limpio,
  logs exclusivos en sys.stderr, docstrings verbosos y cero secretos en opencode.json.
---

# Skill: MCP Server Builder (AuditaIPS)

## Cuándo activar esta Skill

Actívala al crear, extender o auditar `src/audita_ips/adapters/inbound/mcp_server.py`, herramientas determinísticas (`mcp-rips-validator`, `mcp-tariff-catalog`, `mcp-co-calendar`) o la configuración de clientes MCP (`opencode.json`).

## Contrato Obligatorio de Implementación MCP v2

1. **SDK oficial y transporte `stdio`:**
   - Usar `from mcp.server.fastmcp import FastMCP` o `from mcp.server import MCPServer` (según versión instalada de `mcp[cli]`, verificando el símbolo exacto antes de importar).
   - Ejecutar el servidor en `if __name__ == "__main__": mcp.run()` (transporte `stdio` por defecto).
2. **Regla crítica de `stdout` limpio:**
   - En transporte `stdio`, `stdout` está reservado exclusivamente para tramas JSON-RPC.
   - **Prohibido** usar `print(...)` hacia `stdout` o configurar `logging.StreamHandler(sys.stdout)`.
   - Toda traza diagnóstica JSON estructurada debe emitirse únicamente a `sys.stderr`.
3. **Delegación Hexagonal (sin lógica de negocio en MCP):**
   - Cada función `@mcp.tool()` delega exclusivamente en los servicios de aplicación obtenidos mediante `factory.py` o en funciones puras de dominio para herramientas determinísticas.
   - Nunca importar `psycopg`, `sqlite3`, `pgvector`, `langgraph` ni `langchain_google_genai` dentro de `mcp_server.py`.
4. **Docstrings Contractuales Verbosos (nunca de una sola línea):**
   - El Host LLM descubre y decide cómo invocar cada herramienta a partir de su firma tipada y su docstring (`description` en `tools/list`).
   - Todo `@mcp.tool()` debe incluir exactamente estas 4 secciones en su docstring:
     - **Funcionamiento y efectos:** qué hace, cuándo usarla y si solo consulta o persiste/modifica estado.
     - **`Args`:** descripción de cada parámetro, tipos, formatos esperados (p. ej. fechas `YYYY-MM-DD`, NIT, código CUPS) y valor por defecto cuando es `None`.
     - **`Returns`:** estructura exacta del diccionario JSON retornado y significado de los campos clave.
     - **`Errors`:** errores de validación (entradas vacías, fechas inválidas, rol no autorizado, cita faltante o entidad inexistente).
5. **Seguridad en `opencode.json`:**
   - Registrar el servidor con `"type": "local"` y arreglo `"command": ["uv", "run", "--no-sync", "python", "-m", "audita_ips.adapters.inbound.mcp_server"]`.
   - Propagar credenciales únicamente con interpolación `"{env:DATABASE_URL}"`, `"{env:GEMINI_API_KEY}"`, `"{env:GEMINI_MODEL}"`, `"{env:GEMINI_EMBEDDING_MODEL}"`, `"{env:PII_VAULT_KEY_B64}"`. Nunca escribir secretos literales.

## Checklist de Revisión Humana

- [ ] ¿Cero llamadas `print(...)` sin `file=sys.stderr` en todo el árbol ejecutado por MCP?
- [ ] ¿Todas las herramientas tienen docstrings con Funcionamiento, `Args`, `Returns` y `Errors`?
- [ ] ¿Las pruebas en `tests/` invocan directamente las funciones de `mcp_server.py` 100% offline?
- [ ] ¿`uv run ruff check src/audita_ips/adapters/inbound/` reporta 0 errores?
