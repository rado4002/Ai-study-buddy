import training.answer_evaluation.compare_evaluators as evaluator_comparison
from training.answer_evaluation.evaluate_baseline import BASELINE_LABELS, load_dataset


def test_compare_evaluators_can_load_v2_dataset():
    rows = load_dataset(evaluator_comparison.DEFAULT_DATASET_PATH)

    assert len(rows) == 240


def test_hybrid_evaluation_returns_expected_metric_sections():
    rows = load_dataset(evaluator_comparison.DEFAULT_DATASET_PATH)[:6]

    metrics = evaluator_comparison.evaluate_hybrid_rows(rows)

    assert metrics["total_examples"] == 6
    assert set(metrics["per_label_metrics"]) == set(BASELINE_LABELS)
    assert set(metrics["confusion_matrix"]) == set(BASELINE_LABELS)


def test_compare_evaluators_includes_all_six_labels(monkeypatch):
    monkeypatch.setattr(evaluator_comparison, "semantic_model_available", lambda evaluator: False)
    rows = load_dataset(evaluator_comparison.DEFAULT_DATASET_PATH)[:12]

    comparison = evaluator_comparison.compare_evaluators(rows)

    assert set(comparison["lexical"]["per_label_metrics"]) == set(BASELINE_LABELS)
    assert set(comparison["hybrid"]["per_label_metrics"]) == set(BASELINE_LABELS)
    assert comparison["semantic_available"] is False


def test_semantic_unavailable_case_remains_graceful(monkeypatch):
    monkeypatch.setattr(evaluator_comparison, "semantic_model_available", lambda evaluator: False)
    rows = load_dataset(evaluator_comparison.DEFAULT_DATASET_PATH)[:3]

    comparison = evaluator_comparison.compare_evaluators(rows)

    assert comparison["semantic"] is None
    assert "could not load" in comparison["semantic_error"]


def test_format_report_includes_core_sections(monkeypatch):
    monkeypatch.setattr(evaluator_comparison, "semantic_model_available", lambda evaluator: False)
    rows = load_dataset(evaluator_comparison.DEFAULT_DATASET_PATH)[:6]

    comparison = evaluator_comparison.compare_evaluators(rows)
    report = evaluator_comparison.format_evaluator_comparison_report(
        evaluator_comparison.DEFAULT_DATASET_PATH,
        comparison,
    )

    assert "Lexical per-label metrics:" in report
    assert "Hybrid per-label metrics:" in report
    assert "Hybrid confusion matrix:" in report
    for label in BASELINE_LABELS:
        assert label in report
