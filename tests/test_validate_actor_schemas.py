# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Every committed Apify actor input schema must validate (CI gate).

Runs the shared ``scripts/validate_actor_schemas.py`` check over the whole
``actor_factory/actors`` tree so a bad schema fails the unit suite too - not
only the ``apify-actor.yml`` workflow.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from validate_actor_schemas import _validate as validate  # noqa: E402

ACTORS_ROOT = REPO / "actor_factory" / "actors"


def test_all_actor_input_schemas_valid() -> None:
    problems = validate(ACTORS_ROOT)
    assert problems == [], "\n".join(problems)


def test_validator_flags_a_bad_editor(tmp_path: Path) -> None:
    """The validator must catch the real defect class it guards against."""
    actor = tmp_path / "pry-bad-actor" / ".actor"
    actor.mkdir(parents=True)
    schema = {
        "type": "object",
        "schemaVersion": 1,
        "properties": {
            "urls": {"type": "array", "editor": "requestListSources"},
            "flag": {"type": "boolean", "editor": "boolean"},
        },
    }
    (actor / "INPUT_SCHEMA.json").write_text(__import__("json").dumps(schema))
    (actor / "actor.json").write_text(
        __import__("json").dumps(
            {
                "actorSpecification": 1,
                "version": "1.0",
                "dockerfile": "./Dockerfile",
                "output": "./output_schema.json",
                "input": schema,
            }
        )
    )
    (actor / "Dockerfile").write_text("FROM scratch\n")
    (actor / "output_schema.json").write_text("{}")
    (actor / "dataset_schema.json").write_text("{}")
    problems = validate(tmp_path)
    assert any("invalid editor 'boolean'" in p for p in problems), problems
