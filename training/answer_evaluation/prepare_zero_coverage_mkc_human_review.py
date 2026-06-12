"""Prepare a human review packet for zero-coverage MISSING_KEY_CONCEPT rows."""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


REVIEW_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "zero_coverage_mkc_review"
OUTPUT_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "human_review_zero_coverage_mkc"

ROWS_PATH = REVIEW_DIR / "zero_coverage_mkc_rows.csv"
DIAGNOSIS_PATH = REVIEW_DIR / "zero_coverage_mkc_diagnosis.csv"
METADATA_PATH = REVIEW_DIR / "proposed_key_concept_metadata_updates.csv"
ALIAS_PATH = REVIEW_DIR / "proposed_alias_candidates.csv"
LABEL_REVIEW_PATH = REVIEW_DIR / "dataset_label_review_candidates.csv"

ALLOWED_DECISION_OPTIONS = [
    "keep_MISSING_KEY_CONCEPT",
    "relabel_as_INCORRECT",
    "relabel_as_PARTIALLY_CORRECT",
    "improve_key_concepts_only",
    "add_alias_only",
    "leave_as_known_limitation",
    "mark_for_classifier_later",
]

FORBIDDEN_ALIAS_TERMS = {
    "thing",
    "data",
    "value",
    "information",
    "process",
    "element",
    "stuff",
}

PACKET_FIELDNAMES = [
    "id",
    "topic",
    "question",
    "reference_answer",
    "student_answer",
    "current_expected_label",
    "predicted_label",
    "current_score",
    "current_key_concepts",
    "current_missing_concepts",
    "feedback_hint",
    "semantic_similarity",
    "semantic_baseline_label",
    "diagnosis",
    "evidence_from_audit",
    "proposed_metadata_change_if_any",
    "proposed_alias_if_any",
    "possible_review_decision_options",
    "recommended_human_question",
]

DECISION_TEMPLATE_FIELDNAMES = [
    "id",
    "human_decision",
    "reviewed_label",
    "approved_key_concepts",
    "approved_missing_concepts",
    "approved_aliases",
    "reviewer_notes",
    "confidence",
]

SUMMARY_FIELDNAMES = ["metric", "value"]

PRIORITY_FIELDNAMES = ["id", "topic", "priority", "reason", "recommended_reviewer_action"]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _index_by_id(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["id"]: row for row in rows}


def _index_alias_rows(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    indexed: dict[str, dict[str, str]] = {}
    for row in rows:
        for evidence_id in row.get("evidence_row_ids", "").split(";"):
            evidence_id = evidence_id.strip()
            if evidence_id:
                indexed[evidence_id] = row
    return indexed


def _load_inputs() -> tuple[list[dict[str, str]], dict[str, dict[str, str]], dict[str, dict[str, str]], dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    rows = _read_csv(ROWS_PATH)
    diagnosis = _index_by_id(_read_csv(DIAGNOSIS_PATH))
    metadata = _index_by_id(_read_csv(METADATA_PATH))
    aliases = _index_alias_rows(_read_csv(ALIAS_PATH))
    label_review = _index_by_id(_read_csv(LABEL_REVIEW_PATH))
    return rows, diagnosis, metadata, aliases, label_review


def _review_options(diagnosis: str) -> list[str]:
    if diagnosis == "metadata_key_concepts_too_narrow":
        return ["keep_MISSING_KEY_CONCEPT", "improve_key_concepts_only", "mark_for_classifier_later"]
    if diagnosis == "metadata_missing_alias_needed":
        return ["keep_MISSING_KEY_CONCEPT", "add_alias_only", "mark_for_classifier_later"]
    if diagnosis == "semantic_related_but_literal_concepts_absent":
        return ["keep_MISSING_KEY_CONCEPT", "relabel_as_INCORRECT", "mark_for_classifier_later"]
    if diagnosis == "classifier_likely_needed":
        return ["mark_for_classifier_later", "leave_as_known_limitation"]
    if diagnosis == "student_answer_has_no_usable_concept_signal":
        return ["relabel_as_INCORRECT", "leave_as_known_limitation", "mark_for_classifier_later"]
    return ["keep_MISSING_KEY_CONCEPT", "leave_as_known_limitation"]


def _priority_for_row(diagnosis: str) -> tuple[str, str, str]:
    if diagnosis in {"metadata_key_concepts_too_narrow", "metadata_missing_alias_needed"}:
        return (
            "high",
            "A low-risk metadata or alias proposal already exists, so this row is worth immediate human review.",
            "Review the proposed metadata or alias change and decide whether the row should remain MISSING_KEY_CONCEPT.",
        )
    if diagnosis == "semantic_related_but_literal_concepts_absent":
        return (
            "medium",
            "The answer is related, but there is no literal concept coverage, so the row may need a label decision.",
            "Check whether the row should stay MISSING_KEY_CONCEPT or move to INCORRECT.",
        )
    if diagnosis == "classifier_likely_needed":
        return (
            "low",
            "The row likely needs learned judgment later rather than another rule tweak now.",
            "Mark this row for classifier planning and do not encode a rule immediately.",
        )
    if diagnosis == "student_answer_has_no_usable_concept_signal":
        return (
            "low",
            "The student answer is too weak or vague for a safe automatic fix.",
            "Decide whether to relabel as INCORRECT or leave as a known limitation.",
        )
    return (
        "low",
        "No safe automatic fix is obvious from the current audit fields.",
        "Leave the row unchanged unless the reviewer sees a clear metadata or label issue.",
    )


def _proposed_metadata_change(metadata_row: dict[str, str] | None) -> str:
    if not metadata_row:
        return ""
    return (
        f"current_key_concepts={metadata_row['current_key_concepts']}; "
        f"proposed_missing_concepts={metadata_row['proposed_missing_concepts']}"
    )


def _proposed_alias(alias_row: dict[str, str] | None) -> str:
    if not alias_row:
        return ""
    return f"{alias_row['concept']} -> {alias_row['proposed_alias']} ({alias_row['risk_level']})"


def _human_question(row: dict[str, str], diagnosis: str) -> str:
    if diagnosis == "metadata_key_concepts_too_narrow":
        return "Should the concept wording be broadened, or should this answer stay labeled as MISSING_KEY_CONCEPT?"
    if diagnosis == "metadata_missing_alias_needed":
        return "Does the proposed alias look reusable and safe enough to add?"
    if diagnosis == "classifier_likely_needed":
        return "Does this row need a learned classifier later instead of another rule or alias?"
    if diagnosis == "student_answer_has_no_usable_concept_signal":
        return "Is the answer too weak to support MISSING_KEY_CONCEPT, or should it remain as-is?"
    if diagnosis == "semantic_related_but_literal_concepts_absent":
        return "Is the answer related enough to keep as MISSING_KEY_CONCEPT despite zero literal concept coverage?"
    return "Does this row need any label, metadata, or alias change?"


def build_human_review_packet() -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    rows, diagnosis_by_id, metadata_by_id, alias_by_id, label_review_by_id = _load_inputs()
    packet_rows = []
    priority_rows = []

    for row in rows:
        diagnosis_row = diagnosis_by_id[row["id"]]
        diagnosis = diagnosis_row["primary_diagnosis"]
        metadata_row = metadata_by_id.get(row["id"])
        alias_row = alias_by_id.get(row["id"])
        label_review_row = label_review_by_id.get(row["id"])
        priority, reason, recommended_action = _priority_for_row(diagnosis)

        packet_rows.append(
            {
                "id": row["id"],
                "topic": row["topic"],
                "question": row["question"],
                "reference_answer": row["reference_answer"],
                "student_answer": row["student_answer"],
                "current_expected_label": row["expected_label"],
                "predicted_label": row["predicted_label"],
                "current_score": row["score"],
                "current_key_concepts": row["key_concepts"],
                "current_missing_concepts": row["missing_concepts"],
                "feedback_hint": row["feedback_hint"],
                "semantic_similarity": row["semantic_similarity"],
                "semantic_baseline_label": row["semantic_baseline_label"],
                "diagnosis": diagnosis,
                "evidence_from_audit": diagnosis_row["evidence"],
                "proposed_metadata_change_if_any": _proposed_metadata_change(metadata_row),
                "proposed_alias_if_any": _proposed_alias(alias_row),
                "possible_review_decision_options": "; ".join(_review_options(diagnosis)),
                "recommended_human_question": _human_question(row, diagnosis),
            }
        )

        priority_rows.append(
            {
                "id": row["id"],
                "topic": row["topic"],
                "priority": priority,
                "reason": reason,
                "recommended_reviewer_action": recommended_action,
            }
        )

    metadata_proposals = list(metadata_by_id.values())
    alias_proposals = list(alias_by_id.values())
    label_review_rows = list(label_review_by_id.values())
    return packet_rows, priority_rows, metadata_proposals, alias_proposals, label_review_rows


def build_summary_rows(
    packet_rows: list[dict[str, str]],
    priority_rows: list[dict[str, str]],
    metadata_proposals: list[dict[str, str]],
    alias_proposals: list[dict[str, str]],
    label_review_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    diagnosis_counts = Counter(row["diagnosis"] for row in packet_rows)
    priority_counts = Counter(row["priority"] for row in priority_rows)
    automatic_fix_count = sum(
        1
        for row in packet_rows
        if row["diagnosis"] in {"metadata_key_concepts_too_narrow", "metadata_missing_alias_needed"}
    )
    rows = [
        {"metric": "total_rows_prepared", "value": str(len(packet_rows))},
        {"metric": "metadata_proposal_rows", "value": str(len(metadata_proposals))},
        {"metric": "alias_proposal_rows", "value": str(len(alias_proposals))},
        {"metric": "label_review_rows", "value": str(len(label_review_rows))},
        {"metric": "likely_classifier_rows", "value": str(diagnosis_counts["classifier_likely_needed"])},
        {"metric": "no_safe_automatic_fix_rows", "value": str(len(packet_rows) - automatic_fix_count)},
        {"metric": "high_priority_rows", "value": str(priority_counts["high"])},
        {"metric": "medium_priority_rows", "value": str(priority_counts["medium"])},
        {"metric": "low_priority_rows", "value": str(priority_counts["low"])},
    ]
    for diagnosis, count in sorted(diagnosis_counts.items()):
        rows.append({"metric": f"diagnosis:{diagnosis}", "value": str(count)})
    return rows


def write_outputs(
    packet_rows: list[dict[str, str]],
    priority_rows: list[dict[str, str]],
    metadata_proposals: list[dict[str, str]],
    alias_proposals: list[dict[str, str]],
    label_review_rows: list[dict[str, str]],
    output_dir: Path = OUTPUT_DIR,
) -> dict[str, Path]:
    summary_rows = build_summary_rows(
        packet_rows,
        priority_rows,
        metadata_proposals,
        alias_proposals,
        label_review_rows,
    )

    outputs = {
        "human_review_packet.csv": (packet_rows, PACKET_FIELDNAMES),
        "human_review_decision_template.csv": (
            [
                {
                    "id": row["id"],
                    "human_decision": "",
                    "reviewed_label": "",
                    "approved_key_concepts": "",
                    "approved_missing_concepts": "",
                    "approved_aliases": "",
                    "reviewer_notes": "",
                    "confidence": "",
                }
                for row in packet_rows
            ],
            DECISION_TEMPLATE_FIELDNAMES,
        ),
        "human_review_summary.csv": (summary_rows, SUMMARY_FIELDNAMES),
        "review_priority_list.csv": (priority_rows, PRIORITY_FIELDNAMES),
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    for filename, (rows, fieldnames) in outputs.items():
        path = output_dir / filename
        _write_csv(path, rows, fieldnames)
        written[filename] = path

    guidelines_path = output_dir / "human_review_guidelines.md"
    guidelines_path.write_text(build_guidelines(), encoding="utf-8")
    written["human_review_guidelines.md"] = guidelines_path
    return written


def build_guidelines() -> str:
    return """# Human Review Guidelines

Use this packet to decide how each zero-coverage `MISSING_KEY_CONCEPT` row should be handled.

## Decision Rules

### `MISSING_KEY_CONCEPT`
Use this when the answer is related and contains some correct idea, but misses an essential concept needed for a complete answer.

### `INCORRECT`
Use this when the answer is wrong, too vague, or does not contain enough usable concept evidence.

### `PARTIALLY_CORRECT`
Use this when the answer contains a meaningful correct portion but is incomplete or shallow without clearly missing a named key concept.

### Improve key concepts only
Use this when the row label seems correct but the `key_concepts` field is too narrow, vague, or misaligned with the reference answer.

### Add alias only
Use this when the student answer uses a valid reusable synonym that the current concept matcher does not recognize.

### Leave as known limitation
Use this when the row is hard to fix safely without making the evaluator overfit.

### Mark for classifier later
Use this when a learned semantic model would be needed to judge the row reliably.

## How to use the decision template

Fill one row per reviewed example in `human_review_decision_template.csv`.

Use:

- `human_decision` for the final choice
- `reviewed_label` for the label you approve
- `approved_key_concepts` for any revised concept wording
- `approved_missing_concepts` for any revised missing concept wording
- `approved_aliases` for any alias you approve
- `reviewer_notes` for the rationale
- `confidence` for `high`, `medium`, or `low`

## Review priorities

High priority rows are the ones where a low-risk metadata or alias change already exists.

Medium priority rows are semantically related but still ambiguous.

Low priority rows are likely classifier-needed or have no usable concept signal.

## What should happen after review

After human review:

1. Apply only the low-risk label or metadata changes that the reviewer approves.
2. Keep ambiguous rows unchanged until a separate dataset update is approved.
3. Do not expand aliases broadly unless the reviewer confirms they are reusable.
4. Re-run the evaluator only after the review decisions are translated into an approved dataset or metadata update.

## Why automatic changes are risky

Automatic metadata or alias changes can overfit the benchmark rows. In this packet, several rows have zero concept coverage, so a wrong alias or metadata edit would create false evidence instead of fixing the boundary.
"""


def main() -> int:
    packet_rows, priority_rows, metadata_proposals, alias_proposals, label_review_rows = build_human_review_packet()
    outputs = write_outputs(packet_rows, priority_rows, metadata_proposals, alias_proposals, label_review_rows)
    print(f"Prepared {len(packet_rows)} human-review rows.")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
