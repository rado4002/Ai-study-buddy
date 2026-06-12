from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = PROJECT_ROOT / "docs" / "final_ai_evaluation_report.md"


def _report_text() -> str:
    return REPORT_PATH.read_text(encoding="utf-8")


def test_final_ai_evaluation_report_exists():
    assert REPORT_PATH.exists()


def test_report_includes_all_teacher_required_sections():
    text = _report_text()

    assert "# Final AI Evaluation Report: AI Study Buddy" in text
    assert "## 3. Project Selection & Scoping" in text
    assert "## 4. Data Pipeline" in text
    assert "## 5. Model Selection & Training Strategy" in text
    assert "## 7. Evaluation & Iteration" in text
    assert "## 8. Deployment Design" in text
    assert "## 9. Reflection: Course Concepts Applied" in text
    assert "## 10. Portfolio Presentation" in text


def test_report_includes_assessment_rubric_alignment():
    text = _report_text()

    assert "## 11. Rubric Alignment" in text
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


def test_report_includes_required_metrics():
    text = _report_text()

    assert "v2 rows" in text
    assert "240" in text
    assert "v3 rows" in text
    assert "label changes" in text
    assert "9" in text
    assert "metadata changes" in text
    assert "5" in text
    assert "alias changes" in text
    assert "0" in text
    assert "deferred rows unchanged" in text
    assert "14" in text
    assert "0.308333" in text
    assert "0.316667" in text
    assert "0.185776" in text
    assert "0.186295" in text
    assert "0.408333" in text
    assert "0.429167" in text
    assert "0.325924" in text
    assert "0.333376" in text
    assert "0.575000" in text
    assert "0.612500" in text
    assert "0.553076" in text
    assert "0.575056" in text
    assert "MISSING_KEY_CONCEPT = 31" in text
    assert "INCORRECT = 49" in text


def test_report_includes_architecture_and_integration_explanation():
    text = _report_text()

    assert "## 6. System Architecture & Integration" in text
    assert "services/answer_evaluation/quiz_adapter.py" in text
    assert "AnswerEvaluationService" in text
    assert "HybridAnswerEvaluator" in text
    assert "correction payload" in text
    assert "fallback" in text.lower()
    assert "SQLite" in text
    assert "weak-topic" in text


def test_report_includes_deployment_design_and_portfolio_presentation():
    text = _report_text()

    assert "## 8. Deployment Design" in text
    assert "streamlit run app.py" in text
    assert "run.bat" in text
    assert "local-first" in text
    assert "## 10. Portfolio Presentation" in text
    assert "README.md" in text
    assert "docs/DEMO_GUIDE.md" in text


def test_report_includes_limitations_and_future_work():
    text = _report_text()

    assert "## 12. Limitations" in text
    assert "## 13. Future Work" in text
    assert "No browser-driven Streamlit E2E validation" in text or "Browser-driven Streamlit E2E validation | Not implemented" in text
    assert "No context-aware answer evaluation" in text or "Context-aware answer evaluator | Not implemented" in text


def test_report_states_trained_classifier_is_not_implemented():
    text = _report_text()

    assert "does not currently implement a trained or fine-tuned classifier" in text
    assert "Trained/fine-tuned classifier | Not implemented" in text


def test_report_states_benchmark_is_evidence_only_not_runtime_logic():
    text = _report_text()

    assert "benchmark v3 is evidence-only, not runtime logic" in text
    assert "Benchmark v3 is evaluation evidence only" in text or "v3 benchmark is not runtime logic" in text
    assert "They do not become runtime decision rules" in text


def test_report_does_not_claim_production_deployment_or_browser_e2e_complete():
    text = _report_text().lower()

    assert "production deployment is complete" not in text
    assert "production deployed" not in text
    assert "browser-driven e2e validation is complete" not in text
    assert "browser-driven streamlit e2e validation is complete" not in text
    assert "cloud scalability is implemented" not in text


def test_report_includes_mermaid_diagrams_and_tables():
    text = _report_text()

    assert text.count("```mermaid") >= 4
    assert "| Evaluator metric | v2 | v3 | Direction |" in text
    assert "| Metric | v2 | v3 | Change |" in text
    assert "| Assessment criterion | Weight | Project evidence |" in text
    assert "| Limitation | Current status | Future direction |" in text
