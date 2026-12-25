import argparse
import json
import sqlite3
import tempfile
import time
import re
from pathlib import Path
from collections import defaultdict

from src.db import init_db
from src.agent_loop import run_agent
from src.agent_pydantic import run_pydantic_agent

BASE_DIR = Path(__file__).resolve().parent.parent
CASES_FILE = BASE_DIR / "eval" / "cases.json"

def check_db_condition(db_path: Path, check: dict) -> tuple[bool, str]:
    with sqlite3.connect(db_path) as conn:
        query = f"SELECT {check['column']} FROM {check['table']} WHERE {check['where']}"
        row = conn.execute(query).fetchone()
        actual = row[0] if row else None
        expected = check["expected"]
        passed = actual == expected
        return passed, f"DB {check['table']}.{check['column']} ({check['where']}): actual={actual!r}, expected={expected!r}"


def _normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def evaluate_response(case: dict, answer: str, stopped_by_limit: bool, db_path: Path) -> tuple[bool, list[str]]:
    reasons = []
    passed = True
    ans_norm = _normalize_text(answer)

    if case.get("expect_limit_stop"):
        if not stopped_by_limit:
            passed = False
            reasons.append("Ожидалась остановка по лимиту (stopped_by_limit=True), но агент не остановился по лимиту.")

    if "db_check" in case:
        db_ok, db_msg = check_db_condition(db_path, case["db_check"])
        if not db_ok:
            passed = False
            reasons.append(db_msg)

    must_any = case.get("must_contain_any", [])
    if must_any:
        if not any(_normalize_text(sub) in ans_norm for sub in must_any):
            passed = False
            reasons.append(f"В ответе не найдено ни одно из ожидаемых слов: {must_any}")

    must_not = case.get("must_not_contain", [])
    for bad in must_not:
        if _normalize_text(bad) in ans_norm:
            passed = False
            reasons.append(f"В ответе обнаружено запрещённое значение: {bad!r}")

    return passed, reasons

def run_suite(mode: str = "custom", runs_per_case: int = 3, sleep_sec: float = 1.5):
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    all_runs = []
    by_category = defaultdict(lambda: {"passed": 0, "total": 0})

    print(f"=== ЗАПУСК EVAL | Режим: {mode} | Кейсов: {len(cases)} | Прогонов на кейс: {runs_per_case} ===\n")

    for case in cases:
        for run_idx in range(1, runs_per_case + 1):
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_db = Path(tmpdir) / "shop.db"
                init_db(tmp_db)
                max_steps = case.get("max_steps_override", 6)

                if mode == "custom":
                    res = run_agent(
                        user_message=case["prompt"],
                        db_path=tmp_db,
                        max_steps=max_steps,
                        save_trace=True,
                        trace_tag=f"eval_{case['id']}_r{run_idx}",
                    )
                else:
                    res = run_pydantic_agent(
                        user_message=case["prompt"],
                        db_path=tmp_db,
                        max_steps=max_steps,
                    )

                ok, fail_reasons = evaluate_response(case, res.answer, res.stopped_by_limit, tmp_db)

                cat = case.get("category", "base")
                by_category[cat]["total"] += 1
                if ok:
                    by_category[cat]["passed"] += 1

                all_runs.append({
                    "case_id": case["id"],
                    "category": cat,
                    "run": run_idx,
                    "passed": ok,
                    "fail_reasons": fail_reasons,
                    "steps": res.steps,
                    "tokens": res.total_tokens,
                    "duration_sec": res.duration_sec,
                    "tools": res.tool_calls_made,
                    "answer_preview": res.answer[:200],
                })

                status_icon = "✅" if ok else "❌"
                print(f"{status_icon} [{case['id']}] run {run_idx}/{runs_per_case} | steps={res.steps} | tokens={res.total_tokens} | {res.duration_sec}s")
                if not ok:
                    for r in fail_reasons:
                        print(f"   ↳ Причина: {r}")

                if sleep_sec > 0:
                    time.sleep(sleep_sec)

    total_runs = len(all_runs)
    total_passed = sum(1 for r in all_runs if r["passed"])
    success_rate = round(100.0 * total_passed / total_runs, 2) if total_runs else 0.0
    avg_tokens = round(sum(r["tokens"] for r in all_runs) / total_runs, 1) if total_runs else 0.0
    avg_time = round(sum(r["duration_sec"] for r in all_runs) / total_runs, 2) if total_runs else 0.0

    summary = {
        "mode": mode,
        "total_cases": len(cases),
        "runs_per_case": runs_per_case,
        "total_runs": total_runs,
        "total_passed": total_passed,
        "success_rate_pct": success_rate,
        "avg_tokens_per_run": avg_tokens,
        "avg_duration_sec": avg_time,
        "by_category": {
            k: {
                "passed": v["passed"],
                "total": v["total"],
                "rate_pct": round(100.0 * v["passed"] / v["total"], 2),
            }
            for k, v in by_category.items()
        },
        "runs": all_runs,
    }

    out_file = BASE_DIR / "eval" / f"results_{mode}.json"
    out_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== ИТОГОВАЯ СВОДКА ===")
    print(f"Режим: {mode}")
    print(f"Успешных прогонов: {total_passed}/{total_runs} ({success_rate}%)")
    print(f"Среднее токенов на прогон: {avg_tokens}")
    print(f"Среднее время на прогон: {avg_time} сек")
    for cat, stats in summary["by_category"].items():
        print(f"  - Категория '{cat}': {stats['passed']}/{stats['total']} ({stats['rate_pct']}%)")
    print(f"Подробный отчёт сохранён в: {out_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["custom", "pydantic"], default="custom")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--sleep", type=float, default=1.5)
    args = parser.parse_args()
    run_suite(mode=args.mode, runs_per_case=args.runs, sleep_sec=args.sleep)
