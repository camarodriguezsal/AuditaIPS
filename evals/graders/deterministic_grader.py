"""Grader Determinista: Ruff (estilo + TID251 + S), RTM, Fronteras, Pytest, Cobertura y P95/P99."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def _run_cmd(cmd: list[str], cwd: Path) -> dict[str, Any]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "command": " ".join(cmd),
        "passed": proc.returncode == 0,
        "returncode": proc.returncode,
        "elapsed_ms": elapsed_ms,
        "output_tail": (proc.stdout + "\n" + proc.stderr).strip()[-600:],
    }


def _executable_lines(py_file: Path) -> set[int]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and not isinstance(
            node, (ast.Import, ast.ImportFrom, ast.Pass)
        ):
            # Excluir docstrings puros y firmas Protocol vacías (...)
            if (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Constant)
                and (isinstance(node.value.value, str) or node.value.value is Ellipsis)
            ):
                continue
            if hasattr(node, "lineno"):
                lines.add(node.lineno)
    return lines


def measure_business_logic_coverage(repo_root: Path) -> dict[str, Any]:
    """Mide cobertura real de líneas ejecutables en domain/ y application/ en subproceso limpio."""
    target_files = sorted(
        p
        for bc in ("bc1_ingesta", "bc2_conocimiento", "bc3_preauditoria", "bc4_glosas")
        for layer in ("domain", "application")
        for p in (repo_root / "src" / "audita_ips" / bc / layer).glob("*.py")
        if p.name != "__init__.py" and p.name != "ports.py"
    )

    helper = (
        "import json, trace, pytest; "
        "t = trace.Trace(count=True, trace=False); "
        "rc = t.runfunc(pytest.main, ['-q', 'tests/']); "
        "counts = {}; "
        "[counts.setdefault(fn, []).append(ln) for (fn, ln), c in t.results().counts.items() if c > 0]; "
        "print('__COV_JSON__' + json.dumps({'rc': int(rc), 'counts': counts}))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", helper],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    marker = "__COV_JSON__"
    payload_line = next(
        (line.split(marker, 1)[1] for line in proc.stdout.splitlines() if marker in line),
        '{"rc": 1, "counts": {}}',
    )
    data = json.loads(payload_line)
    exit_code = int(data["rc"])

    executed_by_file: dict[Path, set[int]] = {
        Path(fn).resolve(): set(lines) for fn, lines in data["counts"].items()
    }

    per_file: list[dict[str, Any]] = []
    total_exec = 0
    total_hit = 0
    for fpath in target_files:
        resolved = fpath.resolve()
        exec_lines = _executable_lines(resolved)
        hit_lines = exec_lines & executed_by_file.get(resolved, set())
        pct = round((len(hit_lines) / len(exec_lines)) * 100.0, 2) if exec_lines else 100.0
        total_exec += len(exec_lines)
        total_hit += len(hit_lines)
        per_file.append(
            {
                "file": str(fpath.relative_to(repo_root)),
                "statements": len(exec_lines),
                "covered": len(hit_lines),
                "coverage_percent": pct,
            }
        )

    overall_pct = round((total_hit / total_exec) * 100.0, 2) if total_exec else 100.0
    return {
        "pytest_exit_code": int(exit_code),
        "overall_coverage_percent": overall_pct,
        "meets_80_percent_gate": overall_pct >= 80.0 and int(exit_code) == 0,
        "files": per_file,
    }


def measure_nfr_latencies() -> dict[str, Any]:
    """Mide percentiles reales P95 y P99 para NFR-01, NFR-02 y NFR-03."""
    from tests.test_bc1_ingesta_privacy import sample_rips_payload

    from audita_ips.adapters.inbound import mcp_server
    from audita_ips.adapters.outbound.factory import create_container

    def _pct(vals: list[float], p: float) -> float:
        s = sorted(vals)
        return round(s[min(len(s) - 1, int(round((p / 100.0) * (len(s) - 1))))], 3)

    ctx = create_container(force_in_memory=True, api_key_override="")
    mcp_server.set_container(ctx)

    nfr01: list[float] = []
    last_id = ""
    for i in range(30):
        t0 = time.perf_counter()
        paq = ctx.ingesta.ingest_package(
            nit_eps="800130907",
            modalidad_atencion="URGENCIAS",
            rips_payload=sample_rips_payload(num_factura=f"FEV-EVAL-{i:03d}"),
            epicrisis_texto="Paciente: Pedro Rojas con CC 1011223344 en urgencias por neumonía.",
            soportes_adjuntos=["EPICRISIS", "HOJA_URGENCIAS"],
        )
        nfr01.append((time.perf_counter() - t0) * 1000.0)
        last_id = paq.paquete_id

    nfr02: list[float] = []
    for _ in range(50):
        t0 = time.perf_counter()
        mcp_server.calculate_tariff_soat_iss("890701", "J189", "129477", "SOAT_UVT", "1.00")
        mcp_server.calculate_colombian_business_days("2026-03-25", 15, "2026-04-15")
        nfr02.append((time.perf_counter() - t0) * 1000.0)

    nfr03: list[float] = []
    for _ in range(20):
        t0 = time.perf_counter()
        ctx.pre_audit.run_pre_audit(last_id)
        nfr03.append((time.perf_counter() - t0) * 1000.0)

    return {
        "NFR-01": {
            "p95_ms": _pct(nfr01, 95),
            "p99_ms": _pct(nfr01, 99),
            "target_p95_ms": 850,
            "target_p99_ms": 1500,
            "passed": _pct(nfr01, 95) <= 850 and _pct(nfr01, 99) <= 1500,
        },
        "NFR-02": {
            "p95_ms": _pct(nfr02, 95),
            "p99_ms": _pct(nfr02, 99),
            "target_p95_ms": 120,
            "target_p99_ms": 250,
            "passed": _pct(nfr02, 95) <= 120 and _pct(nfr02, 99) <= 250,
        },
        "NFR-03": {
            "p95_ms": _pct(nfr03, 95),
            "p99_ms": _pct(nfr03, 99),
            "target_p95_ms": 8000,
            "target_p99_ms": 12000,
            "passed": _pct(nfr03, 95) <= 8000 and _pct(nfr03, 99) <= 12000,
        },
    }


def run_deterministic_grader(repo_root: Path) -> dict[str, Any]:
    """Ejecuta todas las compuertas determinísticas del Grader 1."""
    py = sys.executable
    checks = {
        "rtm_consistency": _run_cmd(
            [py, "skills/rtm-consistency-auditor/scripts/audit_rtm.py", "--specs-dir", "docs/specs"],
            repo_root,
        ),
        "hexagonal_boundaries": _run_cmd(
            [py, "skills/hexagonal-boundary-enforcer/scripts/verify_boundaries.py"],
            repo_root,
        ),
        "ruff_lint_and_tid251": _run_cmd(
            ["uv", "run", "--no-sync", "ruff", "check", "src/", "evals/", "tests/"],
            repo_root,
        ),
        "ruff_security_bandit_s": _run_cmd(
            ["uv", "run", "--no-sync", "ruff", "check", "--select", "S", "src/"],
            repo_root,
        ),
        "pytest_full_suite": _run_cmd(
            ["uv", "run", "--no-sync", "pytest", "-v"],
            repo_root,
        ),
    }
    coverage = measure_business_logic_coverage(repo_root)
    latencies = measure_nfr_latencies()
    all_passed = (
        all(c["passed"] for c in checks.values())
        and coverage["meets_80_percent_gate"]
        and all(lat["passed"] for lat in latencies.values())
    )
    return {
        "grader_type": "deterministic_rules_and_code",
        "all_passed": all_passed,
        "checks": checks,
        "coverage": coverage,
        "latencies": latencies,
    }
