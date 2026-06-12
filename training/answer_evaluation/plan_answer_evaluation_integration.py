"""Create a planning-only summary for Answer Evaluation integration."""

from __future__ import annotations

import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = (
    PROJECT_ROOT
    / "training"
    / "answer_evaluation"
    / "analysis"
    / "benchmark_freeze"
    / "answer_evaluation_benchmark_manifest.json"
)
OUTPUT_DIR = PROJECT_ROOT / "training" / "answer_evaluation" / "analysis" / "integration_plan"
OUTPUT_PATH = OUTPUT_DIR / "answer_evaluation_integration_summary.json"
HARDENING_OUTPUT_PATH = OUTPUT_DIR / "answer_evaluation_integration_design_hardening.json"


def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def build_integration_summary() -> dict:
    manifest = load_manifest()
    return {
        "purpose": "Plan Answer Evaluation integration into the current local-first AI Study Buddy MVP.",
        "planning_only": True,
        "frozen_benchmark": {
            "name": manifest["frozen_benchmark_name"],
            "dataset_path": manifest["frozen_benchmark_dataset_path"],
            "rollback_dataset_path": manifest["rollback_dataset_path"],
            "row_count": manifest["row_count"],
            "v3_sha256": manifest["v3_sha256"],
            "freeze_decision": manifest["freeze_decision"],
            "known_limitations": manifest["known_limitations"],
        },
        "current_workflow": [
            "User uploads PDF/DOCX/TXT.",
            "App extracts and chunks text.",
            "Embeddings and ChromaDB retrieval are prepared.",
            "Quiz Mode generates grounded quiz questions from retrieved chunks.",
            "Learner submits an answer per question.",
            "Current correction flow calls services.quiz.correct_answer, which uses the LLM and source context.",
            "App persists QuizResult and updates weak-topic tracking from the correction status.",
        ],
        "recommended_integration_boundary": "services layer before Streamlit UI rendering",
        "recommended_integration_point": "After a learner submits a quiz answer and before save_answer_correction persists QuizResult.",
        "recommended_step37_files": [
            "services/answer_evaluation/answer_evaluation_service.py",
            "services/quiz.py",
            "app.py",
            "tests/test_quiz.py",
            "tests/test_answer_evaluation_service.py",
            "tests/test_quiz_repository.py",
        ],
        "files_to_keep_untouched_in_step37": [
            "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv",
            "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv",
            "training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json",
            "services/answer_evaluation/concept_coverage.py",
            "services/answer_evaluation/hybrid_evaluator.py",
        ],
    }


def build_design_hardening_summary() -> dict:
    manifest = load_manifest()
    return {
        "purpose": "Step 36B hardens the Answer Evaluation integration design before Step 37 implementation.",
        "planning_only": True,
        "frozen_benchmark": {
            "name": manifest["frozen_benchmark_name"],
            "dataset_path": manifest["frozen_benchmark_dataset_path"],
            "rollback_dataset_path": manifest["rollback_dataset_path"],
            "freeze_decision": manifest["freeze_decision"],
        },
        "exact_integration_point": {
            "file": "app.py",
            "function": "render_quiz_output",
            "code_block": "inside the Check answer button handler, after learner_answer is stripped and before save_answer_correction is called",
            "current_call_to_replace_or_wrap": "services.quiz.correct_answer(...)",
            "constraints": [
                "after student answer submission",
                "before correction persistence",
                "behind services/answer_evaluation/quiz_adapter.py",
                "not inside quiz generation",
                "not inside RAG",
                "not inside prompt generation",
            ],
        },
        "proposed_adapter_file": "services/answer_evaluation/quiz_adapter.py",
        "proposed_adapter_functions": [
            {
                "name": "build_answer_evaluation_input_from_quiz",
                "purpose": "Build AnswerEvaluationInput from a generated quiz question and learner answer.",
                "pure_logic": True,
                "calls_evaluator_service": False,
                "error_behavior": "Raise QuizError or ValueError for missing question, missing reference answer, or empty student answer so caller can use fallback.",
            },
            {
                "name": "map_evaluation_label_to_quiz_status",
                "purpose": "Map six EvaluationLabel values to existing quiz statuses.",
                "pure_logic": True,
                "calls_evaluator_service": False,
                "error_behavior": "Unknown labels map to incorrect and should be recorded in diagnostic notes.",
            },
            {
                "name": "map_evaluation_result_to_correction_payload",
                "purpose": "Convert EvaluationResult to the existing correction dictionary shape used by app.py.",
                "pure_logic": True,
                "calls_evaluator_service": False,
                "error_behavior": "Missing optional diagnostics produce empty strings or empty lists, not crashes.",
            },
            {
                "name": "evaluate_quiz_answer",
                "purpose": "Orchestrate input construction, AnswerEvaluationService invocation, and correction payload mapping.",
                "pure_logic": False,
                "calls_evaluator_service": True,
                "error_behavior": "Let caller fall back to existing correct_answer path on evaluator construction or evaluation failure.",
            },
        ],
        "required_input_fields": [
            {
                "field": "question",
                "source": "question.get('question', '') in app.py render_quiz_output",
                "required": True,
                "fallback": "fallback to existing LLM correction if missing",
                "example": "Why does binary search need sorted input?",
            },
            {
                "field": "reference_answer",
                "source": "question.get('expected_answer') or question.get('answer')",
                "required": True,
                "fallback": "fallback to existing LLM correction if missing",
                "example": "Sorted input lets each comparison discard half safely.",
            },
            {
                "field": "student_answer",
                "source": "st.session_state[answer_key].strip()",
                "required": True,
                "fallback": "existing empty-answer warning before adapter call",
                "example": "Because the list is ordered.",
            },
            {
                "field": "subject",
                "source": "not currently passed to render_quiz_output",
                "required": False,
                "fallback": "None until Step 37 explicitly threads a subject name safely",
                "example": "Computer Science",
            },
            {
                "field": "topic",
                "source": "question.get('topic') or question.get('skill_tested')",
                "required": False,
                "fallback": "Quiz answer",
                "example": "Binary Search",
            },
            {
                "field": "difficulty",
                "source": "question.get('difficulty')",
                "required": False,
                "fallback": "None",
                "example": "medium",
            },
            {
                "field": "learning_level",
                "source": "profile.name if profile else quiz.get('profile', '')",
                "required": False,
                "fallback": "None or empty profile string",
                "example": "University CS",
            },
        ],
        "output_mapping": {
            "label_to_status": {
                "CORRECT": "correct",
                "PARTIALLY_CORRECT": "partial",
                "MISSING_KEY_CONCEPT": "partial",
                "MISCONCEPTION": "incorrect",
                "INCORRECT": "incorrect",
                "OFF_TOPIC": "incorrect",
            },
            "score_mapping": "Use existing app.py QUIZ_STATUS_SCORES for persisted QuizResult.score in Step 37 unless app.py persistence is explicitly refactored.",
            "feedback_mapping": "EvaluationResult.feedback goes to correction['feedback'] and learner-visible explanation or notes.",
            "missing_concepts_mapping": "Join EvaluationResult.missing_concepts into what_is_missing_or_confused and diagnostic_notes.",
            "confidence_mapping": "Record confidence in diagnostic_notes and raw_evaluation only.",
            "persisted_now": ["status", "question metadata", "expected_answer", "explanation", "recommended_next_step", "diagnostic_notes"],
            "not_persisted_yet": ["dedicated evaluator_label column", "dedicated confidence column", "dedicated missing_concepts column"],
        },
        "fallback_rules": [
            "If Answer Evaluation raises an exception, call the existing services.quiz.correct_answer path.",
            "If reference_answer is missing, call the existing services.quiz.correct_answer path.",
            "If question text is missing, preserve existing QuizError/correction failure behavior or fall back to correct_answer if it can validate.",
            "If student answer is empty, keep the existing app.py warning and do not call the adapter.",
            "If evaluator returns an unknown label, map to incorrect and include an unknown-label diagnostic.",
            "If semantic model is unavailable, rely on HybridAnswerEvaluator internal semantic fallback behavior; if evaluation still fails, call correct_answer.",
            "If adapter mapping fails, call correct_answer and do not persist partial adapter output.",
        ],
        "files_definitely_changed_in_step37": [
            "services/answer_evaluation/quiz_adapter.py",
            "tests/test_answer_evaluation_quiz_adapter.py",
            "app.py",
        ],
        "files_possibly_changed_in_step37": [
            "services/quiz.py",
            "tests/test_quiz.py",
            "tests/test_quiz_repository.py",
            "tests/test_answer_evaluation_service.py",
        ],
        "files_forbidden_to_change_in_step37": [
            "training/answer_evaluation/datasets/cs_short_answer_dataset_v2.csv",
            "training/answer_evaluation/datasets/cs_short_answer_dataset_v3.csv",
            "training/answer_evaluation/analysis/benchmark_freeze/answer_evaluation_benchmark_manifest.json",
            "services/answer_evaluation/concept_coverage.py",
            "services/answer_evaluation/hybrid_evaluator.py",
            "prompts.py",
            "services/rag.py",
            "services/llm.py",
            "database.py",
        ],
        "test_checklist": [
            "adapter input construction",
            "label-to-status mapping",
            "evaluation result to correction payload mapping",
            "missing reference answer fallback",
            "empty student answer behavior",
            "evaluator exception fallback",
            "app flow still works when evaluator is unavailable",
            "existing quiz tests remain passing",
            "existing answer evaluation tests remain passing",
            "database schema is unchanged",
            "datasets are unchanged",
            "evaluator logic is unchanged",
        ],
        "step37_acceptance_criteria": [
            "learner can submit a quiz answer",
            "Answer Evaluation is called through adapter only",
            "existing quiz generation still works",
            "existing persistence still works",
            "current UI does not break",
            "mapped status is saved correctly",
            "evaluator diagnostics are preserved in an existing-safe field or intentionally not persisted yet",
            "fallback path works",
            "all relevant tests pass",
        ],
        "open_questions": [
            "Subject name is not currently passed into render_quiz_output, so subject should remain optional unless Step 37 safely threads it through.",
            "No explicit key-concept list is available on generated quiz questions, so HybridAnswerEvaluator may run without topic-specific key_concepts unless a future approved source is added.",
            "Current QuizResult.score persistence is status-derived in app.py, not evaluator-score-derived; Step 37 should decide whether to preserve this for compatibility.",
        ],
    }


def write_summary(summary: dict, output_path: Path = OUTPUT_PATH) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return output_path


def main() -> int:
    summary = build_integration_summary()
    output_path = write_summary(summary)
    hardening = build_design_hardening_summary()
    hardening_output_path = write_summary(hardening, HARDENING_OUTPUT_PATH)
    print("Answer Evaluation Integration Plan Summary")
    print(f"planning_only: {summary['planning_only']}")
    print(f"frozen_benchmark: {summary['frozen_benchmark']['name']}")
    print(f"integration_point: {summary['recommended_integration_point']}")
    print(output_path)
    print(hardening_output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
