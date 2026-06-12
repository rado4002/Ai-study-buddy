"""Streamlit entry point for AI Study Buddy."""

import json
from pathlib import Path

import streamlit as st

from config import SUPPORTED_FILE_TYPES, UPLOADS_DIR, create_required_directories
from database import get_connection, initialize_database
from models import Document, StudentProfile, Subject
from repositories.document_repository import (
    create_document,
    update_document_chunk_count,
    update_document_processing_state,
)
from repositories.profile_repository import create_profile, get_profile_by_name, list_profiles
from repositories.quiz_repository import (
    get_quiz_results_by_document_and_profile,
    persist_weak_topic_summaries,
    save_quiz_result,
    update_weak_topic_from_incorrect_answer,
)
from repositories.subject_repository import create_subject, list_subjects
from models import QuizResult
from services.chunker import chunk_pages
from services.embeddings import EmbeddingError, embed_texts
from services.lesson_map import LessonMapError, generate_lesson_map
from services.llm import LLMError
from services.quiz import (
    QuizError,
    correct_answer,
    detect_weak_topics,
    generate_focused_review_content,
    generate_grounded_quiz,
    generate_weak_topic_mini_quiz,
)
from services.answer_evaluation.quiz_adapter import evaluate_quiz_answer
from services.rag import RAGError, answer_question, explain_topic
from services.text_extractor import detect_file_type, extract_text_with_pages, validate_supported_file
from services.vector_store import VectorStoreError, add_chunks


UI_TEXT = {
    "en": {
        "language": "Language",
        "subtitle": "Study from your own documents, locally.",
        "current_step": "Current step",
        "step_upload": "Setup and document processing",
        "profile": "Learner profile",
        "secondary": "Secondary School",
        "university": "University CS",
        "subject": "Subject",
        "new_subject": "New subject",
        "create_subject": "Create subject",
        "select_subject": "Select subject",
        "no_subject": "Create a subject before uploading a document.",
        "study_modes": "Study modes",
        "modes_locked": "Lesson map, Q&A, quiz, and review unlock after processing.",
        "header": "Document setup",
        "upload_card": "Upload",
        "upload_help": "Upload a PDF, DOCX, or TXT file.",
        "upload_document": "Upload document",
        "process": "Process document",
        "status": "Processing status",
        "summary": "Document summary",
        "preview": "Chunk preview",
        "selected_profile": "Selected profile",
        "selected_subject": "Selected subject",
        "file_saved": "File saved.",
        "text_extracted": "Text extracted.",
        "chunks_created": "Chunks created.",
        "document_saved": "Document saved.",
        "chunks_embedded": "Chunks embedded.",
        "chunks_stored": "Chunks stored in vector database.",
        "retrieval_ready": "Document is ready for search.",
        "stored_chunk_count": "Chunks stored",
        "success": "Document processed successfully.",
        "ready": "Ready to process.",
        "init_error": "Local app initialization failed.",
        "processing_error": "Processing failed",
        "embedding_error": "Embedding failed",
        "vector_error": "Vector storage failed",
        "no_upload": "Upload a document to begin.",
        "missing_setup": "Select a profile and subject before processing.",
        "document_name": "Document name",
        "file_type": "File type",
        "chunk_count": "Chunk count",
        "first_chunk": "First chunk",
        "lesson_map": "Lesson Map",
        "generate_lesson_map": "Generate lesson map",
        "no_processed_document": "Process a document successfully before generating a lesson map.",
        "generating_lesson_map": "Generating lesson map from your document...",
        "lesson_map_generated": "Lesson map generated.",
        "lesson_map_failure": "Lesson map generation failed",
        "main_topics": "Main topics",
        "key_concepts": "Key concepts",
        "difficult_terms": "Difficult terms",
        "possible_questions": "Possible questions",
        "unexpected_lesson_map": "Lesson map output was not in the expected format.",
        "explanation": "Explanation",
        "explanation_request": "What do you want explained?",
        "explanation_placeholder": "Explain the main lesson or ask for a topic.",
        "generate_explanation": "Generate explanation",
        "no_processed_explanation": "Process a document successfully before generating an explanation.",
        "generating_explanation": "Generating explanation from your document...",
        "explanation_generated": "Explanation generated.",
        "explanation_failure": "Explanation failed",
        "empty_explanation": "Enter something to explain before generating.",
        "quiz_mode": "Quiz Mode",
        "quiz_topic": "Quiz topic",
        "quiz_topic_placeholder": "What should the quiz focus on?",
        "quiz_size": "Quiz size",
        "generate_quiz": "Generate quiz",
        "no_processed_quiz": "Process a document successfully before generating a quiz.",
        "generating_quiz": "Generating quiz from your document...",
        "quiz_generated": "Quiz generated.",
        "quiz_failure": "Quiz generation failed",
        "empty_quiz_topic": "Enter a quiz topic before generating.",
        "question_type": "Type",
        "expected_answer": "Expected answer",
        "difficulty": "Difficulty",
        "skill_tested": "Skill tested",
        "source_relevance": "Source relevance",
        "your_answer": "Your answer",
        "your_answer_placeholder": "Write your answer here.",
        "check_answer": "Check answer",
        "checking_answer": "Checking your answer from the document...",
        "answer_checked": "Answer checked.",
        "correction_failure": "Answer correction failed",
        "empty_quiz_answer": "Write an answer before checking.",
        "correction_feedback": "Correction feedback",
        "correction_status": "Status",
        "what_went_well": "What went well",
        "what_is_missing_or_confused": "Missing or confused",
        "short_explanation": "Short explanation",
        "recommended_next_step": "Recommended next step",
        "diagnostic_notes": "Diagnostic notes",
        "raw_quiz": "Quiz output",
        "review_mode": "Review / Weak Topics",
        "no_review_context": "Process a document and select a learner profile before generating review.",
        "no_saved_quiz_results": "Answer some quiz questions first to generate weak-topic review.",
        "generate_weak_review": "Generate Review from Weak Topics",
        "generating_weak_review": "Generating review from saved quiz corrections...",
        "weak_review_generated": "Weak-topic review generated.",
        "weak_review_failure": "Weak-topic review failed",
        "weak_topics": "Weak topics",
        "weakness_level": "Weakness level",
        "weakness_score": "Weakness score",
        "counts": "Counts",
        "main_confusions": "Main confusions",
        "recommended_focus": "Recommended focus",
        "focused_review": "Focused review",
        "why_it_is_weak": "Why it is weak",
        "key_points": "Key points",
        "example": "Example",
        "common_mistake": "Common mistake",
        "how_to_fix": "How to fix",
        "quick_practice_task": "Quick practice task",
        "mini_quiz": "Mini-quiz",
        "ask_mode": "Ask Mode",
        "question": "Question",
        "question_placeholder": "Ask a question about the processed document.",
        "ask_submit": "Ask",
        "retrieval_not_ready": "Process a document successfully before asking questions.",
        "answering": "Answering from your document...",
        "answer": "Answer",
        "sources": "Sources",
        "source": "Source",
        "no_sources": "No source chunks returned.",
        "answer_failure": "Answer failed",
        "empty_question": "Enter a question before asking.",
    },
    "fr": {
        "language": "Langue",
        "subtitle": "Etudier vos propres documents en local.",
        "current_step": "Etape actuelle",
        "step_upload": "Configuration et traitement du document",
        "profile": "Profil apprenant",
        "secondary": "Secondaire",
        "university": "Universite CS",
        "subject": "Matiere",
        "new_subject": "Nouvelle matiere",
        "create_subject": "Creer la matiere",
        "select_subject": "Choisir une matiere",
        "no_subject": "Creez une matiere avant d'importer un document.",
        "study_modes": "Modes d'etude",
        "modes_locked": "Plan, questions, quiz et revision seront disponibles apres traitement.",
        "header": "Configuration du document",
        "upload_card": "Import",
        "upload_help": "Importez un fichier PDF, DOCX ou TXT.",
        "upload_document": "Importer un document",
        "process": "Traiter le document",
        "status": "Statut du traitement",
        "summary": "Resume du document",
        "preview": "Apercu du segment",
        "selected_profile": "Profil selectionne",
        "selected_subject": "Matiere selectionnee",
        "file_saved": "Fichier enregistre.",
        "text_extracted": "Texte extrait.",
        "chunks_created": "Segments crees.",
        "document_saved": "Document enregistre.",
        "chunks_embedded": "Segments vectorises.",
        "chunks_stored": "Segments enregistres dans la base vectorielle.",
        "retrieval_ready": "Le document est pret pour la recherche.",
        "stored_chunk_count": "Segments enregistres",
        "success": "Document traite avec succes.",
        "ready": "Pret pour le traitement.",
        "init_error": "L'initialisation locale a echoue.",
        "processing_error": "Echec du traitement",
        "embedding_error": "Echec de la vectorisation",
        "vector_error": "Echec du stockage vectoriel",
        "no_upload": "Importez un document pour commencer.",
        "missing_setup": "Selectionnez un profil et une matiere avant le traitement.",
        "document_name": "Nom du document",
        "file_type": "Type de fichier",
        "chunk_count": "Nombre de segments",
        "first_chunk": "Premier segment",
        "lesson_map": "Plan de lecon",
        "generate_lesson_map": "Generer le plan",
        "no_processed_document": "Traitez un document avec succes avant de generer un plan.",
        "generating_lesson_map": "Generation du plan a partir du document...",
        "lesson_map_generated": "Plan genere.",
        "lesson_map_failure": "Echec de la generation du plan",
        "main_topics": "Sujets principaux",
        "key_concepts": "Concepts cles",
        "difficult_terms": "Termes difficiles",
        "possible_questions": "Questions possibles",
        "unexpected_lesson_map": "Le format du plan n'etait pas celui attendu.",
        "explanation": "Explication",
        "explanation_request": "Que voulez-vous expliquer ?",
        "explanation_placeholder": "Expliquez la lecon principale ou demandez un sujet.",
        "generate_explanation": "Generer l'explication",
        "no_processed_explanation": "Traitez un document avec succes avant de generer une explication.",
        "generating_explanation": "Generation de l'explication a partir du document...",
        "explanation_generated": "Explication generee.",
        "explanation_failure": "Echec de l'explication",
        "empty_explanation": "Saisissez un element a expliquer avant de generer.",
        "quiz_mode": "Mode quiz",
        "quiz_topic": "Sujet du quiz",
        "quiz_topic_placeholder": "Sur quoi le quiz doit-il porter ?",
        "quiz_size": "Taille du quiz",
        "generate_quiz": "Generer le quiz",
        "no_processed_quiz": "Traitez un document avec succes avant de generer un quiz.",
        "generating_quiz": "Generation du quiz a partir du document...",
        "quiz_generated": "Quiz genere.",
        "quiz_failure": "Echec de la generation du quiz",
        "empty_quiz_topic": "Saisissez un sujet de quiz avant de generer.",
        "question_type": "Type",
        "expected_answer": "Reponse attendue",
        "difficulty": "Difficulte",
        "skill_tested": "Competence testee",
        "source_relevance": "Lien avec la source",
        "your_answer": "Votre reponse",
        "your_answer_placeholder": "Ecrivez votre reponse ici.",
        "check_answer": "Verifier la reponse",
        "checking_answer": "Verification de votre reponse avec le document...",
        "answer_checked": "Reponse verifiee.",
        "correction_failure": "Echec de la correction",
        "empty_quiz_answer": "Ecrivez une reponse avant de verifier.",
        "correction_feedback": "Retour de correction",
        "correction_status": "Statut",
        "what_went_well": "Ce qui est reussi",
        "what_is_missing_or_confused": "Manquant ou confus",
        "short_explanation": "Courte explication",
        "recommended_next_step": "Prochaine etape",
        "diagnostic_notes": "Notes de diagnostic",
        "raw_quiz": "Sortie du quiz",
        "review_mode": "Revision / points faibles",
        "no_review_context": "Traitez un document et choisissez un profil avant de generer la revision.",
        "no_saved_quiz_results": "Repondez d'abord a quelques questions de quiz pour generer la revision.",
        "generate_weak_review": "Generer la revision des points faibles",
        "generating_weak_review": "Generation de la revision depuis les corrections enregistrees...",
        "weak_review_generated": "Revision des points faibles generee.",
        "weak_review_failure": "Echec de la revision",
        "weak_topics": "Points faibles",
        "weakness_level": "Niveau de faiblesse",
        "weakness_score": "Score de faiblesse",
        "counts": "Comptes",
        "main_confusions": "Confusions principales",
        "recommended_focus": "Priorite conseillee",
        "focused_review": "Revision ciblee",
        "why_it_is_weak": "Pourquoi c'est faible",
        "key_points": "Points cles",
        "example": "Exemple",
        "common_mistake": "Erreur frequente",
        "how_to_fix": "Comment corriger",
        "quick_practice_task": "Exercice rapide",
        "mini_quiz": "Mini-quiz",
        "ask_mode": "Mode questions",
        "question": "Question",
        "question_placeholder": "Posez une question sur le document traite.",
        "ask_submit": "Demander",
        "retrieval_not_ready": "Traitez un document avec succes avant de poser des questions.",
        "answering": "Reponse a partir de votre document...",
        "answer": "Reponse",
        "sources": "Sources",
        "source": "Source",
        "no_sources": "Aucun segment source retourne.",
        "answer_failure": "Echec de la reponse",
        "empty_question": "Saisissez une question avant de demander.",
    },
}

PROFILE_NAMES = {
    "secondary": "Secondary School",
    "university": "University CS",
}

PROFILE_DESCRIPTIONS = {
    "Secondary School": "Simple explanations, short steps, everyday examples.",
    "University CS": "Technical explanations, code-aware examples, deeper reasoning.",
}


class DocumentProcessingError(RuntimeError):
    def __init__(self, message: str, result: dict):
        super().__init__(message)
        self.result = result


def t(key: str) -> str:
    language = st.session_state.get("language", "en")
    return UI_TEXT[language].get(key, UI_TEXT["en"][key])


def initialize_app() -> bool:
    try:
        create_required_directories()
        initialize_database()
        with get_connection() as conn:
            for name, description in PROFILE_DESCRIPTIONS.items():
                create_profile(conn, StudentProfile(id=None, name=name, description=description))
        return True
    except Exception as exc:
        st.error(f"{t('init_error')} {exc}")
        return False


def safe_upload_path(file_name: str) -> Path:
    candidate = UPLOADS_DIR / Path(file_name).name
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while True:
        next_candidate = UPLOADS_DIR / f"{stem}_{counter}{suffix}"
        if not next_candidate.exists():
            return next_candidate
        counter += 1


def process_document(uploaded_file, profile: StudentProfile, subject: Subject) -> dict:
    result = {
        "statuses": [],
        "retrieval_ready": False,
        "stored_chunk_count": 0,
        "language": st.session_state.get("language", "en"),
        "profile": profile.name,
        "subject": subject.name,
    }

    saved_path = safe_upload_path(uploaded_file.name)
    saved_path.write_bytes(uploaded_file.getbuffer())
    result["statuses"].append("file_saved")

    validate_supported_file(saved_path)
    file_type = detect_file_type(saved_path)
    pages = extract_text_with_pages(saved_path)
    result["statuses"].append("text_extracted")

    document_id: int | None = None
    with get_connection() as conn:
        document_id = create_document(
            Document(
                id=None,
                subject_id=subject.id,
                file_name=saved_path.name,
                file_type=file_type,
                storage_path=str(saved_path.relative_to(Path(__file__).resolve().parent)),
                processing_status="extracting",
            ),
            conn=conn,
        )
        chunks = chunk_pages(
            pages=pages,
            document_id=document_id,
            file_name=saved_path.name,
            file_type=file_type,
            subject_id=subject.id,
        )
        result["statuses"].append("chunks_created")
        update_document_chunk_count(document_id, len(chunks), conn=conn)
        update_document_processing_state(document_id, "chunked", False, conn=conn)
        result["statuses"].append("document_saved")

    result.update(
        {
            "document_id": document_id,
            "file_name": saved_path.name,
            "file_type": file_type,
            "chunk_count": len(chunks),
            "first_chunk": chunks[0]["text"][:500],
            "chunks": chunks,
        }
    )

    try:
        embeddings = embed_texts([chunk["text"] for chunk in chunks])
        result["statuses"].append("chunks_embedded")
    except EmbeddingError as exc:
        if document_id is not None:
            with get_connection() as conn:
                update_document_processing_state(
                    document_id,
                    "failed",
                    False,
                    str(exc),
                    conn=conn,
                )
        raise DocumentProcessingError(f"{t('embedding_error')}: {exc}", result) from exc

    try:
        add_chunks(chunks, embeddings)
        result["statuses"].append("chunks_stored")
    except VectorStoreError as exc:
        if document_id is not None:
            with get_connection() as conn:
                update_document_processing_state(
                    document_id,
                    "failed",
                    False,
                    str(exc),
                    conn=conn,
                )
        raise DocumentProcessingError(f"{t('vector_error')}: {exc}", result) from exc

    with get_connection() as conn:
        update_document_processing_state(document_id, "retrieval_ready", True, conn=conn)

    result["stored_chunk_count"] = len(chunks)
    result["retrieval_ready"] = True
    result["statuses"].append("retrieval_ready")
    return result


def sidebar_controls() -> tuple[StudentProfile | None, Subject | None]:
    st.sidebar.title("AI Study Buddy")
    language_label = st.sidebar.selectbox(t("language"), ["English", "Français"])
    st.session_state["language"] = "fr" if language_label == "Français" else "en"
    st.session_state["response_language"] = st.session_state["language"]

    st.sidebar.caption(t("current_step"))
    st.sidebar.write(t("step_upload"))

    with get_connection() as conn:
        profiles = list_profiles(conn)
        profile_label_to_name = {
            t("secondary"): PROFILE_NAMES["secondary"],
            t("university"): PROFILE_NAMES["university"],
        }
        selected_profile_label = st.sidebar.selectbox(t("profile"), list(profile_label_to_name))
        selected_profile = get_profile_by_name(conn, profile_label_to_name[selected_profile_label])

        subjects = list_subjects(conn)
        subject_names = [subject.name for subject in subjects]
        selected_subject_name = (
            st.sidebar.selectbox(t("select_subject"), subject_names)
            if subject_names
            else None
        )
        selected_subject = next(
            (subject for subject in subjects if subject.name == selected_subject_name),
            None,
        )

        new_subject = st.sidebar.text_input(t("new_subject"))
        if st.sidebar.button(t("create_subject"), disabled=not new_subject.strip()):
            subject_id = create_subject(conn, Subject(id=None, name=new_subject.strip()))
            st.session_state["selected_subject_id"] = subject_id
            st.rerun()

    st.sidebar.divider()
    st.sidebar.caption(t("study_modes"))
    st.sidebar.info(t("modes_locked"))
    return selected_profile, selected_subject


def lesson_map_context(document_result: dict | None) -> list[dict] | str:
    if not document_result:
        raise LessonMapError("Lesson map context cannot be empty.")

    chunks = document_result.get("chunks")
    if isinstance(chunks, list) and any(chunk.get("text", "").strip() for chunk in chunks):
        return chunks

    first_chunk = document_result.get("first_chunk", "")
    if isinstance(first_chunk, str) and first_chunk.strip():
        return first_chunk

    raise LessonMapError("Lesson map context cannot be empty.")


def render_lesson_map_output(lesson_map) -> None:
    if isinstance(lesson_map, str):
        st.write(lesson_map)
        return

    if not isinstance(lesson_map, dict):
        st.warning(t("unexpected_lesson_map"))
        st.write(str(lesson_map))
        return

    title = lesson_map.get("title")
    if isinstance(title, str) and title.strip():
        st.markdown(f"**{title.strip()}**")

    sections = (
        ("main_topics", "main_topics"),
        ("key_concepts", "key_concepts"),
        ("difficult_terms", "difficult_terms"),
        ("possible_questions", "possible_questions"),
    )
    has_structured_content = False
    for key, label_key in sections:
        values = lesson_map.get(key)
        if isinstance(values, list) and values:
            has_structured_content = True
            st.markdown(f"**{t(label_key)}**")
            for value in values:
                st.write(f"- {value}")

    if not has_structured_content:
        raw_response = lesson_map.get("raw_response")
        if isinstance(raw_response, str) and raw_response.strip():
            st.write(raw_response)


def render_lesson_map_mode(profile: StudentProfile | None, document_result: dict | None) -> None:
    with st.container(border=True):
        st.subheader(t("lesson_map"))
        retrieval_ready = bool(document_result and document_result.get("retrieval_ready"))
        if not retrieval_ready:
            st.info(t("no_processed_document"))
            return

        if st.button(t("generate_lesson_map")):
            try:
                context = lesson_map_context(document_result)
                with st.spinner(t("generating_lesson_map")):
                    lesson_map = generate_lesson_map(
                        context,
                        student_profile=profile.name if profile else document_result.get("profile"),
                    )
                st.session_state["last_lesson_map"] = lesson_map
                st.session_state["last_lesson_map_document_id"] = document_result.get("document_id")
                st.success(t("lesson_map_generated"))
            except (LessonMapError, LLMError) as exc:
                st.error(f"{t('lesson_map_failure')}: {exc}")
            except Exception as exc:
                st.error(f"{t('lesson_map_failure')}: {exc}")

        if (
            st.session_state.get("last_lesson_map_document_id") == document_result.get("document_id")
            and st.session_state.get("last_lesson_map")
        ):
            render_lesson_map_output(st.session_state["last_lesson_map"])


def render_source_chunks(sources: list[dict], empty_message_key: str = "no_sources") -> None:
    st.markdown(f"**{t('sources')}**")
    if not sources:
        st.info(t(empty_message_key))
        return

    for index, source in enumerate(sources, start=1):
        metadata = source.get("metadata", {})
        label = f"{t('source')} {index}"
        if metadata.get("file_name"):
            label += f" - {metadata['file_name']}"
        with st.expander(label):
            st.write(source.get("text", ""))
            if metadata:
                st.caption(str(metadata))


def render_explanation_mode(profile: StudentProfile | None, document_result: dict | None) -> None:
    with st.container(border=True):
        st.subheader(t("explanation"))
        retrieval_ready = bool(document_result and document_result.get("retrieval_ready"))
        if not retrieval_ready:
            st.info(t("no_processed_explanation"))
            return

        explanation_request = st.text_input(
            t("explanation_request"),
            placeholder=t("explanation_placeholder"),
        )
        if st.button(t("generate_explanation"), disabled=not explanation_request.strip()):
            if not explanation_request.strip():
                st.warning(t("empty_explanation"))
                return
            st.session_state.pop("last_explanation", None)
            st.session_state.pop("last_explanation_document_id", None)
            try:
                with st.spinner(t("generating_explanation")):
                    response = explain_topic(
                        topic=explanation_request,
                        student_profile=profile.name if profile else document_result["profile"],
                        response_language=st.session_state.get("response_language", "en"),
                        document_id=document_result.get("document_id"),
                    )
                st.session_state["last_explanation"] = response
                st.session_state["last_explanation_document_id"] = document_result.get("document_id")
                st.success(t("explanation_generated"))
            except (RAGError, EmbeddingError, VectorStoreError, LLMError) as exc:
                st.error(f"{t('explanation_failure')}: {exc}")
            except Exception as exc:
                st.error(f"{t('explanation_failure')}: {exc}")

        response = st.session_state.get("last_explanation")
        if (
            response
            and st.session_state.get("last_explanation_document_id")
            == document_result.get("document_id")
        ):
            explanation = response.get("explanation")
            if isinstance(explanation, str) and explanation.strip():
                st.write(explanation)
            else:
                st.warning(t("explanation_failure"))
                st.write(str(explanation))
            render_source_chunks(response.get("sources", []))


QUIZ_STATUS_SCORES = {
    "correct": 1.0,
    "partial": 0.5,
    "incorrect": 0.0,
}


def clear_quiz_answer_state(document_id: int | None = None) -> None:
    """Clear stored quiz answer widgets and correction results."""
    prefix = "quiz_answer_"
    scoped_prefix = f"{prefix}{document_id}:" if document_id is not None else prefix
    for key in list(st.session_state.keys()):
        if key.startswith(scoped_prefix):
            st.session_state.pop(key, None)
    st.session_state.pop("quiz_corrections", None)


def clear_review_state() -> None:
    """Clear generated weak-topic review output."""
    st.session_state.pop("last_weak_review", None)
    st.session_state.pop("last_weak_review_document_id", None)
    st.session_state.pop("last_weak_review_profile_id", None)


def correction_feedback_text(correction: dict, question: dict | None = None) -> str:
    """Build a compact text snapshot for SQLite persistence."""
    question = question or {}
    payload = {
        "status": correction.get("status", "incorrect"),
        "question_type": question.get("question_type", ""),
        "difficulty": question.get("difficulty", ""),
        "skill_tested": question.get("skill_tested", ""),
        "source_reference": question.get("source_relevance", ""),
        "source_relevance": question.get("source_relevance", ""),
        "what_went_well": correction.get("what_went_well", ""),
        "what_is_missing_or_confused": correction.get("what_is_missing_or_confused", ""),
        "expected_answer": correction.get("expected_answer", ""),
        "explanation": correction.get("explanation", ""),
        "recommended_next_step": correction.get("recommended_next_step", ""),
        "diagnostic_notes": correction.get("diagnostic_notes", ""),
    }
    return json.dumps(payload, ensure_ascii=True)


def save_answer_correction(
    profile: StudentProfile | None,
    document_result: dict | None,
    question: dict,
    learner_answer: str,
    correction: dict,
) -> None:
    """Persist correction feedback when document and profile ids are available."""
    if not profile or profile.id is None or not document_result or not document_result.get("document_id"):
        return

    status = correction.get("status", "incorrect")
    expected_answer = (
        correction.get("expected_answer")
        or question.get("expected_answer")
        or question.get("answer")
        or ""
    )
    topic = correction.get("topic") or question.get("topic") or question.get("skill_tested") or "Quiz answer"
    result = QuizResult(
        id=None,
        document_id=int(document_result["document_id"]),
        profile_id=int(profile.id),
        question=question.get("question", ""),
        expected_answer=expected_answer,
        student_answer=learner_answer,
        score=QUIZ_STATUS_SCORES.get(status, 0.0),
        topic=topic,
        feedback=correction_feedback_text(correction, question),
    )
    save_quiz_result(result)
    update_weak_topic_from_incorrect_answer(result)


def render_correction_feedback(correction: dict) -> None:
    st.markdown(f"**{t('correction_feedback')}**")
    status = correction.get("status", "incorrect")
    status_text = str(status).title()
    if status == "correct":
        st.success(f"{t('correction_status')}: {status_text}")
    elif status == "partial":
        st.warning(f"{t('correction_status')}: {status_text}")
    else:
        st.error(f"{t('correction_status')}: {status_text}")

    for key, label_key in (
        ("what_went_well", "what_went_well"),
        ("what_is_missing_or_confused", "what_is_missing_or_confused"),
        ("expected_answer", "expected_answer"),
        ("explanation", "short_explanation"),
        ("recommended_next_step", "recommended_next_step"),
        ("diagnostic_notes", "diagnostic_notes"),
    ):
        value = correction.get(key)
        if value:
            st.markdown(f"**{t(label_key)}:** {value}")


def render_quiz_output(
    quiz: dict,
    profile: StudentProfile | None,
    document_result: dict | None,
) -> None:
    questions = quiz.get("questions", [])
    if isinstance(questions, list) and questions:
        corrections = st.session_state.setdefault("quiz_corrections", {})
        for index, question in enumerate(questions, start=1):
            title = question.get("question") or f"Question {index}"
            with st.expander(f"Question {index}: {title}"):
                for key, label_key in (
                    ("question_type", "question_type"),
                    ("expected_answer", "expected_answer"),
                    ("difficulty", "difficulty"),
                    ("skill_tested", "skill_tested"),
                    ("source_relevance", "source_relevance"),
                ):
                    value = question.get(key) or (question.get("answer") if key == "expected_answer" else "")
                    if value:
                        st.markdown(f"**{t(label_key)}:** {value}")
                document_id = document_result.get("document_id") if document_result else "none"
                correction_key = f"{document_id}:{index}"
                answer_key = f"quiz_answer_{correction_key}"
                st.text_area(
                    t("your_answer"),
                    key=answer_key,
                    placeholder=t("your_answer_placeholder"),
                    height=90,
                )
                if st.button(t("check_answer"), key=f"check_answer_{correction_key}"):
                    learner_answer = st.session_state.get(answer_key, "").strip()
                    if not learner_answer:
                        st.warning(t("empty_quiz_answer"))
                    else:
                        try:
                            with st.spinner(t("checking_answer")):
                                try:
                                    correction = evaluate_quiz_answer(
                                        question=question,
                                        student_answer=learner_answer,
                                        student_profile=profile.name if profile else quiz.get("profile", ""),
                                    )
                                except Exception:
                                    correction = correct_answer(
                                        question=question.get("question", ""),
                                        expected_answer=question.get("expected_answer") or question.get("answer"),
                                        student_answer=learner_answer,
                                        context=quiz.get("sources") or (document_result or {}).get("chunks", []),
                                        student_profile=profile.name if profile else quiz.get("profile", ""),
                                    )
                            corrections[correction_key] = correction
                            save_answer_correction(
                                profile,
                                document_result,
                                question,
                                learner_answer,
                                correction,
                            )
                            st.success(t("answer_checked"))
                        except (QuizError, LLMError) as exc:
                            st.error(f"{t('correction_failure')}: {exc}")
                        except Exception as exc:
                            st.error(f"{t('correction_failure')}: {exc}")

                if correction_key in corrections:
                    render_correction_feedback(corrections[correction_key])
        return

    raw_response = quiz.get("raw_response")
    if isinstance(raw_response, str) and raw_response.strip():
        st.markdown(f"**{t('raw_quiz')}**")
        st.write(raw_response)
    else:
        st.warning(t("quiz_failure"))
        st.write(str(quiz))


def render_quiz_mode(profile: StudentProfile | None, document_result: dict | None) -> None:
    with st.container(border=True):
        st.subheader(t("quiz_mode"))
        retrieval_ready = bool(document_result and document_result.get("retrieval_ready"))
        if not retrieval_ready:
            st.info(t("no_processed_quiz"))
            return

        quiz_topic = st.text_input(t("quiz_topic"), placeholder=t("quiz_topic_placeholder"))
        quiz_size = st.selectbox(t("quiz_size"), [3, 5, 7], index=1)
        if st.button(t("generate_quiz"), disabled=not quiz_topic.strip()):
            if not quiz_topic.strip():
                st.warning(t("empty_quiz_topic"))
                return
            try:
                clear_quiz_answer_state(document_result.get("document_id"))
                with st.spinner(t("generating_quiz")):
                    quiz = generate_grounded_quiz(
                        quiz_topic=quiz_topic,
                        student_profile=profile.name if profile else document_result["profile"],
                        question_count=int(quiz_size),
                        document_id=document_result.get("document_id"),
                )
                st.session_state["last_quiz"] = quiz
                st.session_state["last_quiz_document_id"] = document_result.get("document_id")
                st.success(t("quiz_generated"))
            except (QuizError, EmbeddingError, VectorStoreError, LLMError) as exc:
                st.error(f"{t('quiz_failure')}: {exc}")
            except Exception as exc:
                st.error(f"{t('quiz_failure')}: {exc}")

        quiz = st.session_state.get("last_quiz")
        if (
            quiz
            and st.session_state.get("last_quiz_document_id") == document_result.get("document_id")
        ):
            render_quiz_output(quiz, profile, document_result)
            render_source_chunks(quiz.get("sources", []))


def review_context(document_result: dict | None) -> list[dict] | str:
    """Return source context for focused review generation."""
    if not document_result:
        return ""
    chunks = document_result.get("chunks")
    if isinstance(chunks, list) and any(chunk.get("text", "").strip() for chunk in chunks):
        return chunks
    first_chunk = document_result.get("first_chunk", "")
    return first_chunk if isinstance(first_chunk, str) else ""


def build_weak_review_payload(profile: StudentProfile, document_result: dict) -> dict:
    """Build a weak-topic review payload from saved quiz corrections."""
    document_id = int(document_result["document_id"])
    profile_id = int(profile.id)
    quiz_results = get_quiz_results_by_document_and_profile(
        document_id=document_id,
        profile_id=profile_id,
    )
    if not quiz_results:
        return {
            "quiz_results": [],
            "weak_topics": [],
            "focused_review": [],
            "mini_quiz": {"questions": [], "raw_response": ""},
        }

    weak_topics = detect_weak_topics(quiz_results)
    persist_weak_topic_summaries(
        weak_topics,
        document_id=document_id,
        profile_id=profile_id,
    )
    context = review_context(document_result)
    focused_review = generate_focused_review_content(
        weak_topics=weak_topics,
        student_profile=profile.name,
        source_context=context,
        quiz_results=quiz_results,
    )
    mini_quiz = generate_weak_topic_mini_quiz(
        weak_topics=weak_topics,
        review_content=focused_review,
        student_profile=profile.name,
        source_context=context,
    )
    return {
        "quiz_results": quiz_results,
        "weak_topics": weak_topics,
        "focused_review": focused_review,
        "mini_quiz": mini_quiz,
    }


def render_weak_topic_summary(topic: dict) -> None:
    st.markdown(f"**{topic.get('topic', '-') }**")
    st.write(f"{t('weakness_level')}: **{topic.get('weakness_level', '-')}**")
    st.write(f"{t('weakness_score')}: **{topic.get('weakness_score', 0.0)}**")
    st.write(
        f"{t('counts')}: "
        f"{t('correction_status')} correct={topic.get('correct', 0)}, "
        f"partial={topic.get('partial', 0)}, incorrect={topic.get('incorrect', 0)}"
    )
    confusions = topic.get("main_confusions") or []
    if confusions:
        st.markdown(f"**{t('main_confusions')}**")
        for confusion in confusions:
            st.write(f"- {confusion}")
    recommended_focus = topic.get("recommended_focus")
    if recommended_focus:
        st.markdown(f"**{t('recommended_focus')}:** {recommended_focus}")


def render_focused_review_item(review: dict) -> None:
    st.markdown(f"**{review.get('topic_name', '-') }**")
    for key, label_key in (
        ("why_it_is_weak", "why_it_is_weak"),
        ("explanation", "short_explanation"),
        ("example", "example"),
        ("common_mistake", "common_mistake"),
        ("how_to_fix", "how_to_fix"),
        ("practice_task", "quick_practice_task"),
        ("source_reference", "source"),
    ):
        value = review.get(key)
        if value:
            st.markdown(f"**{t(label_key)}:** {value}")

    key_points = review.get("key_points") or []
    if key_points:
        st.markdown(f"**{t('key_points')}**")
        for point in key_points:
            st.write(f"- {point}")


def render_weak_mini_quiz(mini_quiz: dict) -> None:
    questions = mini_quiz.get("questions", [])
    if not questions:
        raw_response = mini_quiz.get("raw_response")
        if raw_response:
            st.info(raw_response)
        return

    st.markdown(f"**{t('mini_quiz')}**")
    for index, question in enumerate(questions, start=1):
        title = question.get("question") or f"Question {index}"
        with st.expander(f"Question {index}: {title}"):
            for key, label_key in (
                ("topic", "quiz_topic"),
                ("question_type", "question_type"),
                ("difficulty", "difficulty"),
                ("expected_answer", "expected_answer"),
                ("source_relevance", "source_relevance"),
            ):
                value = question.get(key)
                if value:
                    st.markdown(f"**{t(label_key)}:** {value}")


def render_weak_review_output(payload: dict) -> None:
    weak_topics = payload.get("weak_topics", [])
    if not weak_topics:
        st.info(t("no_saved_quiz_results"))
        return

    st.markdown(f"**{t('weak_topics')}**")
    for topic in weak_topics:
        with st.expander(str(topic.get("topic", t("weak_topics")))):
            render_weak_topic_summary(topic)

    focused_review = payload.get("focused_review", [])
    if focused_review:
        st.markdown(f"**{t('focused_review')}**")
        for review in focused_review:
            with st.expander(str(review.get("topic_name", t("focused_review")))):
                render_focused_review_item(review)

    render_weak_mini_quiz(payload.get("mini_quiz", {}))


def render_review_mode(profile: StudentProfile | None, document_result: dict | None) -> None:
    with st.container(border=True):
        st.subheader(t("review_mode"))
        document_id = document_result.get("document_id") if document_result else None
        profile_id = profile.id if profile else None
        if not document_id or profile_id is None:
            st.info(t("no_review_context"))
            return

        if st.button(t("generate_weak_review")):
            try:
                with st.spinner(t("generating_weak_review")):
                    payload = build_weak_review_payload(profile, document_result)
                st.session_state["last_weak_review"] = payload
                st.session_state["last_weak_review_document_id"] = document_id
                st.session_state["last_weak_review_profile_id"] = profile_id
                if payload.get("weak_topics"):
                    st.success(t("weak_review_generated"))
                else:
                    st.info(t("no_saved_quiz_results"))
            except (QuizError, LLMError) as exc:
                st.error(f"{t('weak_review_failure')}: {exc}")
            except Exception as exc:
                st.error(f"{t('weak_review_failure')}: {exc}")

        payload = st.session_state.get("last_weak_review")
        if (
            payload
            and st.session_state.get("last_weak_review_document_id") == document_id
            and st.session_state.get("last_weak_review_profile_id") == profile_id
        ):
            render_weak_review_output(payload)


def render_ask_mode(profile: StudentProfile | None, document_result: dict | None) -> None:
    with st.container(border=True):
        st.subheader(t("ask_mode"))
        retrieval_ready = bool(document_result and document_result.get("retrieval_ready"))
        if not retrieval_ready:
            st.info(t("retrieval_not_ready"))
            return

        question = st.text_input(t("question"), placeholder=t("question_placeholder"))
        if st.button(t("ask_submit"), disabled=not question.strip()):
            if not question.strip():
                st.warning(t("empty_question"))
                return
            try:
                with st.spinner(t("answering")):
                    response = answer_question(
                        question=question,
                        student_profile=profile.name if profile else document_result["profile"],
                        response_language=st.session_state.get("response_language", "en"),
                        document_id=document_result.get("document_id"),
                    )
                st.session_state["last_answer"] = response
            except (RAGError, EmbeddingError, VectorStoreError, LLMError) as exc:
                st.error(f"{t('answer_failure')}: {exc}")

        response = st.session_state.get("last_answer")
        if response:
            st.markdown(f"**{t('answer')}**")
            st.write(response["answer"])
            render_source_chunks(response.get("sources", []))


def main() -> None:
    st.set_page_config(page_title="AI Study Buddy", layout="wide")
    st.session_state.setdefault("language", "en")

    if not initialize_app():
        return

    profile, subject = sidebar_controls()

    st.title("AI Study Buddy")
    st.caption(t("subtitle"))

    left, right = st.columns([1.2, 1])

    with left:
        with st.container(border=True):
            st.subheader(t("upload_card"))
            st.write(t("upload_help"))
            st.write(f"{t('selected_profile')}: **{profile.name if profile else '-'}**")
            st.write(f"{t('selected_subject')}: **{subject.name if subject else '-'}**")
            uploaded_file = st.file_uploader(
                t("upload_document"),
                type=SUPPORTED_FILE_TYPES,
                disabled=not profile or not subject,
            )
            can_process = bool(uploaded_file and profile and subject)
            process_clicked = st.button(t("process"), disabled=not can_process)

    result = st.session_state.get("last_document")

    with right:
        with st.container(border=True):
            st.subheader(t("status"))
            if not subject:
                st.info(t("no_subject"))
            elif not uploaded_file:
                st.info(t("no_upload"))
            elif not result:
                st.info(t("ready"))
            else:
                for status_key in result.get("statuses", []):
                    st.write(t(status_key))
                if result.get("retrieval_ready"):
                    st.success(t("retrieval_ready"))

    if process_clicked:
        try:
            result = process_document(uploaded_file, profile, subject)
            st.session_state["last_document"] = result
            st.session_state.pop("last_lesson_map", None)
            st.session_state.pop("last_lesson_map_document_id", None)
            st.session_state.pop("last_explanation", None)
            st.session_state.pop("last_explanation_document_id", None)
            st.session_state.pop("last_quiz", None)
            st.session_state.pop("last_quiz_document_id", None)
            clear_quiz_answer_state()
            clear_review_state()
            st.success(t("success"))
        except DocumentProcessingError as exc:
            st.session_state["last_document"] = exc.result
            st.error(f"{t('processing_error')}: {exc}")
        except Exception as exc:
            st.error(f"{t('processing_error')}: {exc}")

    if result:
        summary, preview = st.columns([1, 1])
        with summary:
            with st.container(border=True):
                st.subheader(t("summary"))
                st.write(f"{t('document_name')}: **{result['file_name']}**")
                st.write(f"{t('file_type')}: **{result['file_type']}**")
                st.write(f"{t('chunk_count')}: **{result['chunk_count']}**")
                st.write(f"{t('stored_chunk_count')}: **{result.get('stored_chunk_count', 0)}**")
        with preview:
            with st.container(border=True):
                st.subheader(t("preview"))
                st.write(result["first_chunk"])

    render_lesson_map_mode(profile, result)
    render_explanation_mode(profile, result)
    render_quiz_mode(profile, result)
    render_review_mode(profile, result)
    render_ask_mode(profile, result)


if __name__ == "__main__":
    main()
