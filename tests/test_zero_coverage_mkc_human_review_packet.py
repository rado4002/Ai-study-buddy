import csv
from pathlib import Path

from training.answer_evaluation import prepare_zero_coverage_mkc_human_review as packet


def test_human_review_packet_creates_required_outputs():
    packet_rows, priority_rows, metadata_proposals, alias_proposals, label_review_rows = packet.build_human_review_packet()
    output_dir = Path("training/answer_evaluation/analysis/test_human_review_packet")

    outputs = packet.write_outputs(
        packet_rows,
        priority_rows,
        metadata_proposals,
        alias_proposals,
        label_review_rows,
        output_dir,
    )

    assert (output_dir / "human_review_packet.csv").exists()
    assert (output_dir / "human_review_decision_template.csv").exists()
    assert (output_dir / "human_review_guidelines.md").exists()
    assert (output_dir / "human_review_summary.csv").exists()
    assert (output_dir / "review_priority_list.csv").exists()
    assert set(outputs) == {
        "human_review_packet.csv",
        "human_review_decision_template.csv",
        "human_review_guidelines.md",
        "human_review_summary.csv",
        "review_priority_list.csv",
    }


def test_decision_template_fields_are_empty():
    packet_rows, priority_rows, metadata_proposals, alias_proposals, label_review_rows = packet.build_human_review_packet()
    output_dir = Path("training/answer_evaluation/analysis/test_human_review_template")
    outputs = packet.write_outputs(
        packet_rows,
        priority_rows,
        metadata_proposals,
        alias_proposals,
        label_review_rows,
        output_dir,
    )

    with outputs["human_review_decision_template.csv"].open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert rows
    for row in rows:
        assert row["human_decision"] == ""
        assert row["reviewed_label"] == ""
        assert row["approved_key_concepts"] == ""
        assert row["approved_missing_concepts"] == ""
        assert row["approved_aliases"] == ""
        assert row["reviewer_notes"] == ""
        assert row["confidence"] == ""


def test_packet_decision_options_use_only_allowed_values():
    packet_rows, _, _, _, _ = packet.build_human_review_packet()

    allowed = set(packet.ALLOWED_DECISION_OPTIONS)
    for row in packet_rows:
        options = [value.strip() for value in row["possible_review_decision_options"].split(";") if value.strip()]
        assert options
        assert set(options).issubset(allowed)


def test_packet_contains_no_forbidden_broad_aliases():
    _, _, _, alias_proposals, _ = packet.build_human_review_packet()

    for row in alias_proposals:
        assert row["proposed_alias"].lower() not in packet.FORBIDDEN_ALIAS_TERMS
