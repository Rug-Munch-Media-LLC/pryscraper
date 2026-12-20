# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Regression: the quota read must compare ``Usage.created_at`` to a datetime.

Bug (2026-12-20): ``load_quota_from_db`` compared the ``timestamp without time
zone`` column against a float epoch (``month_start_timestamp()``). Postgres
raised ``operator does not exist: timestamp without time zone >= double
precision``; the fail-closed quota read then marked the bucket unverified and
denied every internal ``/v1/search`` as ``quota_unavailable``.
"""

from __future__ import annotations

import asyncio
from datetime import datetime

from pry.core import user_ratelimit_quota as quota_mod


class _Result:
    def scalar(self):
        return 0


class _Session:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def execute(self, stmt):
        self.stmt = stmt
        return _Result()


def test_month_start_datetime_is_naive_datetime() -> None:
    value = quota_mod._month_start_datetime()
    assert isinstance(value, datetime)
    assert value.tzinfo is None
    assert (value.day, value.hour, value.minute, value.second) == (1, 0, 0, 0)


def test_load_quota_binds_a_datetime_not_a_float(monkeypatch) -> None:
    session = _Session()
    monkeypatch.setattr(quota_mod, "_session_scope", lambda: lambda: session)
    assert asyncio.run(quota_mod.load_quota_from_db("key_1")) == 0
    params = list(session.stmt.compile().params.values())
    assert any(isinstance(v, datetime) for v in params)
    assert not any(isinstance(v, float) for v in params)
