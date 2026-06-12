"""Validate human review decisions for zero-coverage MISSING_KEY_CONCEPT rows."""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


REVIEW_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "human_review_zero_coverage_mkc"
OUTPUT_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "human_review_zero_coverage_mkc_validation"

PACKET_PATH = REVIEW_DIR / "human_review_packet.csv"
TEMPLATE_PATH = REVIEW_DIR / "human_review_decision_template.csv"

ALLOWED_HUMAN_DECISIONS = {
    "keep_MISSING_KEY_CONCEPT",
    "relabel_as_INCORRECT",
    "relabel_as_PARTIALLY_CORRECT",
    "improve_key_concepts_only",
    "add_alias_only",
    "leave_as_known_limitation",
    "mark_for_classifier_later",
}

ALLOWED_CONFIDENCE = {"high", "medium", "low"}
FORBIDDEN_BROAD_ALIASES = {
    "thing",
    "data",
    "value",
    "information",
    "process",
    "element",
    "stuff",
    "object",
    "system",
}

VALIDATION_FIELDNAMES = [
    "id",
    "human_decision",
    "reviewed_label",
    "approved_key_concepts",
    "approved_missing_concepts",
    "approved_aliases",
    "reviewer_notes",
    "confidence",
    "validation_status",
    "validation_issue",
    "safe_to_apply",
]

SUMMARY_FIELDNAMES = ["metric", "value"]
LABEL_PLAN_FIELDNAMES = ["id", "current_label", "approved_label", "confidence", "reviewer_notes", "safe_to_apply"]
METADATA_PLAN_FIELDNAMES = [
    "id",
    "current_key_concepts",
    "approved_key_concepts",
    "current_missing_concepts",
    "approved_missing_concepts",
    "confidence",
    "reviewer_notes",
    "safe_to_apply",
]
ALIAS_PLAN_FIELDNAMES = ["id", "concept", "approved_aliases", "confidence", "reviewer_notes", "risk_level", "safe_to_apply"]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _non_empty(value: str | None) -> bool:
    return bool(value and value.strip())


def _is_allowed_alias(alias: str) -> bool:
    alias_text = alias.strip().lower()
    if not alias_text:
        return False
    if alias_text in FORBIDDEN_BROAD_ALIASES:
        return False
    return True


def _parse_aliases(value: str) -> list[str]:
    return [part.strip() for part in value.split(";") if part.strip()]


def validate_row(row: dict[str, str]) -> dict[str, str]:
    human_decision = row.get("human_decision", "").strip()
    reviewed_label = row.get("reviewed_label", "").strip()
    approved_key_concepts = row.get("approved_key_concepts", "").strip()
    approved_missing_concepts = row.get("approved_missing_concepts", "").strip()
    approved_aliases = row.get("approved_aliases", "").strip()
    reviewer_notes = row.get("reviewer_notes", "").strip()
    confidence = row.get("confidence", "").strip()

    issues: list[str] = []
    if not _non_empty(human_decision):
        issues.append("missing human_decision")
    elif human_decision not in ALLOWED_HUMAN_DECISIONS:
        issues.append("invalid human_decision")

    if _non_empty(confidence) and confidence not in ALLOWED_CONFIDENCE:
        issues.append("invalid confidence")
    if not _non_empty(confidence):
        issues.append("missing confidence")

    if human_decision in {"relabel_as_INCORRECT", "relabel_as_PARTIALLY_CORRECT"} and not _non_empty(reviewed_label):
        issues.append("missing reviewed_label for relabel decision")
    if human_decision in {"improve_key_concepts_only", "keep_MISSING_KEY_CONCEPT"} and _non_empty(approved_key_concepts) is False and human_decision == "improve_key_concepts_only":
        issues.append("missing approved_key_concepts")
    if human_decision == "improve_key_concepts_only" and not _non_empty(approved_missing_concepts):
        issues.append("missing approved_missing_concepts")
    if human_decision == "add_alias_only" and not _non_empty(approved_aliases):
        issues.append("missing approved_aliases")
    if human_decision == "add_alias_only":
        aliases = _parse_aliases(approved_aliases)
        if any(not _is_allowed_alias(alias) for alias in aliases):
            issues.append("alias too broad")
    if human_decision == "keep_MISSING_KEY_CONCEPT" and not any(
        _non_empty(value)
        for value in (reviewed_label, approved_key_concepts, approved_missing_concepts, approved_aliases)
    ):
        issues.append("no approved changes supplied")
    if confidence == "low":
        issues.append("low confidence")
    if not _non_empty(reviewer_notes):
        issues.append("unclear reviewer notes")

    if not human_decision or human_decision not in ALLOWED_HUMAN_DECISIONS:
        status = "invalid" if human_decision else "incomplete"
    elif issues:
        status = "invalid"
    else:
        status = "valid"

    safe_to_apply = "yes" if status == "valid" and confidence == "high" else "no"
    return {
        **row,
        "validation_status": status,
        "validation_issue": "; ".join(dict.fromkeys(issues)),
        "safe_to_apply": safe_to_apply,
    }


def build_plan_rows(validated_rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    label_plan = []
    metadata_plan = []
    alias_plan = []

    for row in validated_rows:
        if row["validation_status"] != "valid" or row["safe_to_apply"] != "yes":
            continue
        human_decision = row["human_decision"]
        if human_decision in {"relabel_as_INCORRECT", "relabel_as_PARTIALLY_CORRECT", "keep_MISSING_KEY_CONCEPT"}:
            label_plan.append(
                {
                    "id": row["id"],
                    "current_label": row.get("reviewed_label", ""),
                    "approved_label": row.get("reviewed_label", ""),
                    "confidence": row.get("confidence", ""),
                    "reviewer_notes": row.get("reviewer_notes", ""),
                    "safe_to_apply": "yes",
                }
            )
        if human_decision in {"improve_key_concepts_only", "keep_MISSING_KEY_CONCEPT"} and _non_empty(
            row.get("approved_key_concepts", "")
        ):
            metadata_plan.append(
                {
                    "id": row["id"],
                    "current_key_concepts": row.get("approved_key_concepts", ""),
                    "approved_key_concepts": row.get("approved_key_concepts", ""),
                    "current_missing_concepts": row.get("approved_missing_concepts", ""),
                    "approved_missing_concepts": row.get("approved_missing_concepts", ""),
                    "confidence": row.get("confidence", ""),
                    "reviewer_notes": row.get("reviewer_notes", ""),
                    "safe_to_apply": "yes",
                }
            )
        if human_decision in {"add_alias_only", "keep_MISSING_KEY_CONCEPT"} and _non_empty(row.get("approved_aliases", "")):
            alias_plan.append(
                {
                    "id": row["id"],
                    "concept": row.get("reviewed_label", "") or row["id"],
                    "approved_aliases": row.get("approved_aliases", ""),
                    "confidence": row.get("confidence", ""),
                    "reviewer_notes": row.get("reviewer_notes", ""),
                    "risk_level": "low",
                    "safe_to_apply": "yes",
                }
            )
    return label_plan, metadata_plan, alias_plan


def build_summary_rows(validated_rows: list[dict[str, str]], label_plan: list[dict[str, str]], metadata_plan: list[dict[str, str]], alias_plan: list[dict[str, str]]) -> list[dict[str, str]]:
    status_counts = Counter(row["validation_status"] for row in validated_rows)
    decision_counts = Counter(row.get("human_decision", "").strip() or "missing" for row in validated_rows)
    confidence_counts = Counter(row.get("confidence", "").strip() or "missing" for row in validated_rows)
    rows = [
        {"metric": "total_rows", "value": str(len(validated_rows))},
        {"metric": "completed_rows", "value": str(status_counts["valid"])},
        {"metric": "incomplete_rows", "value": str(status_counts["incomplete"])},
        {"metric": "invalid_rows", "value": str(status_counts["invalid"])},
        {"metric": "valid_rows", "value": str(status_counts["valid"])},
        {"metric": "high_confidence_count", "value": str(confidence_counts["high"])},
        {"metric": "medium_confidence_count", "value": str(confidence_counts["medium"])},
        {"metric": "low_confidence_count", "value": str(confidence_counts["low"])},
        {"metric": "approved_label_change_count", "value": str(len(label_plan))},
        {"metric": "approved_metadata_change_count", "value": str(len(metadata_plan))},
        {"metric": "approved_alias_change_count", "value": str(len(alias_plan))},
        {"metric": "blocked_or_unclear_count", "value": str(sum(row["validation_status"] != "valid" or row["safe_to_apply"] != "yes" for row in validated_rows))},
    ]
    for decision, count in sorted(decision_counts.items()):
        rows.append({"metric": f"decision:{decision}", "value": str(count)})
    return rows


def validate_decisions(packet_rows: list[dict[str, str]], template_rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    packet_by_id = {row["id"]: row for row in packet_rows}
    validated_rows = []
    for row in template_rows:
        packet_row = packet_by_id[row["id"]]
        combined = {
            **packet_row,
            **row,
        }
        validated_rows.append(validate_row(combined))

    label_plan, metadata_plan, alias_plan = build_plan_rows(validated_rows)
    summary_rows = build_summary_rows(validated_rows, label_plan, metadata_plan, alias_plan)

    blocked_rows = [
        row
        for row in validated_rows
        if row["validation_status"] != "valid"
        or row["safe_to_apply"] != "yes"
        or row.get("human_decision", "").strip() not in ALLOWED_HUMAN_DECISIONS
    ]

    return {
        "human_review_decision_validation.csv": validated_rows,
        "human_review_decision_summary.csv": summary_rows,
        "approved_label_change_plan.csv": label_plan,
        "approved_metadata_change_plan.csv": metadata_plan,
        "approved_alias_change_plan.csv": alias_plan,
        "blocked_or_unclear_decisions.csv": blocked_rows,
    }


def write_outputs(outputs: dict[str, list[dict[str, str]]], output_dir: Path = OUTPUT_DIR) -> dict[str, Path]:
    fieldnames = {
        "human_review_decision_validation.csv": VALIDATION_FIELDNAMES,
        "human_review_decision_summary.csv": SUMMARY_FIELDNAMES,
        "approved_label_change_plan.csv": LABEL_PLAN_FIELDNAMES,
        "approved_metadata_change_plan.csv": METADATA_PLAN_FIELDNAMES,
        "approved_alias_change_plan.csv": ALIAS_PLAN_FIELDNAMES,
        "blocked_or_unclear_decisions.csv": VALIDATION_FIELDNAMES,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    for filename, rows in outputs.items():
        path = output_dir / filename
        _write_csv(path, rows, fieldnames[filename])
        written[filename] = path
    return written


def main() -> int:
    packet_rows = _read_csv(PACKET_PATH)
    template_rows = _read_csv(TEMPLATE_PATH)
    outputs = validate_decisions(packet_rows, template_rows)
    written = write_outputs(outputs)
    total = len(template_rows)
    valid = sum(row["validation_status"] == "valid" for row in outputs["human_review_decision_validation.csv"])
    print("Human Review Decision Validation")
    print(f"Total rows: {total}")
    print(f"Valid rows: {valid}")
    print(f"Validity rate: {valid / total if total else 0.0:.3f}")
    print("")
    print("CSV outputs:")
    for path in written.values():
        print(path)
    if total == 0 or valid / total < 0.8:
        print("Human review is incomplete; no implementation plan should proceed.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
