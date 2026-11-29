"""Orchestrator 내부 어댑터 — Extractor 출력을 db_helpers 인터페이스에 연결."""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from src.utils.db_helpers import (
    upsert_activity,
    upsert_metric,
    upsert_metrics_batch,
    upsert_laps_batch,
    upsert_best_efforts_batch,
    upsert_daily_wellness,
)
from src.utils.metric_priority import resolve_for_scope
from src.sync.stream_meta_store import store_streams

log = logging.getLogger(__name__)


_MAX_SPEED_MS = 30.0


def sanitize_activity_core(core: dict) -> dict:
    """센서 미측정/GPS 글리치 값을 NULL로 정리.

    심박 0은 '측정 없음'(센서 미착용), 30 m/s 초과 속도는 GPS 글리치다.
    """
    clean = dict(core)
    for key in ("avg_hr", "max_hr"):
        if clean.get(key) == 0:
            clean[key] = None
    max_speed = clean.get("max_speed_ms")
    if max_speed is not None and max_speed > _MAX_SPEED_MS:
        clean["max_speed_ms"] = None
    return clean


def save_activity_core(conn: sqlite3.Connection, core_dict: dict) -> int:
    """activity_summaries UPSERT. Returns: row id."""
    from src.utils.dedup import assign_group_id
    activity_id = upsert_activity(conn, sanitize_activity_core(core_dict))
    assign_group_id(conn, activity_id)
    return activity_id


def save_metrics(
    conn: sqlite3.Connection,
    scope_type: str,
    scope_id: str | int,
    source: str,
    metrics: list,
) -> int:
    """MetricRecord 리스트 → metric_store batch UPSERT.

    MetricRecord (dataclass) 또는 dict 모두 허용.
    """
    dicts: list[dict] = []
    for m in metrics:
        if hasattr(m, "metric_name"):  # MetricRecord dataclass
            d: dict[str, Any] = {
                "metric_name": m.metric_name,
                "category": m.category,
                "provider": source,
                "numeric_value": m.numeric_value,
                "text_value": m.text_value,
                "json_value": m.json_value,
                "algorithm_version": m.algorithm_version,
                "confidence": m.confidence,
                "raw_name": m.raw_name,
                "parent_metric_id": m.parent_metric_id,
            }
        else:
            d = dict(m)
            d.setdefault("provider", source)
        dicts.append(d)
    return upsert_metrics_batch(conn, scope_type, str(scope_id), dicts)


def save_laps(conn: sqlite3.Connection, activity_id: int, laps: list[dict]) -> int:
    return upsert_laps_batch(conn, activity_id, laps)


def save_streams(
    conn: sqlite3.Connection, activity_id: int, rows: list[dict]
) -> int:
    return store_streams(conn, activity_id, rows)


def save_best_efforts(
    conn: sqlite3.Connection, activity_id: int, efforts: list[dict]
) -> int:
    return upsert_best_efforts_batch(conn, activity_id, efforts)


def save_daily_wellness(
    conn: sqlite3.Connection, date_str: str, core: dict, *, provider: str, overwrite: bool = False
) -> int:
    core["date"] = date_str
    return upsert_daily_wellness(conn, core, overwrite=overwrite, provider=provider)


def save_daily_fitness(
    conn: sqlite3.Connection, date_str: str, source: str, fitness: dict
) -> None:
    """ctl/atl/tsb/ramp_rate/vo2max를 metric_store(scope=daily)에 저장."""
    metric_map = {
        "ctl":       ("ctl",       "load"),
        "atl":       ("atl",       "load"),
        "tsb":       ("tsb",       "load"),
        "ramp_rate": ("ramp_rate", "load"),
        "vo2max":    ("vo2max",    "capacity"),
    }
    for fitness_key, (metric_name, category) in metric_map.items():
        val = fitness.get(fitness_key)
        if val is not None:
            upsert_metric(
                conn, "daily", date_str, metric_name, source,
                numeric_value=float(val),
                category=category,
            )


def resolve_primaries(
    conn: sqlite3.Connection, scope_type: str, scope_id: str | int
) -> int:
    return resolve_for_scope(conn, scope_type, str(scope_id))
