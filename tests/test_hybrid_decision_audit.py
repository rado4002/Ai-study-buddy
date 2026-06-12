import csv
from pathlib import Path

from training.answer_evaluation import audit_hybrid_decisions as audit
from training.answer_evaluation.evaluate_baseline import BASELINE_LABELS, load_dataset


def test_audit_script_loads_v2_dataset():
    rows = load_dataset(audit.DATASET_PATH)

    assert len(rows) == 240


def test_audit_rows_include_expected_predicted_and_rule():
    rows = load_dataset(audit.DATASET_PATH)[:3]

    traces = audit.build_trace_rows(rows)

    assert traces
    assert "expected_label" in traces[0]
    assert "predicted_label" in traces[0]
    assert "policy_name" in traces[0]
    assert "semantic_similarity" in traces[0]
    assert "final_decision_rule_fired" in traces[0]


def test_audit_uses_evaluator_trace(monkeypatch):
    class DummyTrace:
        result = type("Result", (), {"label": type("Label", (), {"value": "CORRECT"})()})()
        policy_name = "dummy_policy"
        similarity = 0.5
        semantic_similarity = None
        semantic_baseline_label = None
        concept_coverage_ratio = 0.0
        present_concepts = []
        missing_concepts = []
        misconception_detected = False
        misconception_name = None
        misconception_reason = None
        misconception_matched_pattern = None
        final_decision_rule_fired = "TRACE_RULE"
        decision_explanation = "from trace"

    def fake_trace(self, input_data):
        return DummyTrace()

    monkeypatch.setattr(audit.HybridAnswerEvaluator, "evaluate_with_trace", fake_trace)

    traces = audit.build_trace_rows(load_dataset(audit.DATASET_PATH)[:1])

    assert traces[0]["final_decision_rule_fired"] == "TRACE_RULE"
    assert traces[0]["decision_explanation"] == "from trace"
    assert traces[0]["policy_name"] == "dummy_policy"


def test_all_six_labels_appear_in_audit_metrics():
    traces = audit.build_trace_rows(load_dataset(audit.DATASET_PATH)[:12])
    metrics = audit.metrics_from_traces(traces)

    assert set(metrics["per_label_metrics"]) == set(BASELINE_LABELS)
    assert set(metrics["confusion_matrix"]) == set(BASELINE_LABELS)


def test_csv_exports_are_created():
    traces = audit.build_trace_rows(load_dataset(audit.DATASET_PATH)[:6])
    output_dir = Path("training/answer_evaluation/analysis/test_exports")

    outputs = audit.export_audit_csvs(traces, output_dir)

    for path in outputs.values():
        assert path.exists()
        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            assert reader.fieldnames == audit.TRACE_FIELDNAMES


def test_audit_handles_missing_optional_trace_fields_safely():
    rows = load_dataset(audit.DATASET_PATH)[:1]
    rows[0]["topic"] = ""

    traces = audit.build_trace_rows(rows)

    assert traces[0]["topic"] == ""
    assert traces[0]["final_decision_rule_fired"]
