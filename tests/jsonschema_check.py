"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

A check of JSON Schema documents against Draft 2020-12, written in the tests (the package uses the standard library
only, and so do its tests). Two parts:

- meta_faults(schema): every keyword used is a keyword of Draft 2020-12 with a value of the type the draft gives it
  (or an annotation named x-...); every subschema is a schema; every $ref is a URI fragment that resolves; every
  pattern compiles. Unknown keywords are refused, which is stricter than the draft, so that a misspelt keyword is
  caught.
- instance_faults(instance, schema): validates an instance by the keywords used here.
"""
import re
import urllib.parse

DIALECT = "https://json-schema.org/draft/2020-12/schema"
TYPES = ("null", "boolean", "object", "array", "number", "string", "integer")
STRINGS = ("$schema", "$id", "$comment", "title", "description", "$anchor")
NONNEG = ("minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties")
NUMBERS = ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf")
SCHEMA_MAPS = ("properties", "patternProperties", "$defs", "dependentSchemas")
SCHEMA_ONE = ("additionalProperties", "items", "contains", "not", "if", "then", "else", "propertyNames",
              "unevaluatedItems", "unevaluatedProperties")
SCHEMA_LISTS = ("anyOf", "oneOf", "allOf", "prefixItems")
OTHER = ("type", "required", "enum", "const", "uniqueItems", "pattern", "$ref", "format", "default", "examples",
         "deprecated", "readOnly", "writeOnly", "dependentRequired", "contentMediaType", "contentEncoding")
URI_FRAGMENT = re.compile(r"^#(/([A-Za-z0-9\-._~!$&'()*+,;=:@]|%[0-9A-Fa-f]{2}|~[01])*)*$")


def _resolve(root, ref):
    node = root
    for part in ref[2:].split("/") if ref != "#" else []:
        part = urllib.parse.unquote(part).replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def meta_faults(schema, root=None, path="#"):
    root = schema if root is None else root
    out = []
    if isinstance(schema, bool):
        return out
    if not isinstance(schema, dict):
        return ["%s is not a schema (an object or a boolean)" % path]
    if path == "#" and schema.get("$schema") != DIALECT:
        out.append("the root's $schema is not the Draft 2020-12 dialect")
    for k, v in schema.items():
        p = "%s/%s" % (path, k)
        if k.startswith("x-"):
            continue
        if k in STRINGS:
            if not isinstance(v, str):
                out.append("%s is not a string" % p)
        elif k in NONNEG:
            if not (_is_int(v) and v >= 0):
                out.append("%s is not a non-negative integer" % p)
        elif k in NUMBERS:
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                out.append("%s is not a number" % p)
        elif k in SCHEMA_MAPS:
            if not isinstance(v, dict):
                out.append("%s is not an object of schemas" % p)
            else:
                for name, sub in v.items():
                    if k == "patternProperties":
                        try:
                            re.compile(name)
                        except re.error:
                            out.append("%s has a pattern that does not compile" % p)
                    out += meta_faults(sub, root, "%s/%s" % (p, name))
        elif k in SCHEMA_ONE:
            out += meta_faults(v, root, p)
        elif k in SCHEMA_LISTS:
            if not (isinstance(v, list) and v):
                out.append("%s is not a non-empty array of schemas" % p)
            else:
                for i, sub in enumerate(v):
                    out += meta_faults(sub, root, "%s/%d" % (p, i))
        elif k == "type":
            vals = v if isinstance(v, list) else [v]
            if not vals or any(t not in TYPES for t in vals) or len(set(vals)) != len(vals):
                out.append("%s is not a type or a list of distinct types" % p)
        elif k == "required":
            if not (isinstance(v, list) and all(isinstance(x, str) for x in v) and len(set(v)) == len(v)):
                out.append("%s is not an array of distinct strings" % p)
        elif k == "enum":
            if not isinstance(v, list) or not v:
                out.append("%s is not a non-empty array" % p)
        elif k == "uniqueItems":
            if not isinstance(v, bool):
                out.append("%s is not a boolean" % p)
        elif k == "pattern":
            try:
                re.compile(v)
            except (re.error, TypeError):
                out.append("%s does not compile" % p)
        elif k == "$ref":
            if not (isinstance(v, str) and URI_FRAGMENT.match(v)):
                out.append("%s is not a URI fragment" % p)
            elif _resolve(root, v) is None:
                out.append("%s does not resolve" % p)
        elif k in OTHER:
            pass
        else:
            out.append("%s is not a keyword of Draft 2020-12" % p)
    return out


def _type_ok(v, t):
    return {"null": v is None, "boolean": isinstance(v, bool), "object": isinstance(v, dict),
            "array": isinstance(v, list), "string": isinstance(v, str), "integer": _is_int(v),
            "number": (isinstance(v, (int, float)) and not isinstance(v, bool))}[t]


def _eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def instance_faults(inst, schema, root=None, path="$"):
    root = schema if root is None else root
    if schema is True:
        return []
    if schema is False:
        return ["%s is refused by a false schema" % path]
    out = []
    if "$ref" in schema:
        out += instance_faults(inst, _resolve(root, schema["$ref"]), root, path)
    if "type" in schema:
        ts = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(inst, t) for t in ts):
            return out + ["%s is not of type %s" % (path, "/".join(ts))]
    if "const" in schema and not _eq(inst, schema["const"]):
        out.append("%s is not the constant" % path)
    if "enum" in schema and not any(_eq(inst, e) for e in schema["enum"]):
        out.append("%s is not one of the enum" % path)
    if isinstance(inst, str):
        if len(inst) < schema.get("minLength", 0):
            out.append("%s is shorter than minLength" % path)
        if "pattern" in schema and not re.search(schema["pattern"], inst):
            out.append("%s does not match the pattern" % path)
    if _is_int(inst) and "minimum" in schema and inst < schema["minimum"]:
        out.append("%s is below the minimum" % path)
    if isinstance(inst, list):
        if len(inst) < schema.get("minItems", 0):
            out.append("%s has fewer than minItems" % path)
        if "maxItems" in schema and len(inst) > schema["maxItems"]:
            out.append("%s has more than maxItems" % path)
        if schema.get("uniqueItems"):
            seen = []
            for x in inst:
                if any(_eq(x, y) for y in seen):
                    out.append("%s holds an item twice" % path)
                    break
                seen.append(x)
        if "items" in schema:
            for i, x in enumerate(inst):
                out += instance_faults(x, schema["items"], root, "%s[%d]" % (path, i))
    if isinstance(inst, dict):
        for r in schema.get("required", []):
            if r not in inst:
                out.append("%s lacks the required %s" % (path, r))
        props = schema.get("properties", {})
        for k, v in inst.items():
            if k in props:
                out += instance_faults(v, props[k], root, "%s.%s" % (path, k))
            elif "additionalProperties" in schema:
                out += instance_faults(v, schema["additionalProperties"], root, "%s.%s" % (path, k))
    for key in ("anyOf", "oneOf"):
        if key in schema:
            passing = [s for s in schema[key] if not instance_faults(inst, s, root, path)]
            if key == "anyOf" and not passing:
                out.append("%s matches none of anyOf" % path)
            if key == "oneOf" and len(passing) != 1:
                out.append("%s matches %d of oneOf" % (path, len(passing)))
    for s in schema.get("allOf", []):
        out += instance_faults(inst, s, root, path)
    return out
