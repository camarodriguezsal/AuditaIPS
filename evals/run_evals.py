"""Ejecutor maestro del pipeline de Evals de AuditaIPS (Determinista + LLM-as-a-Judge)."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from evals.graders.deterministic_grader import run_deterministic_grader
from evals.graders.llm_judge_grader import run_llm_judge_grader


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline de Evals y Graders de AuditaIPS")
    parser.add_argument(
        "--live-judge",
        action="store_true",
        help="Usa Gemini como juez en vivo si GEMINI_API_KEY está configurada.",
    )
    args = parser.parse_args()
    load_dotenv(override=False)

    repo_root = Path(__file__).resolve().parents[1]
    dataset_path = repo_root / "evals" / "datasets" / "golden_engineering_tasks.json"
    reports_dir = repo_root / "evals" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    tasks = json.loads(dataset_path.read_text(encoding="utf-8"))
    det_report = run_deterministic_grader(repo_root)
    judge_report = run_llm_judge_grader(tasks, repo_root, use_live_llm=args.live_judge)

    full_report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "system": "AuditaIPS",
        "release": "v1.0.0",
        "golden_dataset_size": len(tasks),
        "deterministic_grader": det_report,
        "llm_judge_grader": judge_report,
    }

    json_out = reports_dir / "latest_eval_report.json"
    json_out.write_text(json.dumps(full_report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Generar resumen Markdown legible
    cov = det_report["coverage"]
    lat = det_report["latencies"]
    md_lines = [
        "# Reporte de Evals y Graders — AuditaIPS (`v1.0.0`)",
        "",
        f"- **Fecha de ejecución:** `{full_report['generated_at']}`",
        f"- **Golden Dataset:** `{len(tasks)}` tareas de ingeniería",
        f"- **Grader Determinista:** `{'PASSED' if det_report['all_passed'] else 'FAILED'}`",
        f"- **Cobertura lógica de negocio (`domain/` + `application/`):** "
        f"`{cov['overall_coverage_percent']}%` (meta ≥ 80%)",
        f"- **Grader LLM-as-a-Judge ({judge_report['mode']}):** "
        f"generador `{judge_report['generator_model']}` vs. juez `{judge_report['judge_model']}` · "
        f"aprobación `{judge_report['approval_rate_percent']}%`, "
        f"acuerdo humano vs. juez `{judge_report['human_judge_agreement_percent']}%` "
        f"(MAE `{judge_report['human_judge_mae']}`)",
        "",
        "## Métricas de Latencia (NFR-01..NFR-03)",
        "",
        "| NFR | P95 Medido (ms) | Meta P95 (ms) | P99 Medido (ms) | Meta P99 (ms) | Cumple |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for nfr_id, stats in lat.items():
        md_lines.append(
            f"| **{nfr_id}** | {stats['p95_ms']} | ≤ {stats['target_p95_ms']} | "
            f"{stats['p99_ms']} | ≤ {stats['target_p99_ms']} | {'OK' if stats['passed'] else 'FAIL'} |"
        )
    md_lines.extend(
        [
            "",
            "## Cobertura por Módulo de Negocio (`domain/` y `application/`)",
            "",
            "| Módulo | Sentencias | Cubiertas | Cobertura |",
            "| :--- | :---: | :---: | :---: |",
        ]
    )
    for f in cov["files"]:
        md_lines.append(
            f"| `{f['file']}` | {f['statements']} | {f['covered']} | {f['coverage_percent']}% |"
        )

    md_out = reports_dir / "latest_eval_report.md"
    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"[OK] Reporte JSON: {json_out}")
    print(f"[OK] Reporte MD  : {md_out}")
    print(
        f"[RESUMEN] Cobertura={cov['overall_coverage_percent']}% | "
        f"Aprobación Judge={judge_report['approval_rate_percent']}% | "
        f"Acuerdo Humano-Juez={judge_report['human_judge_agreement_percent']}%"
    )
    return 0 if det_report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
