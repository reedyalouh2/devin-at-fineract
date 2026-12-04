"""Validate JSON against the subset of JSON Schema (Draft 7) this repository's schemas use.

Standard library only. Supports type, enum, pattern, required, properties, additionalProperties: false
and items. Used to check what Devin reports instead of trusting it, and to check our own schema's size
against the API's 64 KB limit.
"""

import json
import re

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "number": (int, float), "integer": int}
SUPPORTED = {"$schema", "title", "description", "type", "enum", "pattern", "required", "properties",
             "additionalProperties", "items"}
MAX_SCHEMA_BYTES = 64 * 1024  # Devin's limit for structured_output_schema


def validate(value, schema, path="$"):
    """Return a list of error strings; empty means valid."""
    errors = []
    unsupported = set(schema) - SUPPORTED
    if unsupported:
        return [f"{path}: schema uses unsupported keywords {sorted(unsupported)}"]
    expected = schema.get("type")
    if expected:
        python_type = TYPES[expected]
        if not isinstance(value, python_type) or (expected in ("number", "integer") and isinstance(value, bool)):
            return [f"{path}: expected {expected}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if "pattern" in schema and isinstance(value, str) and not re.search(schema["pattern"], value):
        errors.append(f"{path}: {value!r} doesn't match {schema['pattern']}")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required '{key}'")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                errors += validate(item, properties[key], f"{path}.{key}")
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected property '{key}'")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errors += validate(item, schema["items"], f"{path}[{i}]")
    return errors


def schema_size_ok(schema):
    return len(json.dumps(schema, separators=(",", ":")).encode()) <= MAX_SCHEMA_BYTES
