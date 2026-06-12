from training.answer_evaluation.evaluate_baseline import (
    BASELINE_LABELS,
    PROTOTYPE_DATASET_PATH,
    calculate_accuracy,
    calculate_confusion_matrix,
    calculate_per_label_metrics,
    evaluate_rows,
    load_dataset,
)


def test_accuracy_calculation():
    y_true = ["CORRECT", "INCORRECT", "OFF_TOPIC", "CORRECT"]
    y_pred = ["CORRECT", "OFF_TOPIC", "OFF_TOPIC", "INCORRECT"]

    assert calculate_accuracy(y_true, y_pred) == 0.5


def test_accuracy_empty_input_is_zero():
    assert calculate_accuracy([], []) == 0.0


def test_confusion_matrix_calculation():
    labels = ["CORRECT", "INCORRECT", "OFF_TOPIC"]
    y_true = ["CORRECT", "INCORRECT", "OFF_TOPIC", "CORRECT"]
    y_pred = ["CORRECT", "OFF_TOPIC", "OFF_TOPIC", "INCORRECT"]

    matrix = calculate_confusion_matrix(y_true, y_pred, labels)

    assert matrix["CORRECT"]["CORRECT"] == 1
    assert matrix["CORRECT"]["INCORRECT"] == 1
    assert matrix["INCORRECT"]["OFF_TOPIC"] == 1
    assert matrix["OFF_TOPIC"]["OFF_TOPIC"] == 1


def test_precision_recall_f1_calculation():
    labels = ["CORRECT", "INCORRECT"]
    y_true = ["CORRECT", "CORRECT", "INCORRECT", "INCORRECT"]
    y_pred = ["CORRECT", "INCORRECT", "INCORRECT", "CORRECT"]

    metrics = calculate_per_label_metrics(y_true, y_pred, labels)

    assert metrics["CORRECT"]["precision"] == 0.5
    assert metrics["CORRECT"]["recall"] == 0.5
    assert metrics["CORRECT"]["f1"] == 0.5
    assert metrics["INCORRECT"]["precision"] == 0.5
    assert metrics["INCORRECT"]["recall"] == 0.5
    assert metrics["INCORRECT"]["f1"] == 0.5


def test_per_label_metrics_are_zero_division_safe():
    metrics = calculate_per_label_metrics(
        y_true=["CORRECT"],
        y_pred=["CORRECT"],
        labels=["CORRECT", "OFF_TOPIC"],
    )

    assert metrics["OFF_TOPIC"] == {
        "precision": 0.0,
        "recall": 0.0,
        "f1": 0.0,
    }


def test_all_six_labels_appear_in_metrics_output():
    metrics = calculate_per_label_metrics([], [], BASELINE_LABELS)

    assert set(metrics) == set(BASELINE_LABELS)


def test_prototype_dataset_can_be_evaluated_without_crashing():
    rows = load_dataset(PROTOTYPE_DATASET_PATH)

    metrics = evaluate_rows(rows)

    assert metrics["total_examples"] == 48
    assert 0.0 <= metrics["accuracy"] <= 1.0
    assert set(metrics["per_label_metrics"]) == set(BASELINE_LABELS)
    assert set(metrics["confusion_matrix"]) == set(BASELINE_LABELS)
