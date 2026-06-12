# Answer Evaluation Datasets

This folder is for small local datasets used to evaluate and later train the Student Answer Evaluation subsystem.

The first target is Computer Science short-answer learning data from the AI Study Buddy workflow:

`question + reference_answer + student_answer -> label, score, diagnosis, missing concepts, feedback`

## Required Fields

- `id`: Stable row identifier.
- `subject`: Subject area, such as `Computer Science`.
- `topic`: Short topic label, such as `Stacks` or `Binary Search`.
- `difficulty`: One of `beginner`, `intermediate`, `advanced`.
- `learning_level`: One of `secondary`, `beginner`, `university_cs`, `advanced`.
- `question`: The quiz or correction question. Must not be empty.
- `reference_answer`: Expected answer from uploaded learning material. Must not be empty.
- `student_answer`: Learner answer. Must not be empty.
- `label`: One of `CORRECT`, `PARTIALLY_CORRECT`, `MISSING_KEY_CONCEPT`, `MISCONCEPTION`, `OFF_TOPIC`, `INCORRECT`.
- `score`: Numeric value from `0.0` to `1.0`.
- `key_concepts`: Expected concepts. Store as a semicolon-separated string, for example `LIFO; push; pop`.
- `missing_concepts`: Missing concepts. Store as a semicolon-separated string, or leave empty when none are missing.
- `misconception_detected`: `true` or `false`.
- `feedback_hint`: Short human-written feedback cue for deterministic feedback or future model targets.

## Optional Fields

- `source_document`: Local source document name or identifier.
- `source_page`: Page number or section identifier.
- `source_type`: Source format, such as `pdf`, `docx`, or `txt`.
- `notes`: Reviewer notes.

## Quality Rules

- Focus first on Computer Science short answers.
- Student answers should usually be 1-3 sentences.
- Include examples for every label: correct, partially correct, missing key concept, misconception, incorrect, and off-topic.
- Keep labels balanced as the dataset grows.
- Do not treat lexical or embedding similarity as the only truth.
- Label student understanding, partial understanding, confusion, missing concepts, and irrelevant answers.
- Keep source-derived reference answers aligned with uploaded material.
- Do not include private learner data or uploaded files in shared datasets.

