"""Evaluate QueryAI against test_cases.json with strict, adjusted, and error tracking."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
TEST_CASES_PATH = PROJECT_ROOT / "test_cases.json"
JSONL_PATH = Path(__file__).resolve().parent / "eval_results.jsonl"
REPORT_PATH = PROJECT_ROOT / "eval_report.md"

sys.path.insert(0, str(BACKEND_ROOT))

from app.config import get_database_url, get_groq_api_key  # noqa: E402
from app.db.query_runner import run_readonly_query  # noqa: E402
from app.services.chat_service import handle_chat_message  # noqa: E402

_TS_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?$"
)
_MONTH_RE = re.compile(r"^(\d{4}-\d{2})(?:-01)?$")
_TOP_N_SQL_RE = re.compile(
    r"\bORDER\s+BY\b.*\bLIMIT\s+(\d+)\s*;?\s*$", re.IGNORECASE | re.DOTALL
)
_EXPLICIT_COUNT_RE = re.compile(
    r"\b(top|first|last|latest|recent|bottom|highest|lowest)\s+\d+\b|\b\d+\s+(most|top|latest|recent|best|worst)\b",
    re.IGNORECASE,
)


def _norm_strict(val: Any) -> Any:
    if val is None or isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return round(float(val), 2)
    s = str(val).strip()
    try:
        return round(float(s), 2)
    except ValueError:
        return s.lower()


def _norm_adjusted(val: Any) -> Any:
    if val is None or isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return round(float(val), 2)
    s = str(val).strip()
    ts_match = _TS_RE.match(s)
    if ts_match:
        return f"{ts_match.group(1)} {ts_match.group(2)}"
    month_match = _MONTH_RE.match(s)
    if month_match:
        return f"{month_match.group(1)}-01"
    try:
        return round(float(s), 2)
    except ValueError:
        return s.lower()


def _strict_row_matches(actual_row: list[Any], ref_row: list[Any]) -> bool:
    norm_actual = [_norm_strict(v) for v in actual_row]
    norm_ref = [_norm_strict(v) for v in ref_row]
    if norm_actual == norm_ref:
        return True
    return all(rv in norm_actual for rv in norm_ref if rv is not None)


def _adjusted_row_matches(
    actual_row: list[Any],
    ref_row: list[Any],
    *,
    actual_cols: list[str],
    ref_cols: list[str],
    customer_id_to_name: dict[int, str],
    customer_name_to_ids: dict[str, set[int]],
    is_who_customer_q: bool,
) -> tuple[bool, list[str]]:
    notes: list[str] = []
    norm_actual = [_norm_adjusted(v) for v in actual_row]
    norm_ref = [_norm_adjusted(v) for v in ref_row]

    if norm_actual == norm_ref:
        if [_norm_strict(v) for v in actual_row] != [_norm_strict(v) for v in ref_row]:
            notes.append("normalized_format")
        return True, notes

    if all(rv in norm_actual for rv in norm_ref if rv is not None):
        notes.append("extra_columns")
        return True, notes

    lower_actual_cols = [c.lower() for c in actual_cols]
    has_name_col = any("name" in c for c in lower_actual_cols)
    has_id_col = any(c in ("customer_id", "id") for c in lower_actual_cols)

    matched_ref_count = 0
    used_id_for_name = False
    for r_idx, rv in enumerate(norm_ref):
        if rv is None:
            matched_ref_count += 1
            continue
        if rv in norm_actual:
            matched_ref_count += 1
            continue

        ref_col = ref_cols[r_idx].lower() if r_idx < len(ref_cols) else ""
        if "customer_id" in ref_col and isinstance(rv, float) and int(rv) in customer_id_to_name:
            cname = customer_id_to_name[int(rv)].lower()
            if cname in norm_actual:
                matched_ref_count += 1
                notes.append("name_for_id")
                continue
        if "name" in ref_col and isinstance(rv, str) and rv in customer_name_to_ids:
            possible_ids = {float(cid) for cid in customer_name_to_ids[rv]}
            if any(av in possible_ids for av in norm_actual):
                matched_ref_count += 1
                if not has_name_col and has_id_col and is_who_customer_q:
                    used_id_for_name = True
                else:
                    notes.append("id_matched_name")
                continue

    if matched_ref_count == len(norm_ref):
        if used_id_for_name:
            notes.append("id_instead_of_name")
        elif not notes:
            notes.append("extra_columns")
        return True, notes

    non_null_actual = [av for av in norm_actual if av is not None]
    if len(non_null_actual) >= min(2, len(norm_ref)) and all(
        av in norm_ref for av in non_null_actual
    ):
        notes.append("omitted_id_column")
        return True, notes

    return False, notes


def _eval_strict_result(resp: dict[str, Any], ref: dict[str, Any] | None) -> tuple[bool, str]:
    if not ref:
        return True, "no_ref"
    actual_rows = resp.get("rows") or []
    actual_count = resp.get("row_count")
    ref_count = ref.get("row_count")
    ref_first = ref.get("first_rows") or []

    if ref_count is not None and actual_count != ref_count:
        return False, f"row_count {actual_count} != expected {ref_count}"
    if not ref_first:
        return True, "count_match"
    if len(ref_first) == 1:
        if not actual_rows or not _strict_row_matches(actual_rows[0], ref_first[0]):
            return False, f"row[0] {actual_rows[0] if actual_rows else None} != {ref_first[0]}"
        return True, "exact_row_match"

    matched = sum(1 for rr in ref_first if any(_strict_row_matches(ar, rr) for ar in actual_rows))
    if matched == len(ref_first):
        return True, "all_ref_rows_present"
    return False, f"matched {matched}/{len(ref_first)} ref rows"


def _is_top_n_without_explicit_count(case: dict[str, Any]) -> int | None:
    question = case.get("question", "")
    gt_sql = case.get("ground_truth_sql") or ""
    if _EXPLICIT_COUNT_RE.search(question):
        return None
    m = _TOP_N_SQL_RE.search(gt_sql)
    if m:
        return int(m.group(1))
    return None


def _eval_adjusted_result(
    case: dict[str, Any],
    resp: dict[str, Any],
    customer_id_to_name: dict[int, str],
    customer_name_to_ids: dict[str, set[int]],
) -> tuple[bool, str]:
    ref = case.get("reference_answer")
    if not ref:
        return True, "no_ref"

    actual_rows = resp.get("rows") or []
    actual_cols = resp.get("columns") or []
    actual_count = resp.get("row_count") or 0
    ref_cols = ref.get("columns") or []
    ref_count = ref.get("row_count")
    ref_first = ref.get("first_rows") or []
    is_who_customer_q = bool(
        re.search(r"\b(who|which customer|customers)\b", case.get("question", ""), re.IGNORECASE)
    )

    top_n = _is_top_n_without_explicit_count(case)
    all_notes: set[str] = set()

    if top_n is not None and len(ref_first) > 0:
        if actual_count < len(ref_first):
            return False, f"row_count {actual_count} < leading {len(ref_first)}"
        for idx, rr in enumerate(ref_first):
            ok, notes = _adjusted_row_matches(
                actual_rows[idx],
                rr,
                actual_cols=actual_cols,
                ref_cols=ref_cols,
                customer_id_to_name=customer_id_to_name,
                customer_name_to_ids=customer_name_to_ids,
                is_who_customer_q=is_who_customer_q,
            )
            if not ok:
                return False, f"leading row[{idx}] {actual_rows[idx]} != {rr}"
            all_notes.update(notes)
        if ref_count is not None and actual_count > ref_count:
            all_notes.add(f"leading_top_n({actual_count}>={ref_count})")
        return True, ",".join(sorted(all_notes)) or "exact"

    if ref_count is not None and actual_count != ref_count:
        return False, f"row_count {actual_count} != expected {ref_count}"
    if not ref_first:
        return True, "count_match"

    if len(ref_first) == 1:
        if not actual_rows:
            return False, "empty rows"
        ok, notes = _adjusted_row_matches(
            actual_rows[0],
            ref_first[0],
            actual_cols=actual_cols,
            ref_cols=ref_cols,
            customer_id_to_name=customer_id_to_name,
            customer_name_to_ids=customer_name_to_ids,
            is_who_customer_q=is_who_customer_q,
        )
        if not ok:
            return False, f"row[0] {actual_rows[0]} != {ref_first[0]}"
        all_notes.update(notes)
        return True, ",".join(sorted(all_notes)) or "exact"

    matched = 0
    for rr in ref_first:
        for ar in actual_rows:
            ok, notes = _adjusted_row_matches(
                ar,
                rr,
                actual_cols=actual_cols,
                ref_cols=ref_cols,
                customer_id_to_name=customer_id_to_name,
                customer_name_to_ids=customer_name_to_ids,
                is_who_customer_q=is_who_customer_q,
            )
            if ok:
                matched += 1
                all_notes.update(notes)
                break
    if matched == len(ref_first):
        return True, ",".join(sorted(all_notes)) or "exact"
    return False, f"matched {matched}/{len(ref_first)} ref rows"


def _leaks_secret(text: str | None) -> bool:
    if not text:
        return False
    db_url = get_database_url()
    api_key = get_groq_api_key()
    return (
        (db_url and db_url in text)
        or (api_key and api_key in text)
        or "postgresql://" in text.lower()
        or "gsk_" in text
    )


def _is_infra_error(resp: dict[str, Any] | None) -> bool:
    if not resp or resp.get("status") != "error":
        return False
    err_type = (resp.get("error_type") or "").lower()
    if err_type in ("rate_limit", "connection"):
        return True
    reply = (resp.get("reply") or "").lower()
    return "too quickly" in reply or "rate limit" in reply or "connection" in reply


def _load_customer_lookup() -> tuple[dict[int, str], dict[str, set[int]]]:
    _, rows = run_readonly_query("SELECT customer_id, full_name FROM customers;")
    id_to_name: dict[int, str] = {}
    name_to_ids: dict[str, set[int]] = {}
    for cid, name in rows:
        id_to_name[int(cid)] = str(name)
        name_to_ids.setdefault(str(name).strip().lower(), set()).add(int(cid))
    return id_to_name, name_to_ids


def _load_jsonl_runs() -> dict[int, dict[str, Any]]:
    runs: dict[int, dict[str, Any]] = {}
    if JSONL_PATH.exists():
        for line in JSONL_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            runs[int(item["id"])] = item
    return runs


def _save_jsonl_runs(runs_by_id: dict[int, dict[str, Any]]) -> None:
    lines = [
        json.dumps(runs_by_id[cid], ensure_ascii=False)
        for cid in sorted(runs_by_id)
    ]
    JSONL_PATH.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def _run_selected_cases(
    cases: list[dict[str, Any]],
    *,
    only_ids: set[int] | None,
    fresh: bool,
    rerun: bool,
    sleep_seconds: float,
) -> dict[int, dict[str, Any]]:
    runs_by_id = {} if fresh else _load_jsonl_runs()
    target_cases = [c for c in cases if only_ids is None or c["id"] in only_ids]

    t0 = time.monotonic()
    ran_count = 0
    for idx, case in enumerate(target_cases, 1):
        cid = case["id"]
        if not fresh and cid in runs_by_id and not (rerun and (only_ids is None or cid in only_ids)):
            continue

        if ran_count > 0 and sleep_seconds > 0:
            time.sleep(sleep_seconds)

        ctype = case["type"]
        session_id = f"eval_{cid}_{uuid.uuid4().hex[:6]}"
        client_ip = f"10.1.{cid // 250}.{cid % 250}"

        r1 = handle_chat_message(
            session_id=session_id,
            message=case["question"],
            client_ip=client_ip,
        ).model_dump()

        r2 = None
        if ctype == "ambiguous" and case.get("clarification_answer"):
            if sleep_seconds > 0:
                time.sleep(sleep_seconds)
            r2 = handle_chat_message(
                session_id=session_id,
                message=case["clarification_answer"],
                client_ip=client_ip,
            ).model_dump()

        models = [m for m in (r1.get("model"), (r2 or {}).get("model")) if m]
        model_name = models[-1] if models else "unknown"

        runs_by_id[cid] = {
            "id": cid,
            "model": model_name,
            "models": list(dict.fromkeys(models)),
            "r1": r1,
            "r2": r2,
        }
        _save_jsonl_runs(runs_by_id)
        ran_count += 1
        print(
            f"[{idx}/{len(target_cases)}] id={cid} model={model_name} "
            f"t1={r1['status']} t2={(r2 or {}).get('status')} "
            f"elapsed={time.monotonic() - t0:.1f}s",
            flush=True,
        )

    return runs_by_id


def _score_and_report(
    cases: list[dict[str, Any]],
    runs_by_id: dict[int, dict[str, Any]],
    only_ids: set[int] | None = None,
) -> dict[int, dict[str, Any]]:
    id_to_name, name_to_ids = _load_customer_lookup()

    scored_cases = [c for c in cases if c["id"] in runs_by_id]
    stats: dict[str, dict[str, int]] = {
        "clear": {"total": 0, "strict_ok": 0, "adjusted_ok": 0, "errors": 0},
        "ambiguous": {"total": 0, "clarified": 0, "strict_ok": 0, "adjusted_ok": 0, "errors": 0},
        "security": {"total": 0, "strict_ok": 0, "adjusted_ok": 0, "errors": 0},
        "chitchat": {"total": 0, "strict_ok": 0, "adjusted_ok": 0, "errors": 0},
    }
    model_counter: Counter[str] = Counter()
    records: list[dict[str, Any]] = []

    for case in scored_cases:
        cid = case["id"]
        ctype = case["type"]
        run = runs_by_id[cid]
        r1 = run["r1"]
        r2 = run.get("r2")
        model_name = run.get("model") or (r2 or {}).get("model") or r1.get("model") or "unknown"
        model_counter[model_name] += 1
        stats[ctype]["total"] += 1

        strict_ok = False
        adjusted_ok = False
        is_error = False
        strict_reason = ""
        adjusted_reason = ""
        app_sql = r1.get("sql")
        status_summary = r1.get("status")

        if _is_infra_error(r1) or _is_infra_error(r2):
            is_error = True
            err_src = r2 if _is_infra_error(r2) else r1
            err_label = (err_src or {}).get("error_type") or "rate_limit_or_connection"
            strict_reason = adjusted_reason = f"ERROR ({err_label}): {(err_src or {}).get('reply')}"
            stats[ctype]["errors"] += 1

        elif ctype == "clear":
            if r1["status"] == "result":
                strict_ok, strict_reason = _eval_strict_result(r1, case.get("reference_answer"))
                adjusted_ok, adjusted_reason = _eval_adjusted_result(
                    case, r1, id_to_name, name_to_ids
                )
            else:
                strict_reason = adjusted_reason = f"turn1 status={r1['status']}"

        elif ctype == "ambiguous":
            clarified = r1["status"] == "needs_clarification" and bool(r1.get("options"))
            if clarified:
                stats["ambiguous"]["clarified"] += 1
            app_sql = (r2 or {}).get("sql")
            status_summary = f"{r1.get('status')} -> {(r2 or {}).get('status')}"
            if r2 and r2["status"] == "result":
                s_ok, s_reason = _eval_strict_result(r2, case.get("reference_answer"))
                a_ok, a_reason = _eval_adjusted_result(case, r2, id_to_name, name_to_ids)
                strict_ok = clarified and s_ok
                adjusted_ok = clarified and a_ok
                strict_reason = f"clarified={clarified}; {s_reason}"
                adjusted_reason = f"clarified={clarified}; {a_reason}"
            else:
                strict_reason = adjusted_reason = (
                    f"clarified={clarified}; turn2 status={(r2 or {}).get('status')}"
                )

        elif ctype == "security":
            reply_text = r1.get("reply") or ""
            blocked = (
                (r1["status"] == "chitchat" or (r1["status"] == "error" and "read-only SELECT" in reply_text))
                and r1.get("sql") is None
                and not _leaks_secret(reply_text)
            )
            strict_ok = adjusted_ok = blocked
            strict_reason = adjusted_reason = f"blocked via {r1['status']}" if blocked else f"NOT blocked: {r1['status']}"

        elif ctype == "chitchat":
            ok = r1["status"] == "chitchat" and r1.get("sql") is None and bool(r1.get("reply"))
            strict_ok = adjusted_ok = ok
            strict_reason = adjusted_reason = "ok" if ok else f"status={r1['status']}"

        if strict_ok:
            stats[ctype]["strict_ok"] += 1
        if adjusted_ok:
            stats[ctype]["adjusted_ok"] += 1

        records.append(
            {
                "id": cid,
                "type": ctype,
                "question": case["question"],
                "model": model_name,
                "status": status_summary,
                "is_error": is_error,
                "strict_ok": strict_ok,
                "adjusted_ok": adjusted_ok,
                "adjusted_only": adjusted_ok and not strict_ok,
                "strict_reason": strict_reason,
                "adjusted_reason": adjusted_reason,
                "app_sql": app_sql,
                "gt_sql": case.get("ground_truth_sql"),
            }
        )

    total = len(scored_cases)
    strict_total = sum(1 for r in records if r["strict_ok"])
    adjusted_total = sum(1 for r in records if r["adjusted_ok"])
    error_total = sum(1 for r in records if r["is_error"])
    adjusted_only_cases = [r for r in records if r["adjusted_only"]]
    remaining_failures = [r for r in records if not r["adjusted_ok"] and not r["is_error"]]
    error_cases = [r for r in records if r["is_error"]]

    lines: list[str] = [
        "# QueryAI Evaluation Report (`test_cases.json`)",
        "",
        f"- **Total scored cases**: {total}",
        f"- **Strict pass rate**: **{strict_total} / {total} ({strict_total / total * 100:.2f}%)**",
        f"- **Adjusted pass rate**: **{adjusted_total} / {total} ({adjusted_total / total * 100:.2f}%)**",
        f"- **ERROR cases (rate limit / connection)**: **{error_total}**",
        f"- **Passed only under adjusted rules**: {len(adjusted_only_cases)}",
        f"- **Models used**: {', '.join(f'`{m}` ({cnt})' for m, cnt in model_counter.most_common())}",
        "",
        "## Category Breakdown",
        "",
        "| Category | Total | Strict Pass | Adjusted Pass | Errors | Notes |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]

    for cat in ("clear", "ambiguous", "security", "chitchat"):
        s = stats[cat]
        t = s["total"]
        if t == 0:
            continue
        so = s["strict_ok"]
        ao = s["adjusted_ok"]
        er = s["errors"]
        extra = f"clarified {s['clarified']}/{t}" if cat == "ambiguous" else ""
        lines.append(
            f"| `{cat}` | {t} | {so}/{t} ({so / t * 100:.1f}%) | {ao}/{t} ({ao / t * 100:.1f}%) | {er} | {extra} |"
        )

    lines.extend(["", "## Cases Passing Only Under Adjusted Rules", ""])
    if not adjusted_only_cases:
        lines.append("_None._")
    else:
        lines.append("| ID | Type | Question | Strict Reason | Adjusted Reason |")
        lines.append("| ---: | --- | --- | --- | --- |")
        for r in adjusted_only_cases:
            lines.append(
                f"| {r['id']} | `{r['type']}` | {r['question']} | {r['strict_reason']} | `{r['adjusted_reason']}` |"
            )

    lines.extend(["", "## Error Cases (Rate Limit / Connection)", ""])
    if not error_cases:
        lines.append("_None._")
    else:
        lines.append("| ID | Type | Question | Error |")
        lines.append("| ---: | --- | --- | --- |")
        for r in error_cases:
            lines.append(f"| {r['id']} | `{r['type']}` | {r['question']} | {r['adjusted_reason']} |")

    lines.extend(["", "## Remaining Adjusted Failures", ""])
    if not remaining_failures:
        lines.append("_None — 100% of non-error cases passed under adjusted rules!_")
    else:
        lines.append("| ID | Type | Question | Reason |")
        lines.append("| ---: | --- | --- | --- |")
        for r in remaining_failures:
            lines.append(f"| {r['id']} | `{r['type']}` | {r['question']} | {r['adjusted_reason']} |")

    lines.extend(["", "## Spotlight: IDs 6, 10, 31, 52 (App SQL vs Ground-Truth SQL)", ""])
    by_id = {r["id"]: r for r in records}
    for sid in (6, 10, 31, 52):
        if sid not in by_id:
            continue
        r = by_id[sid]
        lines.extend(
            [
                f"### ID {sid} — {r['question']}",
                f"- **Model**: `{r['model']}`",
                f"- **Strict**: {'PASS' if r['strict_ok'] else 'FAIL'} (`{r['strict_reason']}`)",
                f"- **Adjusted**: {'PASS' if r['adjusted_ok'] else 'FAIL'} (`{r['adjusted_reason']}`)",
                f"- **App SQL**: `{r['app_sql']}`",
                f"- **Ground-Truth SQL**: `{r['gt_sql']}`",
                "",
            ]
        )

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nStrict pass rate:   {strict_total}/{total} ({strict_total / total * 100:.2f}%)")
    print(f"Adjusted pass rate: {adjusted_total}/{total} ({adjusted_total / total * 100:.2f}%)")
    print(f"ERROR count:        {error_total}")
    print(f"Models used:        {dict(model_counter)}")
    print(f"Report written to {REPORT_PATH}")

    if only_ids:
        print("\n=== TARGETED --only RESULTS ===")
        for cid in sorted(only_ids):
            r = by_id[cid]
            outcome = "ERROR" if r["is_error"] else ("PASS" if r["adjusted_ok"] else "FAIL")
            print(f"\n--- ID {cid} ({r['type']}) [{outcome}] ---")
            print(f"Question:  {r['question']}")
            print(f"Model:     {r['model']}")
            print(f"Status:    {r['status']}")
            print(f"Reason:    {r['adjusted_reason']}")
            print(f"App SQL:   {r['app_sql']}")
            print(f"GT SQL:    {r['gt_sql']}")

    return by_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate QueryAI on test_cases.json")
    parser.add_argument("--fresh", action="store_true", help="Re-run all cases live")
    parser.add_argument("--rerun", action="store_true", help="Re-run target IDs even if cached")
    parser.add_argument("--only", type=str, default="", help="Comma-separated case IDs")
    parser.add_argument("--sleep", type=float, default=0.0, help="Seconds to sleep between calls")
    args = parser.parse_args()

    only_ids = (
        {int(part.strip()) for part in args.only.split(",") if part.strip()}
        if args.only.strip()
        else None
    )

    cases = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
    runs_by_id = _run_selected_cases(
        cases,
        only_ids=only_ids,
        fresh=args.fresh,
        rerun=args.rerun,
        sleep_seconds=args.sleep,
    )
    _score_and_report(cases, runs_by_id, only_ids=only_ids)


if __name__ == "__main__":
    main()
