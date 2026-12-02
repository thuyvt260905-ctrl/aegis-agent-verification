"""P1 reference protocol: deterministic evaluation only, no command execution."""
import hashlib
import json
import re
import pkgutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def schema_bytes(name):
    filename = name + "-v1.schema.json"
    # Installed wheel has a uniquely named data package; source and ZipApp retain their layout.
    if (ROOT / "aegis_schema_data" / "__init__.py").is_file():
        return (ROOT / "aegis_schema_data" / filename).read_bytes()
    return pkgutil.get_data(__name__, "schemas/" + filename)

SCHEMAS = {name: json.loads(schema_bytes(name).decode("utf-8")) for name in ("contract", "receipt")}

MAX_JSON_DEPTH = 64

def enforce_json_depth(value):
    """Bound structural nesting before parsing; ignore brackets inside strings."""
    if not isinstance(value, str):
        raise ValueError("JSON input must be text")
    depth = 0
    in_string = False
    escaped = False
    for char in value:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise ValueError("JSON nesting exceeds depth limit")
        elif char in "]}":
            depth -= 1
    # Syntax and mismatched delimiters are checked by the JSON decoder.

def strict_loads(value):
    enforce_json_depth(value)
    def pairs(items):
        result = {}
        for key, val in items:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = val
        return result
    def reject(value):
        raise ValueError("unsupported JSON number: " + value)
    return json.loads(value, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)

def canonical_digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def shape(value, schema, loc="$"):
    """Validate only the schema keywords used by the v1 schemas."""
    if "const" in schema and value != schema["const"]:
        raise ValueError(loc + ": invalid constant")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(loc + ": invalid enum")
    kinds = schema.get("type", [])
    if isinstance(kinds, str):
        kinds = [kinds]
    types = {"object": dict, "array": list, "string": str, "integer": int, "null": type(None)}
    if kinds and type(value) not in [types[k] for k in kinds]:
        raise ValueError(loc + ": invalid type")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        if set(schema.get("required", [])) - value.keys() or (schema.get("additionalProperties") is False and value.keys() - props.keys()):
            raise ValueError(loc + ": missing or unknown field")
        for key, val in value.items():
            if key in props:
                shape(val, props[key], loc + "." + key)
    if isinstance(value, list):
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", len(value)):
            raise ValueError(loc + ": invalid array size")
        for i, val in enumerate(value):
            shape(val, schema["items"], loc + "[" + str(i) + "]")
    if isinstance(value, str):
        if not schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", len(value)):
            raise ValueError(loc + ": invalid string length")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            raise ValueError(loc + ": invalid pattern")
    if type(value) is int:
        if not schema.get("minimum", value) <= value <= schema.get("maximum", value):
            raise ValueError(loc + ": invalid integer range")

def relative_path(value, allow_dot=False):
    if value == "." and allow_dot:
        return
    parts = value.split("/")
    if any(part in ("", ".", "..") or part.casefold() in (".git", ".aegis") or part.endswith((" ", ".")) or re.search(r'[<>:"\\|?*\x00-\x1f]', part) for part in parts):
        raise ValueError("unsafe relative path")
    if any(re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part, re.I) for part in parts):
        raise ValueError("reserved path")

def unique(values):
    if len(values) != len(set(values)):
        raise ValueError("duplicate ID or path")

def validate_contract(contract):
    shape(contract, SCHEMAS["contract"])
    unique([p.casefold() for p in contract["source_scope"]])
    for p in contract["source_scope"]:
        relative_path(p, allow_dot=True)
    checks = [c["id"] for c in contract["checks"]]
    unique(checks)
    unique([c["id"] for c in contract["criteria"]])
    for c in contract["checks"]:
        relative_path(c["cwd"], allow_dot=True)
        if any("\x00" in arg for arg in c["argv"]):
            raise ValueError("NUL in argv")
    used = set()
    for criterion in contract["criteria"]:
        required = criterion["required_checks"]
        unique(required)
        if set(required) - set(checks):
            raise ValueError("unknown required check")
        used.update(required)
    if used != set(checks):
        raise ValueError("unreferenced check")

def validate_receipt(receipt):
    shape(receipt, SCHEMAS["receipt"])
    status, code = receipt["status"], receipt["exit_code"]
    if status == "passed" and code != 0:
        raise ValueError("passed requires exit code zero")
    if status == "failed" and (code is None or code == 0):
        raise ValueError("failed requires nonzero exit code")

def evaluate(contract, receipts, current_source, approved_digest):
    def report(status, reasons, checks=None):
        return {"status": status, "reasons": reasons, "checks": checks or {}}
    try:
        validate_contract(contract)
        for value in (current_source, approved_digest):
            shape(value, {"type": "string", "pattern": "^[a-f0-9]{64}$"})
        if canonical_digest(contract) != approved_digest:
            raise ValueError("contract not approved")
        if not isinstance(receipts, list) or len(receipts) > 256:
            raise ValueError("receipts must be a list of at most 256 entries")
    except (ValueError, TypeError, KeyError) as exc:
        return report("BLOCKED", [str(exc)])
    ids = {c["id"] for c in contract["checks"]}
    by_id = {}
    reasons = []
    for receipt in receipts:
        try:
            validate_receipt(receipt)
            if receipt["check_id"] not in ids:
                raise ValueError("unknown receipt check")
            by_id.setdefault(receipt["check_id"], []).append(receipt)
        except (ValueError, TypeError, KeyError) as exc:
            reasons.append("invalid receipt: " + str(exc))
    states = {}
    for check in sorted(ids):
        group = by_id.get(check, [])
        if len(group) != 1:
            states[check] = "BLOCKED"
            reasons.append(check + ": missing or duplicate receipt")
            continue
        r = group[0]
        if r["contract_digest"] != approved_digest or r["source_before"] != current_source or r["source_after"] != current_source:
            states[check] = "BLOCKED"
            reasons.append(check + ": stale evidence")
        elif r["status"] == "passed":
            states[check] = "PASS"
        elif r["status"] == "failed":
            states[check] = "FAIL"
            reasons.append(check + ": nonzero exit")
        else:
            states[check] = "BLOCKED"
            reasons.append(check + ": " + r["status"])
    status = "FAIL" if "FAIL" in states.values() else "BLOCKED" if reasons or "BLOCKED" in states.values() else "PASS"
    return report(status, reasons, states)
