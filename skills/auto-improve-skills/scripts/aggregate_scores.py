#!/usr/bin/env python3
"""Aggregate pass rates from grading.json files across iterations.

Usage:
    python aggregate_scores.py <workspace-path>

Reads history.json and all grading.json files in the workspace,
computes per-iteration and per-eval pass rates, and prints a summary table.
"""

import json
import sys
from pathlib import Path


def load_grading_files(iterations_dir: Path, version: str) -> list[dict]:
    """Load all grading.json files for a given version."""
    version_dir = iterations_dir / version
    if not version_dir.is_dir():
        return []

    gradings = []
    for eval_dir in sorted(version_dir.iterdir()):
        if not eval_dir.is_dir():
            continue
        grading_path = eval_dir / "grading.json"
        if grading_path.exists():
            try:
                data = json.loads(grading_path.read_text())
                data["_eval_dir"] = eval_dir.name
                gradings.append(data)
            except (json.JSONDecodeError, OSError):
                pass
    return gradings


def compute_aggregate(gradings: list[dict]) -> dict:
    """Compute aggregate pass rate across multiple grading results."""
    total_passed = 0
    total_expectations = 0

    for g in gradings:
        summary = g.get("summary", {})
        total_passed += summary.get("passed", 0)
        total_expectations += summary.get("total", 0)

    pass_rate = total_passed / total_expectations if total_expectations > 0 else 0.0
    return {
        "passed": total_passed,
        "total": total_expectations,
        "pass_rate": round(pass_rate, 4),
        "eval_count": len(gradings),
    }


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python aggregate_scores.py <workspace-path>", file=sys.stderr)
        sys.exit(1)

    workspace = Path(sys.argv[1]).resolve()
    history_path = workspace / "history.json"
    iterations_dir = workspace / "iterations"

    if not history_path.exists():
        print(f"Error: {history_path} not found", file=sys.stderr)
        sys.exit(1)

    history = json.loads(history_path.read_text())

    # Header
    print(f"\nSkill: {history.get('skill_name', 'unknown')}")
    print(f"Mode:  {history.get('grading_mode', 'autonomous')}")
    print(f"Best:  {history.get('current_best', '?')}")
    print()

    # Table header
    header = f"{'Version':<10} {'Train':>8} {'Test':>8} {'Pass/Total':>12} {'Result':>10}"
    print(header)
    print("-" * len(header))

    for iteration in history.get("iterations", []):
        version = iteration["version"]
        gradings = load_grading_files(iterations_dir, version)
        agg = compute_aggregate(gradings)

        train_rate = iteration.get("train_pass_rate")
        test_rate = iteration.get("test_pass_rate")
        train_str = f"{train_rate:.0%}" if train_rate is not None else "-"
        test_str = f"{test_rate:.0%}" if test_rate is not None else "-"
        pass_total = f"{agg['passed']}/{agg['total']}"
        result = iteration.get("grading_result", "?")
        marker = " *" if iteration.get("is_current_best") else ""

        print(f"{version:<10} {train_str:>8} {test_str:>8} {pass_total:>12} {result:>10}{marker}")

    print()

    # Per-eval breakdown for the best version
    best = history.get("current_best")
    if best:
        print(f"Per-eval breakdown for {best}:")
        print()
        gradings = load_grading_files(iterations_dir, best)
        for g in gradings:
            eval_name = g.get("_eval_dir", "?")
            summary = g.get("summary", {})
            rate = summary.get("pass_rate", 0)
            passed = summary.get("passed", 0)
            total = summary.get("total", 0)
            print(f"  {eval_name:<20} {passed}/{total} ({rate:.0%})")

            # Show failures
            for exp in g.get("expectations", []):
                if not exp.get("passed"):
                    text = exp.get("text", "?")[:60]
                    print(f"    FAIL: {text}")

    # Output JSON summary
    summary_path = workspace / "aggregate_summary.json"
    summary_data = {
        "skill_name": history.get("skill_name"),
        "grading_mode": history.get("grading_mode"),
        "current_best": history.get("current_best"),
        "iterations": [],
    }
    for iteration in history.get("iterations", []):
        version = iteration["version"]
        gradings = load_grading_files(iterations_dir, version)
        agg = compute_aggregate(gradings)
        summary_data["iterations"].append({
            "version": version,
            "train_pass_rate": iteration.get("train_pass_rate"),
            "test_pass_rate": iteration.get("test_pass_rate"),
            "grading_result": iteration.get("grading_result"),
            "is_current_best": iteration.get("is_current_best"),
            "aggregate": agg,
        })

    summary_path.write_text(json.dumps(summary_data, indent=2) + "\n")
    print(f"\nJSON summary written to: {summary_path}")


if __name__ == "__main__":
    main()
