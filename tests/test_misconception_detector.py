from services.answer_evaluation.misconception_detector import MisconceptionDetector


def test_detects_stack_fifo_misconception():
    result = MisconceptionDetector().detect("A stack removes the oldest item first.", topic="Stack")

    assert result.misconception_detected is True
    assert result.misconception_name == "stack_confused_with_fifo"


def test_detects_queue_lifo_misconception():
    result = MisconceptionDetector().detect("A queue removes the newest item first.", topic="Queue")

    assert result.misconception_detected is True
    assert result.misconception_name == "queue_confused_with_lifo"


def test_detects_binary_search_sorted_list_misconception():
    result = MisconceptionDetector().detect(
        "Binary search sorts the list first and then searches.",
        topic="Binary Search",
    )

    assert result.misconception_detected is True
    assert result.misconception_name == "binary_search_sorts_first"


def test_detects_primary_key_foreign_key_misconception():
    result = MisconceptionDetector().detect(
        "A primary key is a foreign key that references another table.",
        topic="Primary Key",
    )

    assert result.misconception_detected is True
    assert result.misconception_name == "primary_key_confused_with_foreign_key"


def test_no_misconception_when_no_pattern_matches():
    result = MisconceptionDetector().detect("A stack removes the newest item first.", topic="Stack")

    assert result.misconception_detected is False
    assert result.misconception_name is None
