# Data Model

## Entities

- Student profile.
- Subject.
- Document.
- Document chunk.
- Study session.
- Quiz result.
- Weak topic.

## SQLite Tables

### `student_profiles`

- `id`: integer primary key.
- `name`: text unique.
- `description`: text.

### `subjects`

- `id`: integer primary key.
- `name`: text required.
- `created_at`: text datetime.

### `documents`

- `id`: integer primary key.
- `subject_id`: integer references `subjects.id`.
- `file_name`: text required.
- `file_type`: text in `pdf`, `docx`, `txt`.
- `storage_path`: text required.
- `chunk_count`: integer.
- `processing_status`: text.
- `retrieval_ready`: integer boolean.
- `error_message`: text nullable.
- `created_at`: text datetime.

### `study_sessions`

- `id`: integer primary key.
- `document_id`: integer references `documents.id`.
- `profile_id`: integer references `student_profiles.id`.
- `mode`: text.
- `created_at`: text datetime.

### `quiz_results`

- `id`: integer primary key.
- `document_id`: integer references `documents.id`.
- `profile_id`: integer references `student_profiles.id`.
- `question`: text.
- `expected_answer`: text.
- `student_answer`: text.
- `score`: real.
- `topic`: text.
- `feedback`: text.
- `created_at`: text datetime.

### `weak_topics`

- `id`: integer primary key.
- `document_id`: integer references `documents.id`.
- `profile_id`: integer references `student_profiles.id`.
- `topic`: text.
- `mistake_count`: integer.
- `last_seen_at`: text datetime.

## Relationships

- Subject -> many documents.
- Document -> many study sessions and quiz results.
- Profile -> many sessions, quiz results, weak topics.
- Quiz results -> weak topic updates.

## ChromaDB Metadata

- `document_id`
- `file_name`
- `file_type`
- `chunk_index`
- `subject_id`
- `page_number` when available

## Validation

- Allowed file types: PDF, DOCX, TXT.
- Extracted text cannot be empty.
- `chunk_index` is unique per document.
- `score` range: `0.0` to `1.0`.
- Weak topic labels should be short and document-derived.
