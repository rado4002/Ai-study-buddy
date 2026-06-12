# UX/UI Specification

## Screens

- Setup: learner level, subject, document upload.
- Lesson Map: topics, key concepts, difficult terms, suggested questions.
- Explanation: selected topic or text with level-based answer.
- Q&A: question input, answer, source context summary.
- Quiz: generated questions and learner answers.
- Correction: score, feedback, expected answer, topic.
- Review: weak topics and revision suggestions.

## Actions

- Select learner level.
- Create or select subject.
- Upload PDF, DOCX, or TXT.
- Generate lesson map.
- Ask question.
- Request explanation.
- Generate quiz.
- Submit answers.
- Review weak topics.

## Empty States

- No document: ask for supported upload.
- No chunks: require document processing.
- No quiz results: review appears after correction.
- No retrieval context: show insufficient uploaded material message.

## Error States

- Unsupported file: show PDF, DOCX, TXT requirement.
- Empty extraction: ask for readable document.
- Ollama unavailable: show local setup guidance.
- Missing model: show configured model and pull command.
- Processing failure: show concise retry guidance.

## Accessibility

- Use clear headings per mode.
- Keep controls keyboard reachable through Streamlit defaults.
- Do not rely on color alone for status.
- Place feedback near the related action.

## Language

- MVP UI supports English and French labels; selected language is stored for later AI response language control.
