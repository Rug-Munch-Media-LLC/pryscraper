#!/usr/bin/env python3
"""Validate every Apify actor package's input schema (stdlib only).

Runs the same checks Apify's platform applies before accepting an actor:
- ``INPUT_SCHEMA.json`` is a JSON object with ``schemaVersion: 1``;
- every property has a supported JSON-Schema ``type`` and a valid Apify
  ``editor`` (numeric fields accept only ``number``/``hidden``);
- every ``required`` name exists in ``properties``;
- ``minimum <= maximum`` when both are set; ``enum`` is a list when present;
- the standalone schema equals the embedded ``actor.json.input`` block;
- ``actor.json`` carries ``actorSpecification: 1``, a ``[N].[N]`` version, an
  ``output`` reference to ``output_schema.json`` and a ``dockerfile`` that
  resolves on disk.

Usage: python3 scripts/validate_actor_schemas.py [--root actor_factory/actors]
Exit: 0 = every actor valid, 1 = one or more problems.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from pathlib import Path

logger = logging.getLogger(__name__)
REPO = Path(__file__).resolve().parent.parent
DEFAULT_ROOT = REPO / "actor_factory" / "actors"

VALID_TYPES = {"string", "integer", "boolean", "array", "object", "number", "float"}
VALID_EDITORS = {
    "string",
    "textfield",
    "textarea",
    "select",
    "checkbox",
    "number",
    "json",
    "stringList",
    "requestListSources",
    "keyValue",
    "dateInterval",
    "hidden",
}
NUMERIC_TYPES = {"integer", "number", "float"}
NUMERIC_EDITORS = {"number", "hidden"}
VERSION_RE = re.compile(r"^\d+\.\d+$")
REQUIRED_FILES = ("output_schema.json", "dataset_schema.json")


def _flag(problems: list[str], ok: bool, message: str) -> None:
    """Append ``message`` unless ``ok``."""
    if not ok:
        problems.append(message)


def _check_editor(
    actor: str, name: str, ptype: object, editor: object, problems: list[str]
) -> None:
    """Validate one property's editor (present, valid, numeric-compatible)."""
    label = f"{actor}/{name}"
    if editor is None:
        problems.append(f"{label}: missing editor")
        return
    valid = editor in VALID_EDITORS
    _flag(problems, valid, f"{label}: invalid editor {editor!r}")
    numeric_ok = ptype not in NUMERIC_TYPES or editor in NUMERIC_EDITORS
    _flag(
        problems,
        numeric_ok,
        f"{label}: numeric field editor must be number/hidden, got {editor!r}",
    )


def _check_bounds(actor: str, name: str, prop: dict, problems: list[str]) -> None:
    """Validate minimum/maximum ordering and enum shape for one property."""
    label = f"{actor}/{name}"
    lo, hi = prop.get("minimum"), prop.get("maximum")
    both_set = lo is not None and hi is not None
    _flag(problems, not both_set or lo <= hi, f"{label}: minimum {lo} > maximum {hi}")
    enum = prop.get("enum")
    _flag(
        problems,
        enum is None or isinstance(enum, list),
        f"{label}: enum must be a list",
    )


def _check_property(actor: str, name: str, prop: dict, problems: list[str]) -> None:
    """Append every schema violation of one input property."""
    ptype = prop.get("type")
    _flag(
        problems,
        ptype in VALID_TYPES,
        f"{actor}/{name}: unsupported type {ptype!r}",
    )
    _check_editor(actor, name, ptype, prop.get("editor"), problems)
    _check_bounds(actor, name, prop, problems)


def _check_properties(actor: str, props: dict, problems: list[str]) -> None:
    """Validate each property object under properties."""
    for name, prop in props.items():
        if not isinstance(prop, dict):
            problems.append(f"{actor}/{name}: property must be an object")
            continue
        _check_property(actor, name, prop, problems)


def _check_required(actor: str, schema: dict, props: dict, problems: list[str]) -> None:
    """Every required name must exist in properties."""
    for req in schema.get("required") or []:
        _flag(
            problems,
            req in props,
            f"{actor}: required {req!r} not in properties",
        )


def _schema_root(actor: str, schema: dict, problems: list[str]) -> dict | None:
    """Check the schema root; return ``properties`` or None when absent."""
    _flag(
        problems,
        schema.get("type") == "object",
        f"{actor}: input schema root type must be object",
    )
    _flag(
        problems,
        schema.get("schemaVersion") == 1,
        f"{actor}: input schemaVersion must be 1",
    )
    props = schema.get("properties")
    _flag(
        problems,
        isinstance(props, dict),
        f"{actor}: input schema declares no properties",
    )
    return props if isinstance(props, dict) and props else None


def _check_schema(actor: str, schema: dict, problems: list[str]) -> None:
    """Append every schema-level violation of one INPUT_SCHEMA.json."""
    props = _schema_root(actor, schema, problems)
    if props is None:
        return
    _flag(problems, "urls" in props, f"{actor}: input schema missing urls")
    _check_required(actor, schema, props, problems)
    _check_properties(actor, props, problems)


def _read_actor_json(actor: str, adir: Path, problems: list[str]) -> tuple[dict, dict] | None:
    """Read actor.json + INPUT_SCHEMA.json; append a problem and return None on failure."""
    try:
        spec = json.loads((adir / "actor.json").read_text())
        schema = json.loads((adir / "INPUT_SCHEMA.json").read_text())
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("invalid actor JSON in %s: %s", actor, exc)
        problems.append(f"{actor}: invalid JSON: {exc}")
        return None
    return spec, schema


def _check_references(
    actor: str, adir: Path, spec: dict, schema: dict, problems: list[str]
) -> None:
    """Check the files actor.json references and the embedded schema match."""
    dockerfile = spec.get("dockerfile")
    resolves = isinstance(dockerfile, str) and (adir / dockerfile.lstrip("./")).is_file()
    _flag(problems, resolves, f"{actor}: dockerfile {dockerfile!r} does not resolve")
    _flag(
        problems,
        spec.get("input") == schema,
        f"{actor}: actor.json input != INPUT_SCHEMA.json",
    )
    for name in REQUIRED_FILES:
        _flag(
            problems,
            (adir / name).is_file(),
            f"{actor}: missing {name}",
        )


def _check_actor_spec(
    actor: str, adir: Path, spec: dict, schema: dict, problems: list[str]
) -> None:
    """Validate actor.json metadata and the files it references."""
    _flag(
        problems,
        spec.get("actorSpecification") == 1,
        f"{actor}: actorSpecification must be 1",
    )
    version = str(spec.get("version", ""))
    _flag(
        problems,
        bool(VERSION_RE.match(version)),
        f"{actor}: version {version!r} must be [N].[N]",
    )
    _flag(
        problems,
        spec.get("output") == "./output_schema.json",
        f'{actor}: output must be "./output_schema.json"',
    )
    _check_references(actor, adir, spec, schema, problems)


def _check_actor(actor_dir: Path, problems: list[str]) -> None:
    """Validate one ``actor_factory/actors/<name>/.actor`` package."""
    actor = actor_dir.name
    adir = actor_dir / ".actor"
    paths = (adir / "actor.json", adir / "INPUT_SCHEMA.json")
    if not all(p.is_file() for p in paths):
        problems.append(f"{actor}: missing actor.json or INPUT_SCHEMA.json")
        return
    loaded = _read_actor_json(actor, adir, problems)
    if loaded is None:
        return
    spec, schema = loaded
    _check_schema(actor, schema, problems)
    _check_actor_spec(actor, adir, spec, schema, problems)


def _validate(root: Path) -> list[str]:
    """Validate every actor under ``root``; return a list of problems."""
    problems: list[str] = []
    for actor_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        _check_actor(actor_dir, problems)
    return problems


def _report(root: Path, problems: list[str]) -> int:
    """Print the validation verdict; return the process exit code."""
    count = sum(1 for p in root.iterdir() if p.is_dir())
    if not problems:
        print(f"OK: {count} actor input schemas valid")
        return 0
    print(f"FAIL: {len(problems)} problem(s) across {count} actors")
    for problem in problems:
        print(f"  {problem}")
    return 1


def main() -> int:
    """CLI entry point: validate all actor schemas and report the count."""
    ap = argparse.ArgumentParser(description="Validate Apify actor input schemas.")
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    args = ap.parse_args()
    root = Path(args.root)
    if not root.is_dir():
        print(f"FAIL: actor root missing: {root}", file=sys.stderr)
        return 1
    return _report(root, _validate(root))


if __name__ == "__main__":
    raise SystemExit(main())
