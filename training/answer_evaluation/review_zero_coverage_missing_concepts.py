"""Review zero-coverage MISSING_KEY_CONCEPT rows predicted as INCORRECT."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.models import EvaluationLabel


DEFAULT_DATASET_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "datasets"
    / "cs_short_answer_dataset_v2.csv"
)
MIDDLE_LABEL_AUDIT_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "middle_label_audit"
MISSING_VS_INCORRECT_PATH = MIDDLE_LABEL_AUDIT_DIR / "missing_vs_incorrect_confusions.csv"
MIDDLE_LABEL_PREDICTIONS_PATH = MIDDLE_LABEL_AUDIT_DIR / "middle_label_predictions.csv"
OUTPUT_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "zero_coverage_mkc_review"

ALLOWED_DIAGNOSES = {
    "metadata_key_concepts_too_narrow",
    "metadata_missing_alias_needed",
    "expected_label_may_be_too_generous",
    "student_answer_has_no_usable_concept_signal",
    "semantic_related_but_literal_concepts_absent",
    "classifier_likely_needed",
    "leave_as_known_limitation",
}

FORBIDDEN_ALIAS_TERMS = {
    "thing",
    "data",
    "value",
    "information",
    "process",
    "element",
    "stuff",
}

ROW_FIELDNAMES = [
    "id",
    "topic",
    "question",
    "reference_answer",
    "student_answer",
    "expected_label",
    "predicted_label",
    "score",
    "key_concepts",
    "missing_concepts",
    "feedback_hint",
    "semantic_similarity",
    "semantic_baseline_label",
    "concept_coverage_ratio",
    "present_concepts",
    "detected_missing_concepts",
    "final_decision_rule",
    "decision_explanation",
]

DIAGNOSIS_FIELDNAMES = [
    *ROW_FIELDNAMES,
    "primary_diagnosis",
    "secondary_diagnosis",
    "evidence",
    "proposed_action",
    "safe_to_fix_now",
    "needs_human_review",
]

METADATA_UPDATE_FIELDNAMES = [
    "id",
    "topic",
    "current_key_concepts",
    "proposed_key_concepts",
    "current_missing_concepts",
    "proposed_missing_concepts",
    "reason",
    "risk_level",
]

ALIAS_FIELDNAMES = [
    "concept",
    "proposed_alias",
    "topic",
    "evidence_row_ids",
    "reason",
    "risk_level",
]

LABEL_REVIEW_FIELDNAMES = [
    "id",
    "topic",
    "current_label",
    "suggested_review_label",
    "reason",
    "risk_level",
]

SUMMARY_FIELDNAMES = ["metric", "value"]


@dataclass(frozen=True)
class AliasProposal:
    concept: str
    proposed_alias: str
    risk_level: str
    reason: str


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _split_semicolon(value: str) -> list[str]:
    return [part.strip() for part in value.split(";") if part.strip()]


def _lower_tokens(text: str) -> set[str]:
    return {token.strip(".,;:!?()[]{}").lower() for token in text.split() if token.strip(".,;:!?()[]{}")}


def _to_float(value: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _dataset_by_id(dataset_path: Path = DEFAULT_DATASET_PATH) -> dict[str, dict[str, str]]:
    return {row["id"]: row for row in _read_csv(dataset_path)}


def load_target_rows(
    confusion_path: Path = MISSING_VS_INCORRECT_PATH,
    prediction_path: Path = MIDDLE_LABEL_PREDICTIONS_PATH,
    dataset_path: Path = DEFAULT_DATASET_PATH,
) -> list[dict[str, str]]:
    """Return only zero-coverage MKC rows predicted as INCORRECT."""
    dataset = _dataset_by_id(dataset_path)
    predictions_by_id = {row["id"]: row for row in _read_csv(prediction_path)}
    targets = []
    for row in _read_csv(confusion_path):
        if row.get("expected_label") != EvaluationLabel.MISSING_KEY_CONCEPT.value:
            continue
        if row.get("predicted_label") != EvaluationLabel.INCORRECT.value:
            continue
        if row.get("concept_coverage_ratio") != "0.0000" and row.get("present_concepts", "").strip():
            continue

        prediction = predictions_by_id.get(row["id"], row)
        dataset_row = dataset.get(row["id"], {})
        targets.append(
            {
                "id": row["id"],
                "topic": row.get("topic", ""),
                "question": row.get("question", dataset_row.get("question", "")),
                "reference_answer": row.get("reference_answer", dataset_row.get("reference_answer", "")),
                "student_answer": row.get("student_answer", dataset_row.get("student_answer", "")),
                "expected_label": row.get("expected_label", ""),
                "predicted_label": row.get("predicted_label", ""),
                "score": row.get("score", prediction.get("score", "")),
                "key_concepts": row.get("key_concepts", dataset_row.get("key_concepts", "")),
                "missing_concepts": row.get("missing_concepts", dataset_row.get("missing_concepts", "")),
                "feedback_hint": row.get("feedback_hint", dataset_row.get("feedback_hint", "")),
                "semantic_similarity": row.get("semantic_similarity", prediction.get("semantic_similarity", "")),
                "semantic_baseline_label": row.get(
                    "semantic_baseline_label",
                    prediction.get("semantic_baseline_label", ""),
                ),
                "concept_coverage_ratio": row.get("concept_coverage_ratio", ""),
                "present_concepts": row.get("present_concepts", ""),
                "detected_missing_concepts": row.get(
                    "missing_concepts_detected",
                    prediction.get("missing_concepts_detected", ""),
                ),
                "final_decision_rule": row.get("final_decision_rule", ""),
                "decision_explanation": row.get("decision_explanation", ""),
            }
        )
    return targets


def _alias_proposal_for_row(row: dict[str, str]) -> AliasProposal | None:
    answer = row["student_answer"].lower()
    topic = row["topic"]
    key_concepts = set(_split_semicolon(row["key_concepts"]))

    if topic == "Embedding" and "represent data" in answer and "represents data" in key_concepts:
        return AliasProposal(
            concept="represents data",
            proposed_alias="represent data",
            risk_level="low",
            reason="Stem-only wording gap for an embedding concept.",
        )
    if topic == "Tree" and "levels" in answer and "hierarchy" in key_concepts:
        return AliasProposal(
            concept="hierarchy",
            proposed_alias="levels",
            risk_level="medium",
            reason="Levels is a reusable hierarchy expression, but it may be incomplete by itself.",
        )
    if topic == "Recursion" and "eventually ends" in answer and "stopping condition" in key_concepts:
        return AliasProposal(
            concept="stopping condition",
            proposed_alias="eventually ends",
            risk_level="high",
            reason="Termination wording is related but may not imply an explicit base case.",
        )
    if topic == "Variable" and "label in the code" in answer and "variable name" in key_concepts:
        return AliasProposal(
            concept="variable name",
            proposed_alias="label in code",
            risk_level="medium",
            reason="Label wording may express naming, but it does not imply stored value reference.",
        )
    return None


def _metadata_names_look_misaligned(row: dict[str, str]) -> bool:
    key_concepts = set(_split_semicolon(row["key_concepts"]))
    expected_missing = set(_split_semicolon(row["missing_concepts"]))
    if not key_concepts or not expected_missing:
        return False
    return bool(expected_missing - key_concepts)


def _is_very_weak_answer(row: dict[str, str]) -> bool:
    similarity = _to_float(row["semantic_similarity"])
    answer_tokens = _lower_tokens(row["student_answer"])
    key_tokens = _lower_tokens(row["key_concepts"])
    topic_tokens = _lower_tokens(row["topic"].replace("/", " "))
    informative_overlap = answer_tokens & (key_tokens | topic_tokens)
    return similarity < 0.40 or (similarity < 0.45 and len(informative_overlap) <= 1)


def diagnose_row(row: dict[str, str]) -> dict[str, str]:
    """Assign one review diagnosis without changing evaluator behavior."""
    similarity = _to_float(row["semantic_similarity"])
    semantic_label = row["semantic_baseline_label"]
    alias_proposal = _alias_proposal_for_row(row)

    if alias_proposal:
        primary = "metadata_missing_alias_needed"
        secondary = "semantic_related_but_literal_concepts_absent"
        evidence = (
            f"Detected no concept coverage, but reusable alias candidate "
            f"'{alias_proposal.proposed_alias}' may map to '{alias_proposal.concept}'."
        )
        proposed = "Review alias candidate in the proposal file before adding any alias."
        safe = "no" if alias_proposal.risk_level != "low" else "yes"
        human = "yes"
    elif _is_very_weak_answer(row) or semantic_label == EvaluationLabel.OFF_TOPIC.value:
        primary = "student_answer_has_no_usable_concept_signal"
        secondary = "expected_label_may_be_too_generous"
        evidence = (
            "Semantic evidence is weak and no expected concepts were detected; "
            "the answer may be too vague for a safe metadata or rule fix."
        )
        proposed = "Review the dataset label and feedback hint; do not tune rules from this row."
        safe = "no"
        human = "yes"
    elif _metadata_names_look_misaligned(row) and similarity >= 0.55:
        primary = "metadata_key_concepts_too_narrow"
        secondary = "semantic_related_but_literal_concepts_absent"
        evidence = (
            "Dataset missing_concepts use shorthand terms that are not exact key_concepts, "
            "and semantic similarity suggests the answer is related."
        )
        proposed = "Review concept metadata naming and expected missing-concept fields."
        safe = "yes"
        human = "yes"
    elif semantic_label == EvaluationLabel.PARTIALLY_CORRECT.value or similarity >= 0.60:
        primary = "semantic_related_but_literal_concepts_absent"
        secondary = "classifier_likely_needed"
        evidence = (
            "Semantic baseline sees related answer evidence, but literal concept coverage is zero."
        )
        proposed = "Keep evaluator unchanged; consider classifier features after metadata review."
        safe = "no"
        human = "yes"
    elif similarity >= 0.45:
        primary = "classifier_likely_needed"
        secondary = "semantic_related_but_literal_concepts_absent"
        evidence = (
            "The answer is in a middle semantic range with no literal concept evidence, "
            "which fixed rules cannot separate reliably."
        )
        proposed = "Defer to classifier-feature planning after human dataset review."
        safe = "no"
        human = "yes"
    else:
        primary = "leave_as_known_limitation"
        secondary = ""
        evidence = "No safe metadata, alias, or rule-only fix is apparent from the audit fields."
        proposed = "Leave as a known limitation unless future review changes the label or metadata."
        safe = "no"
        human = "no"

    return {
        **row,
        "primary_diagnosis": primary,
        "secondary_diagnosis": secondary,
        "evidence": evidence,
        "proposed_action": proposed,
        "safe_to_fix_now": safe,
        "needs_human_review": human,
    }


def build_metadata_update_rows(diagnoses: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return proposal-only metadata update rows."""
    rows = []
    for row in diagnoses:
        if row["primary_diagnosis"] != "metadata_key_concepts_too_narrow":
            continue
        detected_missing = row["detected_missing_concepts"] or row["key_concepts"]
        rows.append(
            {
                "id": row["id"],
                "topic": row["topic"],
                "current_key_concepts": row["key_concepts"],
                "proposed_key_concepts": row["key_concepts"],
                "current_missing_concepts": row["missing_concepts"],
                "proposed_missing_concepts": detected_missing,
                "reason": "Align expected missing_concepts with evaluator-visible key concept names.",
                "risk_level": "medium",
            }
        )
    return rows


def build_alias_rows(diagnoses: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return reusable alias proposals, grouped by concept and alias."""
    grouped: dict[tuple[str, str, str], dict[str, str | set[str]]] = {}
    for row in diagnoses:
        proposal = _alias_proposal_for_row(row)
        if not proposal:
            continue
        alias = proposal.proposed_alias.lower()
        if alias in FORBIDDEN_ALIAS_TERMS:
            continue
        key = (proposal.concept, proposal.proposed_alias, row["topic"])
        grouped.setdefault(
            key,
            {
                "concept": proposal.concept,
                "proposed_alias": proposal.proposed_alias,
                "topic": row["topic"],
                "evidence_row_ids": set(),
                "reason": proposal.reason,
                "risk_level": proposal.risk_level,
            },
        )
        grouped[key]["evidence_row_ids"].add(row["id"])  # type: ignore[union-attr]

    rows = []
    for item in grouped.values():
        evidence_ids = sorted(item["evidence_row_ids"])  # type: ignore[arg-type]
        rows.append(
            {
                "concept": item["concept"],
                "proposed_alias": item["proposed_alias"],
                "topic": item["topic"],
                "evidence_row_ids": "; ".join(evidence_ids),
                "reason": item["reason"],
                "risk_level": item["risk_level"],
            }
        )
    return sorted(rows, key=lambda row: (row["topic"], row["concept"], row["proposed_alias"]))


def build_label_review_rows(diagnoses: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return rows where the expected label may need human review."""
    review_diagnoses = {
        "student_answer_has_no_usable_concept_signal",
        "expected_label_may_be_too_generous",
        "classifier_likely_needed",
    }
    rows = []
    for row in diagnoses:
        if row["primary_diagnosis"] not in review_diagnoses:
            continue
        suggested = EvaluationLabel.INCORRECT.value
        risk = "medium"
        if row["primary_diagnosis"] == "classifier_likely_needed":
            suggested = "HUMAN_REVIEW"
            risk = "high"
        rows.append(
            {
                "id": row["id"],
                "topic": row["topic"],
                "current_label": row["expected_label"],
                "suggested_review_label": suggested,
                "reason": row["evidence"],
                "risk_level": risk,
            }
        )
    return rows


def build_summary_rows(
    target_rows: list[dict[str, str]],
    diagnoses: list[dict[str, str]],
    metadata_updates: list[dict[str, str]],
    alias_rows: list[dict[str, str]],
    label_review_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    diagnosis_counts = Counter(row["primary_diagnosis"] for row in diagnoses)
    rows = [
        {"metric": "total_targeted_rows", "value": str(len(target_rows))},
        {"metric": "safe_metadata_fix_count", "value": str(len(metadata_updates))},
        {"metric": "alias_candidate_count", "value": str(len(alias_rows))},
        {"metric": "dataset_label_review_count", "value": str(len(label_review_rows))},
        {
            "metric": "classifier_needed_count",
            "value": str(diagnosis_counts["classifier_likely_needed"]),
        },
        {
            "metric": "known_limitation_count",
            "value": str(diagnosis_counts["leave_as_known_limitation"]),
        },
    ]
    for diagnosis in sorted(ALLOWED_DIAGNOSES):
        rows.append({"metric": f"diagnosis:{diagnosis}", "value": str(diagnosis_counts[diagnosis])})
    return rows


def build_review_outputs(target_rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    diagnoses = [diagnose_row(row) for row in target_rows]
    metadata_updates = build_metadata_update_rows(diagnoses)
    alias_rows = build_alias_rows(diagnoses)
    label_review_rows = build_label_review_rows(diagnoses)
    summary_rows = build_summary_rows(
        target_rows,
        diagnoses,
        metadata_updates,
        alias_rows,
        label_review_rows,
    )
    return {
        "zero_coverage_mkc_rows.csv": target_rows,
        "zero_coverage_mkc_diagnosis.csv": diagnoses,
        "proposed_key_concept_metadata_updates.csv": metadata_updates,
        "proposed_alias_candidates.csv": alias_rows,
        "dataset_label_review_candidates.csv": label_review_rows,
        "zero_coverage_mkc_summary.csv": summary_rows,
    }


def write_outputs(
    output_rows: dict[str, list[dict[str, str]]],
    output_dir: Path = OUTPUT_DIR,
) -> dict[str, Path]:
    fieldnames_by_file = {
        "zero_coverage_mkc_rows.csv": ROW_FIELDNAMES,
        "zero_coverage_mkc_diagnosis.csv": DIAGNOSIS_FIELDNAMES,
        "proposed_key_concept_metadata_updates.csv": METADATA_UPDATE_FIELDNAMES,
        "proposed_alias_candidates.csv": ALIAS_FIELDNAMES,
        "dataset_label_review_candidates.csv": LABEL_REVIEW_FIELDNAMES,
        "zero_coverage_mkc_summary.csv": SUMMARY_FIELDNAMES,
    }
    outputs = {}
    for filename, rows in output_rows.items():
        path = output_dir / filename
        _write_csv(path, rows, fieldnames_by_file[filename])
        outputs[filename] = path
    return outputs


def summarize(
    diagnoses: list[dict[str, str]],
    metadata_updates: list[dict[str, str]],
    alias_rows: list[dict[str, str]],
    label_review_rows: list[dict[str, str]],
) -> dict[str, Counter | int]:
    diagnosis_counts = Counter(row["primary_diagnosis"] for row in diagnoses)
    return {
        "total_targeted_rows": len(diagnoses),
        "diagnosis_counts": diagnosis_counts,
        "safe_metadata_fix_count": len(metadata_updates),
        "alias_candidate_count": len(alias_rows),
        "dataset_label_review_count": len(label_review_rows),
        "classifier_needed_count": diagnosis_counts["classifier_likely_needed"],
        "known_limitation_count": diagnosis_counts["leave_as_known_limitation"],
        "topics": Counter(row["topic"] for row in diagnoses),
        "semantic_baseline_labels": Counter(row["semantic_baseline_label"] for row in diagnoses),
    }


def format_summary(
    diagnoses: list[dict[str, str]],
    metadata_updates: list[dict[str, str]],
    alias_rows: list[dict[str, str]],
    label_review_rows: list[dict[str, str]],
) -> str:
    summary = summarize(diagnoses, metadata_updates, alias_rows, label_review_rows)
    lines = [
        "Zero-Coverage MISSING_KEY_CONCEPT Review",
        f"Total targeted rows: {summary['total_targeted_rows']}",
        "",
        "Diagnosis counts:",
    ]
    diagnosis_counts = summary["diagnosis_counts"]
    for diagnosis, count in diagnosis_counts.most_common():  # type: ignore[union-attr]
        lines.append(f"{diagnosis}: {count}")
    lines.extend(
        [
            "",
            f"Safe metadata fix count: {summary['safe_metadata_fix_count']}",
            f"Alias candidate count: {summary['alias_candidate_count']}",
            f"Dataset label review count: {summary['dataset_label_review_count']}",
            f"Classifier-needed count: {summary['classifier_needed_count']}",
            f"Known limitation count: {summary['known_limitation_count']}",
            "",
            "Semantic baseline labels:",
        ]
    )
    for label, count in summary["semantic_baseline_labels"].most_common():  # type: ignore[union-attr]
        lines.append(f"{label}: {count}")
    return "\n".join(lines)


def main() -> int:
    target_rows = load_target_rows()
    output_rows = build_review_outputs(target_rows)
    outputs = write_outputs(output_rows)
    print(
        format_summary(
            output_rows["zero_coverage_mkc_diagnosis.csv"],
            output_rows["proposed_key_concept_metadata_updates.csv"],
            output_rows["proposed_alias_candidates.csv"],
            output_rows["dataset_label_review_candidates.csv"],
        )
    )
    print("")
    print("CSV outputs:")
    for path in outputs.values():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
