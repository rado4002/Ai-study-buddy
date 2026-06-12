import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOC_PATH = PROJECT_ROOT / "docs" / "ai_study_buddy_integrated_architecture.md"
INVENTORY_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "architecture"
    / "architecture_truth_inventory.json"
)


def _doc_text() -> str:
    return DOC_PATH.read_text(encoding="utf-8")


def _inventory() -> dict:
    return json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))


def _component(name: str) -> dict:
    components = {item["component_name"]: item for item in _inventory()["components"]}
    return components[name]


def test_architecture_document_and_truth_inventory_exist():
    assert DOC_PATH.exists()
    assert INVENTORY_PATH.exists()


def test_document_contains_mermaid_diagrams():
    text = _doc_text()

    assert text.count("```mermaid") >= 5
    assert "High-Level Component Diagram" in text
    assert "Quiz Answer Evaluation Sequence" in text
    assert "Fallback Behavior Sequence" in text


def test_document_references_whole_mvp_not_only_answer_evaluation():
    text = _doc_text()

    assert "Document processing pipeline" in text
    assert "RAG/retrieval layer" in text
    assert "LLM service" in text
    assert "Quiz service" in text
    assert "Answer Evaluation quiz adapter" in text


def test_document_references_adapter_fallback_persistence_and_weak_topics():
    text = _doc_text()

    assert "adapter boundary" in text.lower()
    assert "Fallback" in text
    assert "services.quiz.correct_answer" in text
    assert "SQLite persistence" in text
    assert "weak-topic tracking" in text


def test_document_references_frozen_benchmark_as_evidence_not_runtime_dependency():
    text = _doc_text()

    assert "cs_short_answer_dataset_v3.csv" in text
    assert "frozen reviewed benchmark" in text
    assert "Benchmark as evidence, not runtime dependency" in text
    assert "evidence-only and not runtime logic" in text


def test_document_documents_limitations_future_extensions_and_evidence_map():
    text = _doc_text()

    assert "What The System Does Not Yet Do" in text
    assert "Future Extension Points" in text
    assert "Evidence Map" in text
    assert "No trained/fine-tuned classifier implementation exists" in text
    assert "No browser-driven Streamlit E2E validation is present" in text


def test_truth_inventory_marks_benchmark_as_evaluation_only():
    frozen = _component("frozen benchmark v3")
    rollback = _component("rollback benchmark v2")
    manifest = _component("benchmark manifest")

    assert frozen["implementation_status"] == "evidence_only"
    assert frozen["runtime_or_evaluation_only"] == "evaluation-only"
    assert rollback["implementation_status"] == "evidence_only"
    assert rollback["runtime_or_evaluation_only"] == "evaluation-only"
    assert manifest["runtime_or_evaluation_only"] == "evaluation-only"


def test_truth_inventory_does_not_mark_future_classifier_as_implemented():
    classifier = _component("trained classifier or fine-tuned model")

    assert classifier["implementation_status"] == "future_extension"
    assert classifier["runtime_or_evaluation_only"] == "evaluation-only"
    assert "no classifier class" in classifier["limitations"][0].lower()


def test_truth_inventory_does_not_mark_browser_driven_e2e_as_implemented():
    browser_e2e = _component("browser-driven Streamlit E2E validation")

    assert browser_e2e["implementation_status"] == "not_found"
    assert "function-level tests" in browser_e2e["limitations"][0]


def test_step39_documentation_does_not_require_application_code_changes():
    text = _doc_text()

    assert "Step 39 is documentation only" in text
    assert "No application behavior or runtime source code change is required" in text
