#!/usr/bin/env python3
"""
Auditor determinístico de consistencia SDD <-> BDD <-> RTM para AuditaIPS.
Parte de la Skill `rtm-consistency-auditor`.
Usa exclusivamente la biblioteca estándar de Python 3.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple


def parse_yaml_requirements(path: Path, is_nfr: bool = False) -> List[Dict[str, object]]:
    """Parser ligero y determinístico para los archivos YAML de requisitos SDD."""
    content = path.read_text(encoding="utf-8")
    blocks = re.split(r"\n\s*-\s+id:\s*", content)[1:]
    items: List[Dict[str, object]] = []

    for block in blocks:
        lines = block.splitlines()
        req_id = lines[0].strip().strip('"').strip("'")
        full_block = "id: " + block

        def extract_scalar(key: str, default: str = "") -> str:
            m = re.search(rf'^\s*{key}:\s*"?([^"\n]+)"?', full_block, re.MULTILINE)
            return m.group(1).strip() if m else default

        def extract_list(key: str) -> List[str]:
            m = re.search(rf"^\s*{key}:\s*\[([^\]]*)\]", full_block, re.MULTILINE)
            if not m:
                return []
            raw = m.group(1).strip()
            if not raw:
                return []
            return [x.strip().strip('"').strip("'") for x in raw.split(",") if x.strip()]

        has_numeric_target = False
        if is_nfr:
            target_match = re.search(r"target:\s*\n((?:\s{6,}[^\n]+\n?)+)", full_block)
            if target_match and re.search(r"\d+(?:\.\d+)?", target_match.group(1)):
                has_numeric_target = True

        items.append(
            {
                "id": req_id,
                "type": "No Funcional" if is_nfr else "Funcional",
                "title": extract_scalar("category" if is_nfr else "title"),
                "bounded_context": extract_scalar("bounded_context", "Todos"),
                "aggregate": extract_scalar("aggregate", "Sistema Completo"),
                "priority": extract_scalar("priority", "ALTA"),
                "bdd_scenarios": extract_list("bdd_scenarios"),
                "mcp_tools": extract_list("mcp_tools"),
                "has_numeric_target": has_numeric_target,
            }
        )
    return items


def parse_feature_files(features_dir: Path) -> Tuple[Dict[str, Dict[str, object]], List[str]]:
    """Extrae todos los escenarios Gherkin y sus etiquetas de trazabilidad."""
    scenarios: Dict[str, Dict[str, object]] = {}
    errors: List[str] = []

    for feature_path in sorted(features_dir.glob("*.feature")):
        lines = feature_path.read_text(encoding="utf-8").splitlines()
        pending_tags: List[str] = []

        for idx, raw_line in enumerate(lines):
            line = raw_line.strip()
            if line.startswith("@"):
                pending_tags.extend(re.findall(r"@([A-Za-z0-9_-]+)", line))
            elif line.startswith("Escenario:") or line.startswith("Scenario:"):
                sc_tags = [t for t in pending_tags if re.match(r"^(BC\d+|NFR)-SC\d+$", t)]
                req_tags = [t for t in pending_tags if re.match(r"^(RF|NFR)-\d+$", t)]

                # Recopilar cuerpo del escenario hasta el próximo tag/escenario
                body_lines: List[str] = []
                for next_line in lines[idx + 1 :]:
                    stripped = next_line.strip()
                    if stripped.startswith("@") or stripped.startswith("Escenario:") or stripped.startswith("Scenario:"):
                        break
                    body_lines.append(stripped)
                body_text = "\n".join(body_lines)

                if not sc_tags:
                    errors.append(f"[ERROR] Escenario sin etiqueta @BCx-SCxx/@NFR-SCxx en {feature_path.name}:{idx + 1}")
                else:
                    for sc_id in sc_tags:
                        if sc_id in scenarios:
                            errors.append(
                                f"[ERROR] Etiqueta de escenario duplicada @{sc_id} en {feature_path.name}:{idx + 1}"
                            )
                        scenarios[sc_id] = {
                            "file": f"features/{feature_path.name}",
                            "req_tags": req_tags,
                            "title": line.split(":", 1)[1].strip(),
                            "has_numeric_assertion": bool(re.search(r"\d+(?:\.\d+)?", body_text)),
                        }
                pending_tags = []

    return scenarios, errors


def run_audit(specs_dir: Path, update_rtm: bool = False) -> int:
    rf_path = specs_dir / "sdd-functional-requirements.yaml"
    nfr_path = specs_dir / "sdd-nfr-requirements.yaml"
    features_dir = specs_dir / "features"

    rfs = parse_yaml_requirements(rf_path, is_nfr=False)
    nfrs = parse_yaml_requirements(nfr_path, is_nfr=True)
    all_reqs = rfs + nfrs

    scenarios, errors = parse_feature_files(features_dir)

    seen_req_ids: Set[str] = set()
    referenced_scenarios: Set[str] = set()

    for req in all_reqs:
        req_id = str(req["id"])
        if req_id in seen_req_ids:
            errors.append(f"[ERROR] ID de requisito duplicado: {req_id}")
        seen_req_ids.add(req_id)

        sc_list = list(req["bdd_scenarios"])  # type: ignore[arg-type]
        if not sc_list:
            errors.append(f"[ERROR] Requisito {req_id} no tiene escenarios BDD asociados.")

        if req["type"] == "No Funcional" and not req["has_numeric_target"]:
            errors.append(f"[ERROR] {req_id} carece de métricas cuantitativas numéricas en su bloque target.")

        for sc_id in sc_list:
            referenced_scenarios.add(sc_id)
            if sc_id not in scenarios:
                errors.append(f"[ERROR] {req_id} referencia el escenario inexistente '{sc_id}'.")
            else:
                sc_info = scenarios[sc_id]
                if req_id not in sc_info["req_tags"]:  # type: ignore[operator]
                    errors.append(
                        f"[ERROR] El escenario {sc_id} ({sc_info['file']}) no incluye la etiqueta @{req_id}."
                    )
                if req["type"] == "No Funcional" and not sc_info["has_numeric_assertion"]:
                    errors.append(
                        f"[ERROR] El escenario NFR {sc_id} no contiene umbrales numéricos verificables."
                    )

    for sc_id, sc_info in scenarios.items():
        if sc_id not in referenced_scenarios:
            errors.append(f"[ERROR] Escenario huérfano @{sc_id} en {sc_info['file']} no trazado en YAML.")

    print("=" * 72)
    print("AUDITORÍA DETERMINÍSTICA DE CONSISTENCIA SDD <-> BDD <-> RTM (AuditaIPS)")
    print("=" * 72)
    print(f"Requisitos Funcionales (RF)  : {len(rfs)}")
    print(f"Requisitos No Funcionales    : {len(nfrs)}")
    print(f"Escenarios Gherkin (.feature): {len(scenarios)}")
    print(f"Errores encontrados          : {len(errors)}")

    if errors:
        print("\nDetalle de hallazgos:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("\n[OK] 100% de trazabilidad bidireccional verificada sin huérfanos ni inconsistencias.")

    if update_rtm:
        csv_path = specs_dir / "rtm.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "ID_Req",
                    "Tipo",
                    "Bounded_Context",
                    "Agregado_DDD",
                    "Prioridad",
                    "Escenarios_BDD",
                    "Archivo_Feature",
                    "Estado_Verificacion",
                ]
            )
            for req in all_reqs:
                sc_list = list(req["bdd_scenarios"])  # type: ignore[arg-type]
                files = sorted({str(scenarios[s]["file"]) for s in sc_list if s in scenarios})
                writer.writerow(
                    [
                        req["id"],
                        req["type"],
                        req["bounded_context"],
                        req["aggregate"],
                        req["priority"],
                        "; ".join(sc_list),
                        "; ".join(files),
                        "VERIFICADO",
                    ]
                )
        print(f"[OK] RTM CSV sincronizada en: {csv_path}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditor de consistencia SDD/BDD/RTM para AuditaIPS")
    parser.add_argument("--specs-dir", type=Path, required=True, help="Ruta a la carpeta docs/specs")
    parser.add_argument("--update-rtm", action="store_true", help="Regenera rtm.csv si la auditoría pasa")
    args = parser.parse_args()
    return run_audit(args.specs_dir, update_rtm=args.update_rtm)


if __name__ == "__main__":
    sys.exit(main())
