"""컨텍스트 에피소드 삭제 연쇄 (NEW-18·28) — running.db 는 한 트랜잭션, commit 은 호출자.

대화(coach.db, ADR-085)는 파일이 달라 한 번에 묶이지 않는다: running.db 에 쓰기를 해 잠금을 잡은 뒤 대화를 지워 저장한다.
그 뒤에 실패하면 대화만 지워진 상태이고, 다시 삭제하면 끝난다.

질병: plan_adjustments 의 질병 흔적 익명화 + 질병만이 근거인 proposed 철회 + ai_cache 전체 삭제 +
선택한 대화 스레드 메시지 삭제(+빈 스레드 정리) + thread_id 없는 메시지 삭제. 여행·고도는 이력을 보존한다.
부상(ADR-058): plan_adjustments 의 injury 신호 익명화 + 부상만이 트리거인 proposed 철회. AI 로는 원문을 보낸 적이
없으므로(항상 일반화) ai_cache·대화는 건드리지 않는다.
"""
from __future__ import annotations

import json
import sqlite3

from src import db_coach
from src.ai import ai_cache
from src.services.plan_adj_flag import sync_adj_flag

_GENERIC = "컨디션 신호"


def _scrub_signals(raw: str | None, name: str = "illness") -> tuple[str, bool]:
    try:
        items = json.loads(raw or "[]")
    except (ValueError, TypeError):
        return raw or "[]", False
    hit = False
    for it in items:
        if isinstance(it, dict) and it.get("signal") == name:
            it.update(signal="condition", value=_GENERIC, detail=None)
            hit = True
    return json.dumps(items, ensure_ascii=False), hit


def _scrub_reasons(raw: str | None) -> tuple[str, bool]:
    try:
        items = json.loads(raw or "[]")
    except (ValueError, TypeError):
        return raw or "[]", False
    hit = False
    for it in items:
        if isinstance(it, dict) and it.get("key") == "illness":
            it.clear()
            it.update(key="condition", text=_GENERIC)
            hit = True
    return json.dumps(items, ensure_ascii=False), hit


def _anonymize_adjustments(conn) -> set[int]:
    touched: set[int] = set()
    rows = conn.execute("SELECT id, workout_id, source, decision, signals_json, reasons_json FROM plan_adjustments"
                        " WHERE source='illness' OR signals_json LIKE '%illness%' OR reasons_json LIKE '%illness%'").fetchall()
    for rid, wid, source, decision, sj, rj in rows:
        sj2, h1 = _scrub_signals(sj)
        rj2, h2 = _scrub_reasons(rj)
        if source == "illness" and decision == "proposed":
            conn.execute("UPDATE plan_adjustments SET decision='reverted', decided_at=datetime('now'),"
                         " signals_json=?, reasons_json=?, source='readiness', updated_at=datetime('now') WHERE id=?",
                         (sj2, rj2, rid))
            touched.add(wid)
        elif h1 or h2 or source == "illness":
            conn.execute("UPDATE plan_adjustments SET signals_json=?, reasons_json=?,"
                         " source=CASE WHEN source='illness' THEN 'readiness' ELSE source END,"
                         " updated_at=datetime('now') WHERE id=?", (sj2, rj2, rid))
    return touched


def _injury_only(raw: str | None) -> bool:
    try:
        trig = [it.get("signal") for it in json.loads(raw or "[]") if isinstance(it, dict) and it.get("role") == "trigger"]
    except (ValueError, TypeError):
        return False
    return bool(trig) and set(trig) == {"injury"}


def _anonymize_injury(conn) -> set[int]:
    touched: set[int] = set()
    for rid, wid, decision, sj in conn.execute("SELECT id, workout_id, decision, signals_json FROM plan_adjustments"
                                               " WHERE signals_json LIKE '%\"injury\"%'").fetchall():
        sj2, _hit = _scrub_signals(sj, "injury")
        if decision == "proposed" and _injury_only(sj):
            conn.execute("UPDATE plan_adjustments SET decision='reverted', decided_at=datetime('now'), signals_json=?,"
                         " updated_at=datetime('now') WHERE id=?", (sj2, rid))
            touched.add(wid)
        else:
            conn.execute("UPDATE plan_adjustments SET signals_json=?, updated_at=datetime('now') WHERE id=?", (sj2, rid))
    return touched


def _delete_chat(conn, thread_ids, suffix: str = "") -> int:
    """고른 스레드와 thread_id 없는 메시지를 지우고 빈 스레드를 정리한다. suffix 는 running.db 에 남긴 옛 표."""
    messages, threads = f"chat_messages{suffix}", f"chat_threads{suffix}"
    n = 0
    ids = sorted({int(t) for t in thread_ids})
    if ids:
        ph = ",".join("?" * len(ids))
        n += conn.execute(f"DELETE FROM {messages} WHERE thread_id IN ({ph})", ids).rowcount
    n += conn.execute(f"DELETE FROM {messages} WHERE thread_id IS NULL").rowcount
    conn.execute(f"DELETE FROM {threads} WHERE id NOT IN (SELECT DISTINCT thread_id FROM {messages}"
                 " WHERE thread_id IS NOT NULL)")
    return n


def _delete_chat_everywhere(conn, thread_ids) -> int:
    """coach.db 의 대화를 지워 바로 저장한다. running.db 에 남긴 옛 표에서도 지운다(호출자의 트랜잭션).

    부르기 전에 running.db 에 쓰기를 해 둔다 — 그 잠금을 잡지 못하는 상황이면 대화도 지우기 전에 실패한다.
    """
    if conn.execute("SELECT 1 FROM main.sqlite_master WHERE type='table' AND name=?",
                    (f"chat_messages{db_coach.LEGACY_SUFFIX}",)).fetchone():
        _delete_chat(conn, thread_ids, db_coach.LEGACY_SUFFIX)
    path = db_coach.databases(conn).get("main")
    if not path:   # 메모리 DB(테스트) — 붙은 coach 에서 함께 지운다
        return _delete_chat(db_coach.attach(conn), thread_ids)
    coach = db_coach.connect(path)
    try:
        coach.execute("BEGIN IMMEDIATE")
        n = _delete_chat(coach, thread_ids)
        coach.execute("COMMIT")
    finally:
        coach.close()   # commit 전에 실패하면 닫으면서 되돌린다
    return n


def delete_episode(conn: sqlite3.Connection, episode_id: int, *, chat_thread_ids=()) -> dict | None:
    """없으면 None. 질병·부상이면 연쇄 정리 후 요약 dict 반환."""
    row = conn.execute("SELECT kind FROM context_episodes WHERE id=?", (episode_id,)).fetchone()
    if row is None:
        return None
    kind = row[0]
    out = {"kind": kind, "chat_deleted": 0}
    conn.execute("DELETE FROM context_episodes WHERE id=?", (episode_id,))
    from src.services import milestone_hooks
    milestone_hooks.on_episode_removed(conn, episode_id)
    if kind == "illness":
        sync_adj_flag(conn, _anonymize_adjustments(conn))
        ai_cache.clear_all_no_commit(conn)
        out["chat_deleted"] = _delete_chat_everywhere(conn, chat_thread_ids)
    elif kind == "injury":
        sync_adj_flag(conn, _anonymize_injury(conn))
    return out
