"""Generate the API clients' types from the contract, services/api/openapi.json (step E; notice #108).

    python packages/api-client/generate.py          # write the generated files
    python packages/api-client/generate.py --check  # exit 1 if a generated file is out of date

Plain Python, no packages: the same output on every machine, so CI can check that what is
committed is what the contract gives. Writes:

- typescript/schema.ts: a type for every schema, and `Paths`, the request body, query and
  answer of every operation.
- dart/lib/dolab_api.dart: a class for every object schema, with fromJson and toJson, for the
  Android app (step G). Dates and times become DateTime; a value of more than one type (a
  price given as a number or a string, say) stays `Object?`; toJson leaves out unset (null)
  optional fields, so a request that must send an explicit null builds its map itself.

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


# ---------------------------------------------------------------- Dart

DART_RESERVED = {
    "abstract", "as", "assert", "async", "await", "break", "case", "catch", "class", "const", "continue",
    "covariant", "default", "deferred", "do", "dynamic", "else", "enum", "export", "extends", "extension",
    "external", "factory", "false", "final", "finally", "for", "Function", "get", "hide", "if", "implements",
    "import", "in", "interface", "is", "late", "library", "mixin", "new", "null", "of", "on", "operator",
    "part", "required", "rethrow", "return", "set", "show", "static", "super", "switch", "sync", "this",
    "throw", "true", "try", "typedef", "var", "void", "while", "with", "yield",
}


def dart_field(name: str) -> str:
    parts = [p for p in re.split(r"[^0-9A-Za-z]+", name) if p]
    camel = parts[0].lower() + "".join(p[:1].upper() + p[1:] for p in parts[1:]) if parts else "value"
    if camel[:1].isdigit():
        camel = f"v{camel}"
    return f"{camel}_" if camel in DART_RESERVED else camel


def _nullable_parts(schema: dict) -> tuple[dict, bool]:
    """(the schema without its null option, whether null is allowed)."""
    for key in ("anyOf", "oneOf"):
        if key in schema:
            options = [o for o in schema[key] if o.get("type") != "null"]
            nullable = len(options) != len(schema[key])
            if len(options) == 1:
                return options[0], nullable
            return {key: options}, nullable
    return schema, False


class DartKind:
    """How one value is typed, read from JSON and written back."""

    def __init__(self, base: str, decode, encode):
        self.base, self.decode, self.encode = base, decode, encode


def dart_kind(schema: dict, objects: set[str]) -> DartKind:
    if "$ref" in schema:
        name = ref_name(schema["$ref"])
        if name in objects:
            return DartKind(name, lambda v: f"{name}.fromJson({v} as Map<String, dynamic>)", lambda v: f"{v}.toJson()")
        return DartKind("String", lambda v: f"{v} as String", lambda v: v)  # a named enum of strings
    if "anyOf" in schema or "oneOf" in schema or "allOf" in schema:
        return DartKind("Object", lambda v: f"{v} as Object", lambda v: v)
    if "enum" in schema or "const" in schema:
        values = schema.get("enum", [schema.get("const")])
        if all(isinstance(x, str) for x in values):
            return DartKind("String", lambda v: f"{v} as String", lambda v: v)
        return DartKind("Object", lambda v: f"{v} as Object", lambda v: v)
    kind = schema.get("type")
    if kind == "string":
        if schema.get("format") == "date-time":
            return DartKind("DateTime", lambda v: f"DateTime.parse({v} as String)", lambda v: f"{v}.toIso8601String()")
        return DartKind("String", lambda v: f"{v} as String", lambda v: v)
    if kind == "integer":
        return DartKind("int", lambda v: f"({v} as num).toInt()", lambda v: v)
    if kind == "number":
        return DartKind("double", lambda v: f"({v} as num).toDouble()", lambda v: v)
    if kind == "boolean":
        return DartKind("bool", lambda v: f"{v} as bool", lambda v: v)
    if kind == "array":
        inner_schema, inner_null = _nullable_parts(schema.get("items", {}))
        inner = dart_kind(inner_schema, objects)
        mark = "?" if inner_null else ""
        decode_one = (lambda e: f"{e} == null ? null : {inner.decode(e)}") if inner_null else inner.decode
        encode_one = (lambda e: f"{e} == null ? null : {inner.encode(e + '!')}") if inner_null else inner.encode
        return DartKind(
            f"List<{inner.base}{mark}>",
            lambda v: f"({v} as List<dynamic>).map((e) => {decode_one('e')}).toList()",
            lambda v: f"{v}.map((e) => {encode_one('e')}).toList()",
        )
    if kind == "object" or "properties" in schema or "additionalProperties" in schema:
        return DartKind("Map<String, dynamic>", lambda v: f"{v} as Map<String, dynamic>", lambda v: v)
    return DartKind("Object", lambda v: f"{v} as Object", lambda v: v)


def dart_class(name: str, schema: dict, objects: set[str]) -> str:
    required = set(schema.get("required", []))
    fields = []
    for json_name, prop in schema.get("properties", {}).items():
        inner, nullable = _nullable_parts(prop)
        kind = dart_kind(inner, objects)
        optional = nullable or json_name not in required
        fields.append((json_name, dart_field(json_name), kind, optional, json_name in required))
    lines = []
    if description := schema.get("description"):
        lines += [f"/// {line}" for line in " ".join(description.split()).split(". ") if line]
    lines.append(f"class {name} {{")
    if fields:
        lines.append(f"  const {name}({{")
        for json_name, field, kind, optional, is_required in fields:
            lines.append(f"    {'required ' if is_required else ''}this.{field},")
        lines.append("  });")
    else:
        lines.append(f"  const {name}();")
    lines.append("")
    for json_name, field, kind, optional, _ in fields:
        lines.append(f"  /// JSON `{json_name}`.")
        lines.append(f"  final {kind.base}{'?' if optional else ''} {field};")
    lines.append("")
    lines.append(f"  factory {name}.fromJson(Map<String, dynamic> json) => {name}(")
    for json_name, field, kind, optional, _ in fields:
        read = f"json[{literal(json_name)}]"
        value = f"{read} == null ? null : {kind.decode(read)}" if optional else kind.decode(read)
        lines.append(f"        {field}: {value},")
    lines.append("      );")
    lines.append("")
    lines.append("  Map<String, dynamic> toJson() => <String, dynamic>{")
    for json_name, field, kind, optional, _ in fields:
        if optional:
            lines.append(f"        if ({field} != null) {literal(json_name)}: {kind.encode(field + '!')},")
        else:
            lines.append(f"        {literal(json_name)}: {kind.encode(field)},")
    lines.append("      };")
    lines.append("}")
    return "\n".join(lines)


def dart(contract: dict) -> str:
    schemas = contract.get("components", {}).get("schemas", {})
    objects = {type_name(n) for n, s in schemas.items() if s.get("type") == "object" or "properties" in s}
    out = [f"// {HEADER}", f"// API {contract['info']['title']} {contract['info']['version']}",
           "// ignore_for_file: unnecessary_null_comparison", "", "library;", ""]
    for name, schema in sorted(schemas.items()):
        if type_name(name) in objects:
            out.append(dart_class(type_name(name), schema, objects))
            out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


# ---------------------------------------------------------------- files

def outputs(contract: dict) -> dict[Path, str]:
    return {
        HERE / "typescript" / "schema.ts": typescript(contract),
        HERE / "dart" / "lib" / "dolab_api.dart": dart(contract),
    }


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
