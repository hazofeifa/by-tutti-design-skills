"""Evidence-based manual design evaluation, regression and feedback validation."""
import argparse
import hashlib
import json
import re
from .common import emit, read_text_limited, parse_json

PROFILE_VERSION = "1.0"
CRITERIA = {
    "brief": "Cumple el producto, restricciones y alcance del brief.",
    "text": "Texto exacto, legible, con nombres y acentos correctos.",
    "composition": "Jerarquía, proporción, equilibrio, espacios y punto focal intencionales.",
    "style": "Coherencia visual, trazos y detalles acordes al brief; sin artefactos visibles.",
    "reference": "Fidelidad a rasgos, formas, proporciones y elementos de referencia autorizados.",
    "revision": "Solo se modifican las zonas y propiedades autorizadas.",
    "dimensions": "Área útil y escala confirmadas, incluido margen de seguridad.",
    "raster": "Píxeles nativos y PPP efectivo suficientes para el tamaño objetivo.",
    "alpha": "Alfa real y bordes limpios; blancos interiores conservados.",
    "color": "Flujo cromático y material revisados; no prometer coincidencia física sin prueba.",
    "vector": "Geometría, escala, operaciones y duplicados verificados.",
    "weed": "Trazos, piezas e islas viables para depilado; material y tolerancias revisados.",
    "laser": "Kerf, espesor, uniones o grabado revisados según equipo y material.",
    "pattern": "Continuidad o distribución delicada según el brief; evitar cortes accidentales.",
    "mockup": "Forma, tapa, color, proporciones y perspectiva fieles al producto.",
    "catalog": "Variantes y capacidades comprobadas, sin inventar ni omitir productos.",
    "packaging": "Dimensiones internas/externas, dobleces, cierre y tolerancias revisados.",
    "costs": "Materiales, consumibles, mano de obra, indirectos y recargo diferenciados.",
    "editable": "Capas, texto, fuentes y formato editables según lo acordado.",
}
PROFILES = {
    "concept": ("brief", "text", "composition", "style"),
    "dtf-textile": ("brief", "text", "composition", "style", "dimensions", "raster", "alpha", "color"),
    "dtf-uv": ("brief", "text", "composition", "style", "dimensions", "raster", "alpha", "color"),
    "sublimation": ("brief", "text", "composition", "style", "dimensions", "raster", "color"),
    "paper-print": ("brief", "text", "composition", "style", "dimensions", "raster", "color"),
    "printable-vinyl": ("brief", "text", "composition", "style", "dimensions", "raster", "color"),
    "vinyl-cut": ("brief", "text", "dimensions", "vector", "weed"),
    "laser-cut": ("brief", "dimensions", "vector", "laser"),
    "laser-engrave": ("brief", "dimensions", "laser"),
    "reference": ("reference",),
    "revision": ("revision", "reference"),
    "pattern": ("pattern",),
    "mockup": ("brief", "mockup", "reference"),
    "catalog": ("brief", "text", "composition", "catalog", "reference"),
    "packaging": ("brief", "dimensions", "packaging"),
    "quote": ("brief", "costs"),
    "editable": ("editable",),
}
STATUSES = ("PASS", "FAIL", "NOT_CHECKED")
EXIT = {"REVIEW_PASSED": 0, "BLOCKED": 1, "REVIEW_REQUIRED": 3}


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"Duplicate JSON key: {k}")
        result[k] = v
    return result


def load(path):
    return parse_json(read_text_limited(path, limit=300_000), object_pairs_hook=unique)


def obj(data, fields, label):
    if not isinstance(data, dict) or set(data) != set(fields):
        raise ValueError(f"{label} must contain exactly: {', '.join(sorted(fields))}")


def string(value, label, limit=3000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{label} must be nonempty text (max {limit})")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", value):
        raise ValueError("Invalid non-sensitive identifier")
    return value


def version(data):
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("schema_version must be integer 1")


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def plan(case):
    obj(case, ("schema_version", "case_id", "brief", "profiles", "requirements"), "case")
    version(case)
    identifier(case["case_id"])
    string(case["brief"], "brief")
    profiles = case["profiles"]
    if not isinstance(profiles, list) or not profiles or any(not isinstance(p, str) or p not in PROFILES for p in profiles) or len(set(profiles)) != len(profiles):
        raise ValueError("Use a nonempty list of distinct known profiles")
    ids = dict.fromkeys(c for p in profiles for c in PROFILES[p])
    requirements = case["requirements"]
    if not isinstance(requirements, dict) or set(requirements)-CRITERIA.keys():
        raise ValueError("requirements must map known criterion IDs to case-specific expectations")
    for k, v in requirements.items():
        string(v, k)
        ids[k] = None
    checks = [{"id": c, "criterion": CRITERIA[c], "expectation": requirements.get(c, CRITERIA[c])} for c in sorted(ids)]
    key = fingerprint({"case": case, "profile_version": PROFILE_VERSION, "checks": checks})
    return {"case_id": case["case_id"], "profile_version": PROFILE_VERSION, "case_fingerprint": key,
            "profiles": profiles, "brief": case["brief"], "checks": checks, "production_approved": False}


def observations(data, planned):
    obj(data, ("schema_version", "case_fingerprint", "artifact_id", "observations"), "assessment")
    version(data)
    if data["case_fingerprint"] != planned["case_fingerprint"]:
        raise ValueError("Assessment case/profile fingerprint differs; generate a fresh plan")
    identifier(data["artifact_id"])
    rows = data["observations"]
    if not isinstance(rows, dict) or set(rows)-{c["id"] for c in planned["checks"]}:
        raise ValueError("Unknown observation criterion")
    for key, row in rows.items():
        obj(row, ("status", "evidence"), key)
        if row["status"] not in STATUSES:
            raise ValueError(f"{key}: expected PASS, FAIL or NOT_CHECKED")
        string(row["evidence"], f"{key} evidence")
    return {c["id"]: rows.get(c["id"], {"status": "NOT_CHECKED", "evidence": "No observation supplied."}) for c in planned["checks"]}


def evaluate(case, assessment, baseline=None):
    p = plan(case)
    rows = observations(assessment, p)
    previous = observations(baseline, p) if baseline is not None else None
    checks = [{**c, **rows[c["id"]]} for c in p["checks"]]
    regressions = []
    improvements = []
    if previous is not None:
        for k, row in rows.items():
            old, new = previous[k]["status"], row["status"]
            if old == "PASS" and new != "PASS":
                regressions.append({"id": k, "before": old, "after": new, "type": "failure" if new == "FAIL" else "lost_evidence"})
            elif old == "FAIL" and new == "NOT_CHECKED":
                regressions.append({"id": k, "before": old, "after": new, "type": "unresolved_failure"})
            elif old != "PASS" and new == "PASS":
                improvements.append(k)
    counts = {s: sum(r["status"] == s for r in rows.values()) for s in STATUSES}
    status = "BLOCKED" if counts["FAIL"] else "REVIEW_REQUIRED" if counts["NOT_CHECKED"] else "REVIEW_PASSED"
    return {**p, "artifact_id": assessment["artifact_id"], "baseline_artifact_id": baseline["artifact_id"] if baseline is not None else None,
            "checks": checks, "counts": counts, "status": status, "regressions": regressions, "improvements": improvements,
            "limitations": "Statuses reflect supplied observations only. This tool does not inspect images, authenticate observations or approve physical production."}


def feedback(data):
    obj(data, ("schema_version", "decisions"), "feedback")
    version(data)
    if not isinstance(data["decisions"], list):
        raise ValueError("decisions must be an array")
    seen = {}
    for row in data["decisions"]:
        obj(row, ("id", "scope", "scope_id", "status", "rule", "evidence", "supersedes"), "decision")
        i = identifier(row["id"])
        if i in seen:
            raise ValueError("Duplicate decision ID")
        if row["scope"] not in ("order", "brand", "global") or row["status"] not in ("proposed", "confirmed", "retired"):
            raise ValueError("Invalid scope/status")
        identifier(row["scope_id"])
        if row["scope"] == "global" and row["scope_id"] != "global":
            raise ValueError("Global scope_id must be global")
        string(row["rule"], "rule")
        string(row["evidence"], "evidence")
        if row["supersedes"] is not None:
            prior = seen.get(identifier(row["supersedes"]))
            if prior is None or (prior["scope"], prior["scope_id"]) != (row["scope"], row["scope_id"]):
                raise ValueError("Supersedes must reference earlier decision in same scope")
        seen[i] = row
    superseded = {r["supersedes"] for r in seen.values() if r["status"] in ("confirmed", "retired")}
    active = [r for k, r in seen.items() if r["status"] == "confirmed" and k not in superseded]
    return {"status": "VALIDATED_STRUCTURE", "decisions": len(seen), "active_confirmed": active,
            "limitations": "Validation of user-supplied records, not authentication or persistent memory. Never applies rules automatically."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("profiles")
    p = sub.add_parser("plan")
    p.add_argument("case")
    p = sub.add_parser("evaluate")
    p.add_argument("case")
    p.add_argument("assessment")
    p.add_argument("--baseline")
    p = sub.add_parser("feedback")
    p.add_argument("file")
    a = parser.parse_args()
    try:
        if a.command == "profiles":
            result = {"profile_version": PROFILE_VERSION, "profiles": PROFILES, "criteria": CRITERIA}
        elif a.command == "plan":
            result = plan(load(a.case))
        elif a.command == "feedback":
            result = feedback(load(a.file))
        else:
            result = evaluate(load(a.case), load(a.assessment), load(a.baseline) if a.baseline else None)
        emit(result)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    if a.command == "evaluate":
        parser.exit(EXIT[result["status"]])


if __name__ == "__main__":
    main()
