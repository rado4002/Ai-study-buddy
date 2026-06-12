from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = PROJECT_ROOT / "docs" / "final_ai_evaluation_report_plan.md"


def _plan_text() -> str:
    return PLAN_PATH.read_text(encoding="utf-8")


def test_final_report_plan_exists():
    assert PLAN_PATH.exists()


def test_plan_includes_teacher_required_structure():
    text = _plan_text()

    assert "The AI Developer's Toolkit: Building an End-to-End Project Portfolio" in text
    assert "Project Selection & Scoping" in text
    assert "Data Pipeline" in text
    assert "Model Selection & Training" in text
    assert "Evaluation & Iteration" in text
    assert "Deployment Design" in text
    assert "Reflection" in text
    assert "Portfolio Presentation" in text


def test_plan_includes_all_seven_teacher_sections_in_mapping():
    text = _plan_text()

    required_sections = [
        "Project Selection & Scoping",
        "Data Pipeline: collection, cleaning, augmentation, applying ML fundamentals",
        "Model Selection & Training: justify choice of architecture and training process",
        "Evaluation & Iteration: comprehensive testing and addressing failure modes",
        "Deployment Design: API design, user interface, scalability considerations",
        "Reflection: lessons learned and how course concepts were applied at each stage",
        "Portfolio Presentation: how to showcase this work to employers",
    ]

    for section in required_sections:
        assert section in text


def test_plan_includes_assessment_criteria_mapping():
    text = _plan_text()

    assert "Assessment Criteria Mapping" in text
    assert "Technical Depth" in text
    assert "30%" in text
    assert "Integration" in text
    assert "25%" in text
    assert "Originality" in text
    assert "20%" in text
    assert "Clarity" in text
    assert "15%" in text
    assert "Practical Insight" in text
    assert "10%" in text


def test_plan_includes_evidence_map():
    text = _plan_text()

    assert "Evidence Map For The Final Report" in text
    assert "docs/ai_study_buddy_integrated_architecture.md" in text
    assert "architecture_truth_inventory.json" in text
    assert "docs/answer_evaluation_end_to_end_validation.md" in text
    assert "docs/answer_evaluation_benchmark_freeze.md" in text
    assert "answer_evaluation_benchmark_manifest.json" in text
    assert "TASKS.md" in text
    assert "WORKFLOW.md" in text


def test_plan_includes_required_metrics():
    text = _plan_text()

    assert "v2 rows: `240`" in text
    assert "v3 rows: `240`" in text
    assert "label changes: `9`" in text
    assert "metadata changes: `5`" in text
    assert "alias changes: `0`" in text
    assert "deferred rows unchanged: `14`" in text
    assert "Lexical accuracy: `0.308333 -> 0.316667`" in text
    assert "Lexical macro F1: `0.185776 -> 0.186295`" in text
    assert "Semantic accuracy: `0.408333 -> 0.429167`" in text
    assert "Semantic macro F1: `0.325924 -> 0.333376`" in text
    assert "Semantic-enabled hybrid accuracy: `0.575000 -> 0.612500`" in text
    assert "Semantic-enabled hybrid macro F1: `0.553076 -> 0.575056`" in text
    assert "MISSING_KEY_CONCEPT = 31" in text
    assert "INCORRECT = 49" in text


def test_plan_includes_allowed_and_forbidden_claims():
    text = _plan_text()

    assert "Claims Allowed" in text
    assert "Claims Forbidden" in text
    assert "A local-first MVP is implemented" in text
    assert "Answer Evaluation through `services/answer_evaluation/quiz_adapter.py`" in text
    assert "The benchmark is used at runtime" in text
    assert "Dedicated evaluator diagnostic database columns exist" in text


def test_plan_states_trained_classifier_is_not_implemented():
    text = _plan_text()

    assert "No trained/fine-tuned classifier currently exists" in text
    assert "A trained/fine-tuned classifier is implemented" in text


def test_plan_states_benchmark_is_evidence_only_not_runtime_logic():
    text = _plan_text()

    assert "Benchmark v3 is frozen as evaluation evidence, not runtime logic" in text
    assert "Benchmark is evidence-only, not runtime dependency" in text
    assert "Frozen benchmark v3 is evidence-only" in text


def test_plan_includes_smooth_transition_strategy_and_figures():
    text = _plan_text()

    assert "Smooth Transition Strategy" in text
    assert "Introduction to Project Selection" in text
    assert "Project Selection to Data Pipeline" in text
    assert "Evaluation to Deployment Design" in text
    assert "Recommended Figures And Tables" in text
    assert "system architecture diagram" in text.lower()
    assert "metrics comparison table" in text.lower()


def test_plan_recommends_step_40b():
    text = _plan_text()

    assert "Recommendation For Step 40B" in text
    assert "Step 40B should write the full Final AI Evaluation Report only after this plan is reviewed and accepted" in text
