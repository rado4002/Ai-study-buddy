"""Plan approved zero-coverage MISSING_KEY_CONCEPT human-review changes.

This script creates patch previews only. It does not edit the evaluation
dataset, production concept aliases, or evaluator logic.
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DATASET_PATH = PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v2.csv"
VALIDATION_DIR = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "human_review_zero_coverage_mkc_validation"
)
OUTPUT_DIR = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "human_review_zero_coverage_mkc_implementation_plan"
)

APPROVED_LABEL_PLAN_PATH = VALIDATION_DIR / "approved_label_change_plan.csv"
APPROVED_METADATA_PLAN_PATH = VALIDATION_DIR / "approved_metadata_change_plan.csv"
APPROVED_ALIAS_PLAN_PATH = VALIDATION_DIR / "approved_alias_change_plan.csv"
BLOCKED_DECISIONS_PATH = VALIDATION_DIR / "blocked_or_unclear_decisions.csv"

ALLOWED_LABELS = {
    "CORRECT",
    "PARTIALLY_CORRECT",
    "MISSING_KEY_CONCEPT",
    "MISCONCEPTION",
    "INCORRECT",
    "OFF_TOPIC",
}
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
FILES_EXPECTED_TO_CHANGE_STEP_33 = [
    "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv",
    "docs/answer_evaluation_human_review_implementation_results.md",
]
FILES_NOT_ALLOWED_TO_CHANGE_STEP_32 = [
    "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv",
    "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv",
    "services/answer_evaluation/concept_coverage.py",
    "services/answer_evaluation/hybrid_evaluator.py",
    "app.py",
    "prompts.py",
    "database.py",
]

LABEL_PATCH_FIELDNAMES = [
    "id",
    "topic",
    "current_label",
    "approved_label",
    "current_score",
    "proposed_score_if_any",
    "reviewer_confidence",
    "reviewer_notes",
    "safe_to_apply",
    "implementation_note",
]
METADATA_PATCH_FIELDNAMES = [
    "id",
    "topic",
    "current_key_concepts",
    "approved_key_concepts",
    "current_missing_concepts",
    "approved_missing_concepts",
    "reviewer_confidence",
    "reviewer_notes",
    "safe_to_apply",
    "implementation_note",
]
ALIAS_PATCH_FIELDNAMES = [
    "id",
    "topic",
    "concept",
    "approved_aliases",
    "reviewer_confidence",
    "reviewer_notes",
    "risk_level",
    "safe_to_apply",
    "implementation_note",
]
DEFERRED_FIELDNAMES = [
    "id",
    "human_decision",
    "reviewed_label",
    "reviewer_notes",
    "confidence",
    "reason_deferred",
    "recommended_future_action",
]
SUMMARY_FIELDNAMES = ["metric", "value"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def non_empty(value: str | None) -> bool:
    return bool(value and value.strip())


def dataset_by_id(dataset_rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["id"]: row for row in dataset_rows}


def parse_alias_mappings(value: str) -> list[tuple[str, str]]:
    mappings = []
    for part in value.split(";"):
        text = part.strip()
        if not text:
            continue
        if "->" not in text:
            mappings.append(("", text.strip()))
            continue
        concept, alias = text.split("->", 1)
        mappings.append((concept.strip(), alias.strip()))
    return mappings


def alias_block_reasons(alias_plan_row: dict[str, str]) -> list[str]:
    reasons: list[str] = []
    if alias_plan_row.get("safe_to_apply", "").strip() != "yes":
        reasons.append("validation plan did not mark alias safe")
    if alias_plan_row.get("confidence", "").strip() != "high":
        reasons.append("alias confidence is not high")
    if alias_plan_row.get("risk_level", "").strip() != "low":
        reasons.append("alias risk level is not low")
    if not non_empty(alias_plan_row.get("approved_aliases", "")):
        reasons.append("approved_aliases is empty")

    mappings = parse_alias_mappings(alias_plan_row.get("approved_aliases", ""))
    if not mappings:
        reasons.append("no alias mapping supplied")
    for concept, alias in mappings:
        normalized_alias = " ".join(alias.lower().split())
        if not concept:
            reasons.append("alias mapping is missing source concept")
        if normalized_alias in FORBIDDEN_BROAD_ALIASES:
            reasons.append(f"alias '{alias}' is too broad")
        if len(normalized_alias) < 3:
            reasons.append(f"alias '{alias}' is too short to be reusable")
        if not any(character.isalpha() for character in normalized_alias):
            reasons.append(f"alias '{alias}' is not a reusable expression")
    return list(dict.fromkeys(reasons))


def build_label_patch_preview(
    dataset_lookup: dict[str, dict[str, str]],
    label_plan_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    preview_rows = []
    for plan in label_plan_rows:
        source = dataset_lookup.get(plan["id"], {})
        approved_label = plan.get("approved_label", "").strip()
        issues = []
        if not source:
            issues.append("dataset row not found")
        if plan.get("safe_to_apply", "").strip() != "yes":
            issues.append("validation plan did not mark label safe")
        if plan.get("confidence", "").strip() != "high":
            issues.append("reviewer confidence is not high")
        if approved_label not in ALLOWED_LABELS:
            issues.append("approved_label is missing or invalid")
        if source and approved_label == source.get("label", ""):
            issues.append("approved_label matches current dataset label")

        safe_to_apply = "no" if issues else "yes"
        note = (
            "Apply approved label in a new dataset version only; leave score unchanged."
            if safe_to_apply == "yes"
            else "; ".join(issues)
        )
        preview_rows.append(
            {
                "id": plan["id"],
                "topic": source.get("topic", ""),
                "current_label": source.get("label", ""),
                "approved_label": approved_label,
                "current_score": source.get("score", ""),
                "proposed_score_if_any": "",
                "reviewer_confidence": plan.get("confidence", ""),
                "reviewer_notes": plan.get("reviewer_notes", ""),
                "safe_to_apply": safe_to_apply,
                "implementation_note": note,
            }
        )
    return preview_rows


def build_metadata_patch_preview(
    dataset_lookup: dict[str, dict[str, str]],
    metadata_plan_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    preview_rows = []
    for plan in metadata_plan_rows:
        source = dataset_lookup.get(plan["id"], {})
        approved_key_concepts = plan.get("approved_key_concepts", "").strip()
        approved_missing_concepts = plan.get("approved_missing_concepts", "").strip()
        issues = []
        if not source:
            issues.append("dataset row not found")
        if plan.get("safe_to_apply", "").strip() != "yes":
            issues.append("validation plan did not mark metadata safe")
        if plan.get("confidence", "").strip() != "high":
            issues.append("reviewer confidence is not high")
        if not approved_key_concepts:
            issues.append("approved_key_concepts is empty")
        if not approved_missing_concepts:
            issues.append("approved_missing_concepts is empty")

        safe_to_apply = "no" if issues else "yes"
        note = (
            "Apply approved key_concepts and missing_concepts in a new dataset version only."
            if safe_to_apply == "yes"
            else "; ".join(issues)
        )
        preview_rows.append(
            {
                "id": plan["id"],
                "topic": source.get("topic", ""),
                "current_key_concepts": source.get("key_concepts", ""),
                "approved_key_concepts": approved_key_concepts,
                "current_missing_concepts": source.get("missing_concepts", ""),
                "approved_missing_concepts": approved_missing_concepts,
                "reviewer_confidence": plan.get("confidence", ""),
                "reviewer_notes": plan.get("reviewer_notes", ""),
                "safe_to_apply": safe_to_apply,
                "implementation_note": note,
            }
        )
    return preview_rows


def build_alias_patch_preview(
    dataset_lookup: dict[str, dict[str, str]],
    alias_plan_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    preview_rows = []
    for plan in alias_plan_rows:
        source = dataset_lookup.get(plan["id"], {})
        issues = alias_block_reasons(plan)
        if not source:
            issues.append("dataset row not found")
        mappings = parse_alias_mappings(plan.get("approved_aliases", ""))
        concept = mappings[0][0] if mappings and mappings[0][0] else plan.get("concept", "")
        safe_to_apply = "no" if issues else "yes"
        note = (
            "Preview only; consider applying separately to concept_coverage.py after dataset changes."
            if safe_to_apply == "yes"
            else "; ".join(dict.fromkeys(issues))
        )
        preview_rows.append(
            {
                "id": plan["id"],
                "topic": source.get("topic", ""),
                "concept": concept,
                "approved_aliases": plan.get("approved_aliases", ""),
                "reviewer_confidence": plan.get("confidence", ""),
                "reviewer_notes": plan.get("reviewer_notes", ""),
                "risk_level": plan.get("risk_level", ""),
                "safe_to_apply": safe_to_apply,
                "implementation_note": note,
            }
        )
    return preview_rows


def recommended_future_action(row: dict[str, str]) -> str:
    decision = row.get("human_decision", "")
    if decision == "mark_for_classifier_later":
        return "Defer to future classifier planning; do not encode as rule, alias, or dataset change now."
    if decision == "add_alias_only":
        return "Return to alias review with high-confidence, low-risk approval before production alias changes."
    if decision == "keep_MISSING_KEY_CONCEPT":
        return "Keep row unchanged unless a later review approves a high-confidence metadata or label update."
    return "Keep row unchanged and revisit only in a separate human-review cycle."


def build_deferred_decisions(blocked_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    deferred_rows = []
    for row in blocked_rows:
        reasons = []
        if row.get("safe_to_apply", "") != "yes":
            reasons.append("not safe_to_apply")
        if row.get("confidence", "") != "high":
            reasons.append(f"reviewer confidence is {row.get('confidence', '') or 'missing'}")
        if row.get("validation_status", "") != "valid":
            reasons.append(f"validation status is {row.get('validation_status', '')}")
        deferred_rows.append(
            {
                "id": row.get("id", ""),
                "human_decision": row.get("human_decision", ""),
                "reviewed_label": row.get("reviewed_label", ""),
                "reviewer_notes": row.get("reviewer_notes", ""),
                "confidence": row.get("confidence", ""),
                "reason_deferred": "; ".join(dict.fromkeys(reasons)),
                "recommended_future_action": recommended_future_action(row),
            }
        )
    return deferred_rows


def count_safe(rows: list[dict[str, str]]) -> int:
    return sum(row.get("safe_to_apply", "") == "yes" for row in rows)


def build_summary_rows(
    label_rows: list[dict[str, str]],
    metadata_rows: list[dict[str, str]],
    alias_rows: list[dict[str, str]],
    deferred_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    safe_label_count = count_safe(label_rows)
    safe_metadata_count = count_safe(metadata_rows)
    safe_alias_count = count_safe(alias_rows)
    return [
        {"metric": "approved_label_changes", "value": str(len(label_rows))},
        {"metric": "safe_label_changes", "value": str(safe_label_count)},
        {"metric": "blocked_label_changes", "value": str(len(label_rows) - safe_label_count)},
        {"metric": "approved_metadata_changes", "value": str(len(metadata_rows))},
        {"metric": "safe_metadata_changes", "value": str(safe_metadata_count)},
        {"metric": "blocked_metadata_changes", "value": str(len(metadata_rows) - safe_metadata_count)},
        {"metric": "approved_alias_changes", "value": str(len(alias_rows))},
        {"metric": "safe_alias_changes", "value": str(safe_alias_count)},
        {"metric": "blocked_alias_changes", "value": str(len(alias_rows) - safe_alias_count)},
        {"metric": "deferred_rows", "value": str(len(deferred_rows))},
        {"metric": "files_expected_to_change_in_step_33", "value": "; ".join(FILES_EXPECTED_TO_CHANGE_STEP_33)},
        {"metric": "files_not_allowed_to_change", "value": "; ".join(FILES_NOT_ALLOWED_TO_CHANGE_STEP_32)},
    ]


def build_next_step_checklist(summary_rows: list[dict[str, str]]) -> str:
    metrics = {row["metric"]: row["value"] for row in summary_rows}
    return "\n".join(
        [
            "# Step 33 Proposed Checklist",
            "",
            "- Create a new dataset version only; do not overwrite `cs_short_answer_dataset_v2.csv`.",
            "- Apply only safe approved label and metadata changes from the Step 32 patch previews.",
            "- Apply the alias update only if it remains safe, low risk, and separately approved for production code.",
            "- Validate the new dataset schema before running evaluator comparisons.",
            "- Rerun the evaluator against the reviewed dataset version.",
            "- Compare v2 metrics against the reviewed dataset metrics.",
            "- Document before/after row counts, label counts, and metric changes.",
            "- Preserve rollback by keeping v2 unchanged and making v3 additive.",
            "",
            "## Current Safe Patch Counts",
            "",
            f"- Safe label changes: {metrics['safe_label_changes']}",
            f"- Safe metadata changes: {metrics['safe_metadata_changes']}",
            f"- Safe alias changes: {metrics['safe_alias_changes']}",
            f"- Deferred rows: {metrics['deferred_rows']}",
            "",
        ]
    )


def build_outputs(
    dataset_rows: list[dict[str, str]],
    label_plan_rows: list[dict[str, str]],
    metadata_plan_rows: list[dict[str, str]],
    alias_plan_rows: list[dict[str, str]],
    blocked_rows: list[dict[str, str]],
) -> dict[str, list[dict[str, str]] | str]:
    lookup = dataset_by_id(dataset_rows)
    label_rows = build_label_patch_preview(lookup, label_plan_rows)
    metadata_rows = build_metadata_patch_preview(lookup, metadata_plan_rows)
    alias_rows = build_alias_patch_preview(lookup, alias_plan_rows)
    deferred_rows = build_deferred_decisions(blocked_rows)
    summary_rows = build_summary_rows(label_rows, metadata_rows, alias_rows, deferred_rows)
    return {
        "approved_label_patch_preview.csv": label_rows,
        "approved_metadata_patch_preview.csv": metadata_rows,
        "approved_alias_patch_preview.csv": alias_rows,
        "deferred_decisions.csv": deferred_rows,
        "implementation_plan_summary.csv": summary_rows,
        "proposed_next_step_checklist.md": build_next_step_checklist(summary_rows),
    }


def write_outputs(outputs: dict[str, list[dict[str, str]] | str], output_dir: Path = OUTPUT_DIR) -> dict[str, Path]:
    fieldnames = {
        "approved_label_patch_preview.csv": LABEL_PATCH_FIELDNAMES,
        "approved_metadata_patch_preview.csv": METADATA_PATCH_FIELDNAMES,
        "approved_alias_patch_preview.csv": ALIAS_PATCH_FIELDNAMES,
        "deferred_decisions.csv": DEFERRED_FIELDNAMES,
        "implementation_plan_summary.csv": SUMMARY_FIELDNAMES,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    for filename, rows_or_text in outputs.items():
        path = output_dir / filename
        if isinstance(rows_or_text, str):
            path.write_text(rows_or_text, encoding="utf-8")
        else:
            write_csv(path, rows_or_text, fieldnames[filename])
        written[filename] = path
    return written


def load_inputs() -> tuple[
    list[dict[str, str]],
    list[dict[str, str]],
    list[dict[str, str]],
    list[dict[str, str]],
    list[dict[str, str]],
]:
    return (
        read_csv(DATASET_PATH),
        read_csv(APPROVED_LABEL_PLAN_PATH),
        read_csv(APPROVED_METADATA_PLAN_PATH),
        read_csv(APPROVED_ALIAS_PLAN_PATH),
        read_csv(BLOCKED_DECISIONS_PATH),
    )


def summarize_status(outputs: dict[str, list[dict[str, str]] | str]) -> dict[str, int]:
    label_rows = outputs["approved_label_patch_preview.csv"]
    metadata_rows = outputs["approved_metadata_patch_preview.csv"]
    alias_rows = outputs["approved_alias_patch_preview.csv"]
    deferred_rows = outputs["deferred_decisions.csv"]
    assert not isinstance(label_rows, str)
    assert not isinstance(metadata_rows, str)
    assert not isinstance(alias_rows, str)
    assert not isinstance(deferred_rows, str)
    return {
        "safe_label_changes": count_safe(label_rows),
        "safe_metadata_changes": count_safe(metadata_rows),
        "safe_alias_changes": count_safe(alias_rows),
        "deferred_rows": len(deferred_rows),
        "blocked_label_changes": len(label_rows) - count_safe(label_rows),
        "blocked_metadata_changes": len(metadata_rows) - count_safe(metadata_rows),
        "blocked_alias_changes": len(alias_rows) - count_safe(alias_rows),
    }


def main() -> int:
    outputs = build_outputs(*load_inputs())
    written = write_outputs(outputs)
    status = summarize_status(outputs)
    print("Zero-Coverage MKC Human Decision Implementation Plan")
    for key, value in status.items():
        print(f"{key}: {value}")
    print("")
    print("Planning outputs:")
    for path in written.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
