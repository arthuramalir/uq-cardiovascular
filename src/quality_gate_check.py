from __future__ import annotations

import argparse
import json
from pathlib import Path


def _fmt_bool(x: bool) -> str:
    return "PASS" if x else "FAIL"


def evaluate(summary: dict) -> tuple[bool, str]:
    qg = summary.get("quality_gates", {})
    if not qg:
        lines = [
            "OVERALL: NOT_AVAILABLE",
            "quality_gates section not found in summary (legacy or pre-hardening run).",
        ]
        return False, "\n".join(lines)

    overall = bool(qg.get("overall_pass", False))

    checks = qg.get("checks", {})
    observed = qg.get("observed", {})

    lines = []
    lines.append(f"OVERALL: {_fmt_bool(overall)}")
    lines.append(
        "checks: "
        f"cov={_fmt_bool(bool(checks.get('cov_pass', False)))}, "
        f"acceptance={_fmt_bool(bool(checks.get('acceptance_pass', False)))}, "
        f"intermediate_mc={_fmt_bool(bool(checks.get('intermediate_mc_pass', False)))}"
    )
    lines.append(
        "observed: "
        f"pf_cov={observed.get('pf_cov')}, "
        f"acc_min={observed.get('acceptance_rate_min')}, "
        f"acc_max={observed.get('acceptance_rate_max')}, "
        f"mc_failures={observed.get('intermediate_mc_failures')}"
    )

    return overall, "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate quality gates from validation summary")
    parser.add_argument(
        "--summary",
        default="outputs/rare_event_validation/validation_summary.json",
        help="Path to validation_summary.json",
    )
    parser.add_argument(
        "--fail-on-no-go",
        action="store_true",
        help="Exit with non-zero code if quality gates fail",
    )
    args = parser.parse_args()

    p = Path(args.summary)
    if not p.exists():
        raise FileNotFoundError(f"Summary file not found: {p}")

    with p.open("r", encoding="utf-8") as fp:
        summary = json.load(fp)

    ok, text = evaluate(summary)
    print(text)

    if args.fail_on_no_go and not ok:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
