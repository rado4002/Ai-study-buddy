import csv
import hashlib
from pathlib import Path

from training.answer_evaluation import plan_zero_coverage_mkc_human_decision_implementation as plan


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_implementation_planning_script_creates_all_preview_files():
    outputs = plan.build_outputs(*plan.load_inputs())
    output_dir = Path("training/answer_evaluation/analysis/test_zero_coverage_mkc_implementation_plan")

    written = plan.write_outputs(outputs, output_dir)

    assert set(written) == {
        "approved_label_patch_preview.csv",
        "approved_metadata_patch_preview.csv",
        "approved_alias_patch_preview.csv",
        "deferred_decisions.csv",
        "implementation_plan_summary.csv",
        "proposed_next_step_checklist.md",
    }
    for path in written.values():
        assert path.exists()


def test_planning_does_not_modify_v2_or_v3_dataset():
    before_hash = _file_hash(plan.DATASET_PATH)
    v3_path = plan.DATASET_PATH.parent / "cs_short_answer_dataset_v3.csv"
    before_v3_hash = _file_hash(v3_path) if v3_path.exists() else None
    outputs = plan.build_outputs(*plan.load_inputs())
    plan.write_outputs(outputs, Path("training/answer_evaluation/analysis/test_dataset_immutability_plan"))

    assert _file_hash(plan.DATASET_PATH) == before_hash
    if before_v3_hash is None:
        assert not v3_path.exists()
    else:
        assert _file_hash(v3_path) == before_v3_hash


def test_patch_previews_include_only_approved_human_decisions():
    outputs = plan.build_outputs(*plan.load_inputs())
    label_rows = outputs["approved_label_patch_preview.csv"]
    metadata_rows = outputs["approved_metadata_patch_preview.csv"]
    alias_rows = outputs["approved_alias_patch_preview.csv"]

    assert not isinstance(label_rows, str)
    assert not isinstance(metadata_rows, str)
    assert not isinstance(alias_rows, str)
    assert {row["id"] for row in label_rows} == {
        "v1-057",
        "v1-063",
        "v1-081",
        "v1-111",
        "v1-165",
        "v1-183",
        "v2-201",
        "v2-207",
        "v2-219",
    }
    assert {row["id"] for row in metadata_rows} == {"v1-039", "v1-069", "v1-135", "v1-141", "v1-159"}
    assert {row["id"] for row in alias_rows} == {"v1-027"}


def test_blocked_or_unclear_rows_are_deferred_and_not_safe_to_apply():
    outputs = plan.build_outputs(*plan.load_inputs())
    deferred_rows = outputs["deferred_decisions.csv"]
    assert not isinstance(deferred_rows, str)

    assert len(deferred_rows) == 14
    assert all(row["reason_deferred"] for row in deferred_rows)
    assert all("not safe_to_apply" in row["reason_deferred"] for row in deferred_rows)


def test_broad_aliases_are_blocked_in_preview_logic():
    blocked = plan.alias_block_reasons(
        {
            "id": "test",
            "concept": "variable name",
            "approved_aliases": "variable name -> data",
            "confidence": "high",
            "risk_level": "low",
            "safe_to_apply": "yes",
        }
    )

    assert "alias 'data' is too broad" in blocked


def test_summary_file_is_created_with_safe_counts():
    outputs = plan.build_outputs(*plan.load_inputs())
    output_dir = Path("training/answer_evaluation/analysis/test_summary_implementation_plan")
    written = plan.write_outputs(outputs, output_dir)

    rows = _read_csv(written["implementation_plan_summary.csv"])
    metrics = {row["metric"]: row["value"] for row in rows}
    assert metrics["safe_label_changes"] == "9"
    assert metrics["safe_metadata_changes"] == "5"
    assert metrics["safe_alias_changes"] == "1"
    assert metrics["deferred_rows"] == "14"
