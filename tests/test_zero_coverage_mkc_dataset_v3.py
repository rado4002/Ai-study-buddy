import csv
import hashlib
from pathlib import Path

from training.answer_evaluation import apply_zero_coverage_mkc_human_dataset_updates as apply_step


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_V2 = PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v2.csv"
DATASET_V3 = PROJECT_ROOT / "training" / "answer_evaluation" / "datasets" / "cs_short_answer_dataset_v3.csv"
PLAN_DIR = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "human_review_zero_coverage_mkc_implementation_plan"
)
LABEL_PATCH = PLAN_DIR / "approved_label_patch_preview.csv"
METADATA_PATCH = PLAN_DIR / "approved_metadata_patch_preview.csv"
ALIAS_PATCH = PLAN_DIR / "approved_alias_patch_preview.csv"
DEFERRED = PLAN_DIR / "deferred_decisions.csv"
PROTECTED_SOURCE_FILES = [
    PROJECT_ROOT / "services" / "answer_evaluation" / "concept_coverage.py",
    PROJECT_ROOT / "services" / "answer_evaluation" / "hybrid_evaluator.py",
    PROJECT_ROOT / "app.py",
    PROJECT_ROOT / "prompts.py",
    PROJECT_ROOT / "database.py",
]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rows_by_id(path: Path) -> dict[str, dict[str, str]]:
    return {row["id"]: row for row in _read_csv(path)}


def _safe_ids(path: Path) -> set[str]:
    return {row["id"] for row in _read_csv(path) if row["safe_to_apply"] == "yes"}


def test_cs_short_answer_dataset_v3_exists():
    assert DATASET_V3.exists()


def test_v2_dataset_remains_unchanged_when_step_33a_script_runs():
    before_hash = _hash(DATASET_V2)

    counts = apply_step.create_dataset_v3()

    assert _hash(DATASET_V2) == before_hash
    assert counts["source_rows"] == counts["output_rows"] == 240


def test_v3_row_count_equals_v2_row_count():
    assert len(_read_csv(DATASET_V3)) == len(_read_csv(DATASET_V2))


def test_exactly_9_label_changes_and_5_metadata_changes_were_applied():
    v2 = _rows_by_id(DATASET_V2)
    v3 = _rows_by_id(DATASET_V3)

    label_changed = [row_id for row_id in v2 if v2[row_id]["label"] != v3[row_id]["label"]]
    metadata_changed = [
        row_id
        for row_id in v2
        if v2[row_id]["key_concepts"] != v3[row_id]["key_concepts"]
        or v2[row_id]["missing_concepts"] != v3[row_id]["missing_concepts"]
    ]

    assert set(label_changed) == _safe_ids(LABEL_PATCH)
    assert set(metadata_changed) == _safe_ids(METADATA_PATCH)
    assert len(label_changed) == 9
    assert len(metadata_changed) == 5


def test_no_alias_changes_were_applied_to_dataset_or_source_aliases():
    alias_ids = _safe_ids(ALIAS_PATCH)
    v2 = _rows_by_id(DATASET_V2)
    v3 = _rows_by_id(DATASET_V3)

    assert alias_ids == {"v1-027"}
    for row_id in alias_ids:
        assert v3[row_id] == v2[row_id]


def test_deferred_rows_remain_unchanged():
    deferred_ids = {row["id"] for row in _read_csv(DEFERRED)}
    v2 = _rows_by_id(DATASET_V2)
    v3 = _rows_by_id(DATASET_V3)

    assert len(deferred_ids) == 14
    for row_id in deferred_ids:
        assert v3[row_id] == v2[row_id]


def test_only_approved_fields_were_changed():
    approved_label_ids = _safe_ids(LABEL_PATCH)
    approved_metadata_ids = _safe_ids(METADATA_PATCH)
    approved_change_ids = approved_label_ids | approved_metadata_ids
    v2 = _rows_by_id(DATASET_V2)
    v3 = _rows_by_id(DATASET_V3)
    immutable_fields = [
        "id",
        "subject",
        "topic",
        "difficulty",
        "learning_level",
        "question",
        "reference_answer",
        "student_answer",
        "score",
        "misconception_detected",
        "feedback_hint",
    ]

    for row_id, source_row in v2.items():
        output_row = v3[row_id]
        if row_id not in approved_change_ids:
            assert output_row == source_row
            continue
        for field in immutable_fields:
            assert output_row[field] == source_row[field]
        if row_id in approved_label_ids:
            assert output_row["label"] != source_row["label"]
        else:
            assert output_row["label"] == source_row["label"]
        if row_id in approved_metadata_ids:
            assert output_row["key_concepts"] != source_row["key_concepts"] or output_row["missing_concepts"] != source_row["missing_concepts"]
        else:
            assert output_row["key_concepts"] == source_row["key_concepts"]
            assert output_row["missing_concepts"] == source_row["missing_concepts"]


def test_no_evaluator_or_application_source_files_are_modified_by_step_33a_script():
    before_hashes = {path: _hash(path) for path in PROTECTED_SOURCE_FILES}

    apply_step.create_dataset_v3()

    after_hashes = {path: _hash(path) for path in PROTECTED_SOURCE_FILES}
    assert after_hashes == before_hashes
