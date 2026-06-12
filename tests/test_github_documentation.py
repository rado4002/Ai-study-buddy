from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
README_PATH = PROJECT_ROOT / "README.md"
PROJECT_OVERVIEW_PATH = PROJECT_ROOT / "docs" / "PROJECT_OVERVIEW.md"
SETUP_PATH = PROJECT_ROOT / "docs" / "SETUP.md"
DEMO_GUIDE_PATH = PROJECT_ROOT / "docs" / "DEMO_GUIDE.md"
DOCUMENTATION_INDEX_PATH = PROJECT_ROOT / "docs" / "DOCUMENTATION_INDEX.md"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_github_documentation_files_exist():
    assert README_PATH.exists()
    assert PROJECT_OVERVIEW_PATH.exists()
    assert SETUP_PATH.exists()
    assert DEMO_GUIDE_PATH.exists()
    assert DOCUMENTATION_INDEX_PATH.exists()


def test_readme_includes_project_overview_setup_and_run_sections():
    text = _read(README_PATH)

    assert "# AI Study Buddy" in text
    assert "## Why I Built This" in text
    assert "## Features" in text
    assert "## Tech Stack" in text
    assert "## How It Works" in text
    assert "## Setup" in text
    assert "## Run Locally" in text
    assert "streamlit run app.py" in text
    assert ".\\run.bat" in text


def test_readme_includes_limitations_and_roadmap():
    text = _read(README_PATH)

    assert "## Current Limitations" in text
    assert "## Roadmap" in text
    assert "No authentication" in text
    assert "No browser-driven Streamlit E2E validation yet" in text
    assert "No trained or fine-tuned classifier is implemented" in text


def test_readme_does_not_overclaim_classifier_or_deployment():
    text = _read(README_PATH).lower()

    assert "production deployment is complete" not in text
    assert "production deployed" not in text
    assert "trained classifier implemented" not in text
    assert "fine-tuned classifier implemented" not in text
    assert "implemented trained classifier" not in text
    assert "implemented fine-tuned classifier" not in text
    assert "cloud infrastructure is implemented" not in text


def test_readme_states_benchmark_is_evidence_only_not_runtime_logic():
    text = _read(README_PATH)

    assert "Benchmark datasets are not used as runtime logic" in text
    assert "Benchmark v3 is evaluation evidence only" in text


def test_supporting_docs_have_expected_practical_sections():
    overview = _read(PROJECT_OVERVIEW_PATH)
    setup = _read(SETUP_PATH)
    demo = _read(DEMO_GUIDE_PATH)
    index = _read(DOCUMENTATION_INDEX_PATH)

    assert "## Problem" in overview
    assert "## Solution" in overview
    assert "## Current Status" in overview
    assert "## Prerequisites" in setup
    assert "## Running The App" in setup
    assert "## Troubleshooting" in setup
    assert "## Demo Flow" in demo
    assert "## What Not To Claim" in demo
    assert "## For GitHub Visitors" in index
    assert "## For Technical Reviewers" in index
    assert "## For Academic Or Final Report Work" in index


def test_documentation_index_points_to_key_evidence_docs():
    text = _read(DOCUMENTATION_INDEX_PATH)

    assert "ai_study_buddy_integrated_architecture.md" in text
    assert "answer_evaluation_end_to_end_validation.md" in text
    assert "answer_evaluation_benchmark_freeze.md" in text
    assert "answer_evaluation_integration_design_hardening.md" in text
    assert "final_ai_evaluation_report_plan.md" in text
