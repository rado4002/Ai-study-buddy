"""Diagnose local semantic baseline readiness."""

import importlib
import importlib.metadata
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.answer_evaluation.similarity_evaluator import (
    DEFAULT_SEMANTIC_MODEL_NAME,
    _cosine_similarity,
)


TEST_REFERENCE = "A stack follows LIFO."
TEST_STUDENT = "The last inserted item is removed first."

FIX_SUGGESTIONS = [
    "Install project requirements in the active environment.",
    "Verify the correct virtual environment is active.",
    "Ensure internet access or a local model cache is available.",
    "Pre-download the SentenceTransformer model before running the comparison.",
]


def sentence_transformers_status() -> dict[str, Any]:
    """Return import and version status for sentence-transformers."""
    try:
        module = importlib.import_module("sentence_transformers")
    except Exception as exc:
        return {
            "imported": False,
            "version": None,
            "module": None,
            "error": str(exc),
        }

    try:
        version = importlib.metadata.version("sentence-transformers")
    except importlib.metadata.PackageNotFoundError:
        version = getattr(module, "__version__", "unknown")

    return {
        "imported": True,
        "version": version,
        "module": module,
        "error": None,
    }


def run_semantic_diagnostic(
    model_name: str = DEFAULT_SEMANTIC_MODEL_NAME,
    sentence_transformer_cls=None,
) -> dict[str, Any]:
    """Run semantic baseline readiness checks without raising on expected failures."""
    result: dict[str, Any] = {
        "python_executable": sys.executable,
        "model_name": model_name,
        "package_imported": False,
        "package_version": None,
        "model_loaded": False,
        "encoded": False,
        "cosine_similarity": None,
        "error": None,
        "suggestions": [],
    }

    if sentence_transformer_cls is None:
        package_status = sentence_transformers_status()
        result["package_imported"] = package_status["imported"]
        result["package_version"] = package_status["version"]
        if not package_status["imported"]:
            result["error"] = f"sentence-transformers import failed: {package_status['error']}"
            result["suggestions"] = FIX_SUGGESTIONS
            return result
        sentence_transformer_cls = package_status["module"].SentenceTransformer
    else:
        result["package_imported"] = True
        result["package_version"] = "injected"

    try:
        model = sentence_transformer_cls(model_name)
        result["model_loaded"] = True
    except Exception as exc:
        result["error"] = f"SentenceTransformer model load failed: {exc}"
        result["suggestions"] = FIX_SUGGESTIONS
        return result

    try:
        embeddings = model.encode([TEST_REFERENCE, TEST_STUDENT], convert_to_numpy=True)
        result["encoded"] = True
        result["cosine_similarity"] = _cosine_similarity(embeddings[0], embeddings[1])
    except Exception as exc:
        result["error"] = f"SentenceTransformer encoding failed: {exc}"
        result["suggestions"] = FIX_SUGGESTIONS
        return result

    return result


def format_diagnostic_report(result: dict[str, Any]) -> str:
    """Return a readable semantic baseline diagnostic report."""
    lines = [
        "Semantic Baseline Diagnostic",
        f"Python executable: {result['python_executable']}",
        f"Model name: {result['model_name']}",
        f"sentence-transformers import: {'ok' if result['package_imported'] else 'failed'}",
        f"sentence-transformers version: {result['package_version'] or 'unavailable'}",
        f"Model load: {'ok' if result['model_loaded'] else 'failed'}",
        f"Encoding test: {'ok' if result['encoded'] else 'failed'}",
        f"Cosine similarity: {result['cosine_similarity'] if result['cosine_similarity'] is not None else 'unavailable'}",
    ]
    if result["error"]:
        lines.extend(["", f"Reason: {result['error']}"])
    if result["suggestions"]:
        lines.extend(["", "Likely fixes:"])
        lines.extend(f"- {suggestion}" for suggestion in result["suggestions"])
    return "\n".join(lines)


def main() -> int:
    result = run_semantic_diagnostic()
    print(format_diagnostic_report(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

