#!/usr/bin/env python3
"""Score harness metrics with the repository rubric.

Scores are a trend signal, not a KPI. The deterministic grade anchors live in
``docs/agents/harness-audit.md``; numeric thresholds live only in
``rubric.json``. Model judgment may explain a grade but never edits it.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

DIMENSIONS = (
    "instructions",
    "state",
    "verification",
    "scope",
    "lifecycle",
    "code_entropy",
    "docs_entropy",
    "test_entropy",
    "doc_code",
    "instruction_navigation",
)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"[FAIL] cannot read {path}: {exc}")


def clamp(value: int) -> int:
    return max(0, min(4, value))


def grades(metrics: dict, rubric: dict) -> dict[str, int]:
    t = rubric["thresholds"]
    ins = metrics.get("instructions", {})
    code = metrics.get("code", {})
    docs = metrics.get("docs", {})
    tests = metrics.get("tests", {})
    dc = metrics.get("doc_code", {})
    ver = metrics.get("verification", {})

    root = ins.get("root_agents", {})
    index = ins.get("docs_index", {})
    modules = ins.get("module_agents", {})
    links = ins.get("router_links", {})
    budgets_ok = root.get("budget_ok") and index.get("budget_ok")
    module_ok = not modules.get("missing") and not modules.get("over_budget")
    registry_ok = ins.get("skills", {}).get("registry_rows", 0) >= ins.get("skills", {}).get(
        "count", 0
    )

    instruction_nav = 1
    if root and index and not links.get("missing"):
        instruction_nav = 2
    if instruction_nav == 2 and module_ok and budgets_ok and registry_ok:
        instruction_nav = 3
    if instruction_nav == 3 and ins.get("release_route") and ins.get("external_tool_manifest"):
        instruction_nav = 4

    # The subsystem dimensions are a stable summary of the same evidence;
    # instructions and instruction_navigation intentionally share the route
    # evidence but differ on release/external-tool coverage.
    instructions = instruction_nav

    state = 2 if (docs.get("specs") or docs.get("conflicts")) else 1
    if state and docs.get("archive_manifest_entries", 0) > 0:
        state = 3
    if state == 3 and not docs.get("conflicts", {}).get("expired") and dc.get("manual_probes") is not None:
        state = 3

    verification = 0
    if docs.get("checker", {}).get("available") and ver.get("static_pass"):
        verification = 2
    if verification == 2 and ver.get("pre_commit_runs_lint") and ver.get("test_tools_pass"):
        verification = 3
    if verification == 3 and tests.get("ci_workflows") and code.get("warnings_as_errors"):
        verification = 4

    scope = 1 if ver.get("static_pass") else 0
    if scope == 1 and not code.get("banned_imports") and not dc.get("banned_imports"):
        scope = 2
    # Full boundary coverage (Features cross-feature, Services→Feature VM,
    # DesignSystem business state) is not automated yet; do not award 3.
    scope = clamp(scope)

    lifecycle = 2 if docs.get("specs") else 1
    if lifecycle and docs.get("archive_manifest_entries", 0) > 0:
        lifecycle = 3
    if lifecycle == 3 and not docs.get("conflicts", {}).get("expired") and dc.get("manual_probes") == []:
        lifecycle = 4

    code_score = 0
    if any(code.get("lint", {}).values()):
        code_score = 2
    if code_score == 2 and not code.get("over_max_lines") and not code.get("banned_imports"):
        code_score = 3
    if code_score == 3 and code.get("warnings_as_errors") and code.get("todo_fixme") == 0:
        code_score = 4

    docs_score = 0
    if docs.get("checker", {}).get("available"):
        docs_score = 2
    if (
        docs_score == 2
        and docs.get("checker", {}).get("total") == 0
        and not docs.get("research", {}).get("missing_header_fields")
        and not docs.get("specs", {}).get("over_budget")
    ):
        docs_score = 3
    if docs_score == 3 and not docs.get("absolute_paths") and not docs.get("conflicts", {}).get("expired"):
        docs_score = 4

    test_score = 1
    if tests.get("wrappers"):
        test_score = 2
    if test_score == 2 and tests.get("ci_workflows") and tests.get("coverage_enabled"):
        test_score = 3
    if (
        test_score == 3
        and tests.get("test_to_prod_loc", 0) >= t["min_test_to_prod_loc"]
        and not [item for item in tests.get("largest", []) if item["lines"] > t["max_test_file_lines"]]
    ):
        test_score = 4

    doc_code_score = 1 if docs.get("checker", {}).get("available") else 0
    if doc_code_score and docs.get("checker", {}).get("total") == 0:
        doc_code_score = 2
    if doc_code_score == 2 and dc.get("conflicts_open") is not None:
        doc_code_score = 3
    if doc_code_score == 3 and not dc.get("conflicts_expired") and dc.get("manual_probes"):
        doc_code_score = 4

    return {
        "instructions": clamp(instructions),
        "state": clamp(state),
        "verification": clamp(verification),
        "scope": clamp(scope),
        "lifecycle": clamp(lifecycle),
        "code_entropy": clamp(code_score),
        "docs_entropy": clamp(docs_score),
        "test_entropy": clamp(test_score),
        "doc_code": clamp(doc_code_score),
        "instruction_navigation": clamp(instruction_nav),
    }


def red_lines(metrics: dict, rubric: dict) -> list[dict]:
    results = []
    for item in rubric.get("red_lines", []):
        path = item["metric"].split(".")
        value = metrics
        for key in path:
            value = value.get(key) if isinstance(value, dict) else None
            if value is None:
                break
        ok = True
        if "max" in item:
            if isinstance(value, list):
                value = len(value)
            ok = isinstance(value, (int, float)) and value <= item["max"]
        elif "must_be" in item:
            ok = value == item["must_be"]
        results.append({"id": item["id"], "metric": item["metric"], "value": value, "ok": ok})
    return results


def scorecard(metrics: dict, rubric: dict) -> dict:
    return {
        "version": 1,
        "date": date.today().isoformat(),
        "repo": metrics.get("repo", {}),
        "grades": grades(metrics, rubric),
        "red_lines": red_lines(metrics, rubric),
    }


def render_report(metrics: dict, rubric: dict, baseline: dict | None) -> str:
    card = scorecard(metrics, rubric)
    repo = card["repo"]
    lines = [
        f"# Harness audit — {card['date']} @ {repo.get('short_sha', 'unknown')}",
        "",
        "> Status: snapshot",
        "> Class: snapshot",
        f"> Date: {card['date']}",
        f"> Provenance: mybuddy@{repo.get('sha', 'unknown')}",
        "> Question: What is the current harness health, entropy and instruction-navigation state?",
        "> Confidence: confirmed",
        "> Evidence: portable",
        "",
        "## 0. Conclusion",
        "",
        "Deterministic metrics and red lines are below. Model judgment (route-depth walk, semantic doc-code review, benefit/cost ordering) is not automated in this shadow run.",
        "",
        "## 1. Scorecard",
        "",
        "| Dimension | Grade |",
        "| --- | --- |",
    ]
    for key in DIMENSIONS:
        lines.append(f"| {key} | {card['grades'][key]} |")
    lines += ["", "## 2. Red lines", "", "| ID | Metric | Value | OK |", "| --- | --- | --- | --- |"]
    for item in card["red_lines"]:
        lines.append(f"| {item['id']} | {item['metric']} | {item['value']} | {'yes' if item['ok'] else 'NO'} |")
    lines += ["", "## 3. Deterministic metrics", "", "```json", json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True), "```"]
    if baseline:
        prev = grades(baseline, rubric)
        lines += ["", "## 4. Baseline diff", "", "| Dimension | Previous | Current | Change |", "| --- | --- | --- | --- |"]
        for key in DIMENSIONS:
            before = prev[key]
            after = card["grades"][key]
            change = "=" if before == after else ("up" if after > before else "down")
            lines.append(f"| {key} | {before} | {after} | {change} |")
    lines += [
        "",
        "## 5. Unverified",
        "",
        "- Six-task instruction walk and route-depth judgments.",
        "- Semantic doc-code review outside the checker probes.",
        "- Benefit/cost ordering and any Top-N remediation plan; those are hypotheses, not queue items.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score harness metrics with rubric.json")
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--rubric", type=Path, default=Path(__file__).resolve().parent / "rubric.json")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)

    metrics = read_json(args.metrics)
    rubric = read_json(args.rubric)
    baseline = read_json(args.baseline) if args.baseline else None

    if args.json:
        payload = scorecard(metrics, rubric)
        if baseline:
            payload["baseline"] = {"grades": grades(baseline, rubric)}
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        report = render_report(metrics, rubric, baseline)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(report, encoding="utf-8")
        else:
            print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
