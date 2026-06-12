# Documentation Index

This index separates practical GitHub documentation from deeper technical and evidence documents.

## For GitHub Visitors

- [README](../README.md): main project landing page.
- [Project Overview](PROJECT_OVERVIEW.md): short portfolio-style summary.
- [Setup Guide](SETUP.md): local installation, run commands, tests, and troubleshooting.
- [Demo Guide](DEMO_GUIDE.md): walkthrough for demonstrating the app.

## For Technical Reviewers

- [Integrated Architecture](ai_study_buddy_integrated_architecture.md): full current-system architecture after Answer Evaluation integration.
- [End-To-End Validation](answer_evaluation_end_to_end_validation.md): validation of quiz answer evaluation, fallback, persistence, weak-topic behavior, and runtime safety.
- [Benchmark Freeze](answer_evaluation_benchmark_freeze.md): v3 benchmark freeze decision and limitations.
- [Integration Design Hardening](answer_evaluation_integration_design_hardening.md): design constraints used before implementing the adapter integration.
- [Integration Plan](answer_evaluation_integration_plan.md): initial Answer Evaluation integration plan.

## For Academic Or Final Report Work

- [Final AI Evaluation Report Plan](final_ai_evaluation_report_plan.md): planned structure for the final academic report, if present.
- `docs/final_ai_evaluation_report.md`: final report location if it is added later.

## Evidence And Benchmark Notes

- The frozen benchmark v3 is evaluation evidence only.
- The v2 dataset remains a rollback baseline.
- Benchmark artifacts are not runtime dependencies.
- Runtime behavior is documented in the integrated architecture and validated by tests.
