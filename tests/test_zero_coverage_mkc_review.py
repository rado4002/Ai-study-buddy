import csv
from pathlib import Path

from training.answer_evaluation import review_zero_coverage_missing_concepts as review


def test_zero_coverage_review_creates_required_outputs():
    target_rows = review.load_target_rows()
    output_rows = review.build_review_outputs(target_rows)
    output_dir = Path("training/answer_evaluation/analysis/test_zero_coverage_mkc_review")

    outputs = review.write_outputs(output_rows, output_dir)

    assert (output_dir / "zero_coverage_mkc_rows.csv").exists()
    assert (output_dir / "zero_coverage_mkc_diagnosis.csv").exists()
    assert (output_dir / "zero_coverage_mkc_summary.csv").exists()
    assert set(outputs) == {
        "zero_coverage_mkc_rows.csv",
        "zero_coverage_mkc_diagnosis.csv",
        "proposed_key_concept_metadata_updates.csv",
        "proposed_alias_candidates.csv",
        "dataset_label_review_candidates.csv",
        "zero_coverage_mkc_summary.csv",
    }


def test_zero_coverage_diagnoses_use_allowed_values():
    target_rows = review.load_target_rows()
    diagnoses = review.build_review_outputs(target_rows)["zero_coverage_mkc_diagnosis.csv"]

    assert diagnoses
    for row in diagnoses:
        assert row["primary_diagnosis"] in review.ALLOWED_DIAGNOSES


def test_zero_coverage_alias_proposals_exclude_forbidden_broad_aliases():
    target_rows = review.load_target_rows()
    alias_rows = review.build_review_outputs(target_rows)["proposed_alias_candidates.csv"]

    for row in alias_rows:
        assert row["proposed_alias"].lower() not in review.FORBIDDEN_ALIAS_TERMS


def test_zero_coverage_summary_file_is_created():
    target_rows = review.load_target_rows()
    output_rows = review.build_review_outputs(target_rows)
    output_dir = Path("training/answer_evaluation/analysis/test_zero_coverage_summary")

    outputs = review.write_outputs(output_rows, output_dir)

    with outputs["zero_coverage_mkc_summary.csv"].open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    metrics = {row["metric"] for row in rows}
    assert "total_targeted_rows" in metrics
    assert "alias_candidate_count" in metrics
