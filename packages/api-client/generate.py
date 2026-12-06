"""Generate the API clients' types from the contract, services/api/openapi.json (step E; notice #108).

    python packages/api-client/generate.py          # write the generated files
    python packages/api-client/generate.py --check  # exit 1 if a generated file is out of date

Plain Python, no packages: the same output on every machine, so CI can check that what is
committed is what the contract gives. Writes:

- typescript/schema.ts: a type for every schema, and `Paths`, the request body, query and
  answer of every operation.

The contract is the source of truth: never edit a generated file by hand. Change the API, update
openapi.json (services/api/tests/test_openapi_contract.py), then run this.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACT = HERE.parent.parent / "services" / "api" / "openapi.json"
HEADER = "Generated from services/api/openapi.json by packages/api-client/generate.py. Do not edit."
METHODS = ("get", "post", "put", "patch", "delete")


def type_name(name: str) -> str:
    """A schema's name as a type name: letters, digits and _ only, not starting with a digit."""
    cleaned = re.sub(r"[^0-9A-Za-z_]", "_", name)
    return cleaned if not cleaned[:1].isdigit() else f"_{cleaned}"


def ref_name(ref: str) -> str:
    return type_name(ref.rsplit("/", 1)[-1])


def literal(value) -> str:
    return json.dumps(value, ensure_ascii=False)


# ---------------------------------------------------------------- TypeScript

def ts_type(schema: dict) -> str:
    if not schema:
        return "unknown"
    if "$ref" in schema:
        return ref_name(schema["$ref"])
    if "const" in schema:
        return literal(schema["const"])
    if "enum" in schema:
        return " | ".join(literal(v) for v in schema["enum"])
    for key in ("anyOf", "oneOf"):
        if key in schema:
            parts = []
            for option in schema[key]:
                rendered = ts_type(option)
                if rendered not in parts:
                    parts.append(rendered)
            return " | ".join(parts)
    if "allOf" in schema:
        return " & ".join(ts_type(option) for option in schema["allOf"])
    kind = schema.get("type")
    if isinstance(kind, list):
        return " | ".join(ts_type({**schema, "type": k}) for k in kind)
    if kind == "null":
        return "null"
    if kind == "string":
        return "string"
    if kind in ("integer", "number"):
        return "number"
    if kind == "boolean":
        return "boolean"
    if kind == "array":
        inner = ts_type(schema.get("items", {}))
        return f"({inner})[]" if "|" in inner or "&" in inner else f"{inner}[]"
    if kind == "object" or "properties" in schema:
        return ts_object(schema)
    return "unknown"


def ts_object(schema: dict, indent: str = "") -> str:
    properties = schema.get("properties", {})
    extra = schema.get("additionalProperties")
    if not properties:
        if isinstance(extra, dict) and extra:
            return f"Record<string, {ts_type(extra)}>"
        return "Record<string, unknown>"
    required = set(schema.get("required", []))
    lines = ["{"]
    for name, prop in properties.items():
        if description := prop.get("description"):
            lines.append(f"{indent}  /** {description.strip().replace('*/', '* /')} */")
        key = name if re.fullmatch(r"[A-Za-z_$][0-9A-Za-z_$]*", name) else literal(name)
        optional = "" if name in required else "?"
        lines.append(f"{indent}  {key}{optional}: {ts_type(prop)};")
    lines.append(f"{indent}}}")
    return "\n".join(lines)


def ts_body(operation: dict) -> str | None:
    content = operation.get("requestBody", {}).get("content", {})
    for media in ("application/json", "multipart/form-data"):
        if media in content:
            return ts_type(content[media].get("schema", {}))
    return None


def ts_answer(operation: dict) -> str:
    for code, response in sorted(operation.get("responses", {}).items()):
        if code.startswith("2"):
            schema = response.get("content", {}).get("application/json", {}).get("schema")
            return ts_type(schema) if schema else "void"
    return "void"


def ts_query(operation: dict) -> str | None:
    params = [p for p in operation.get("parameters", []) if p.get("in") == "query"]
    if not params:
        return None
    parts = []
    for p in params:
        optional = "" if p.get("required") else "?"
        parts.append(f"{p['name']}{optional}: {ts_type(p.get('schema', {}))}")
    return "{ " + "; ".join(parts) + " }"


def typescript(contract: dict) -> str:
    out = [f"// {HEADER}", f"// API {contract['info']['title']} {contract['info']['version']}", ""]
    for name, schema in sorted(contract.get("components", {}).get("schemas", {}).items()):
        if description := schema.get("description"):
            out.append("/** " + " ".join(description.split()).replace("*/", "* /") + " */")
        out.append(f"export type {type_name(name)} = {ts_type(schema)};")
        out.append("")
    out.append("/** Every operation: its path, method, request body, query and answer. */")
    out.append("export type Paths = {")
    for path, item in sorted(contract.get("paths", {}).items()):
        out.append(f"  {literal(path)}: {{")
        for method in METHODS:
            if method not in item:
                continue
            operation = item[method]
            fields = []
            if (body := ts_body(operation)) is not None:
                fields.append(f"body: {body}")
            if (query := ts_query(operation)) is not None:
                fields.append(f"query: {query}")
            fields.append(f"answer: {ts_answer(operation)}")
            out.append(f"    {method}: {{ " + "; ".join(fields) + " };")
        out.append("  };")
    out.append("};")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- files

def outputs(contract: dict) -> dict[Path, str]:
    return {HERE / "typescript" / "schema.ts": typescript(contract)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="change nothing; fail if a file is out of date")
    args = parser.parse_args(argv)
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    stale = []
    for path, text in outputs(contract).items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        if args.check:
            stale.append(path.relative_to(HERE))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(HERE)}")
    if stale:
        print("out of date (run packages/api-client/generate.py): " + ", ".join(map(str, stale)), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
