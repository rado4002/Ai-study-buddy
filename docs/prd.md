# Product Requirements

## Goal

Turn uploaded PDF, DOCX, and TXT documents into a local study workflow:

```text
Document -> Lesson Map -> Explanation -> Quiz -> Correction -> Review
```

## Users

- Secondary school learners.
- University CS learners.

## MVP Features

- Learner level selection.
- Subject selection or creation.
- Document upload and local processing.
- Lesson map generation.
- Grounded Q&A from retrieved chunks.
- Level-based explanations.
- Quiz generation.
- Answer correction.
- Weak topic tracking and review.

## User Journey

1. Select learner level and subject.
2. Upload supported document.
3. Process document into chunks and embeddings.
4. Generate lesson map.
5. Study with explanation and Q&A.
6. Complete quiz.
7. Review correction feedback and weak topics.

## Success Criteria

- Supported documents process locally.
- Q&A is based on retrieved document chunks.
- Output style changes by learner level.
- Quiz correction creates weak topic records.
- No paid API or cloud service is required.

## Out Of Scope

- Auth, payment, cloud deployment, mobile app.
- Video, YouTube, OCR, voice assistant.
- Advanced dashboard.
