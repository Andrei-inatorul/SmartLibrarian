import base64
import io
from typing import Literal
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app_dependencies import get_connection, get_current_user_id
from RAG import ChromaIndexer, RAG
from loaders import load_banned_terms, redact_banned_terms

router = APIRouter()

DEFAULT_HISTORY_LIMIT = 20
MAX_HISTORY_LIMIT = 100

_rag: RAG | None = None
_rag_ready = False

try:
    _banned_single_terms, _banned_phrases = load_banned_terms(
        str(Path(__file__).resolve().parent.parent / "banned_words.txt")
    )
except FileNotFoundError:
    _banned_single_terms, _banned_phrases = set(), []


def _sanitize_text(text: str) -> str:
    return redact_banned_terms(text, _banned_single_terms, _banned_phrases)[0]

def _get_rag() -> RAG:
    global _rag, _rag_ready

    if _rag is None:
        _rag = RAG(
            database_path="./chroma_db",
            collection_name="summaries",
        )

    if not _rag_ready:
        indexer = ChromaIndexer(
            database_path="./chroma_db",
            collection_name="summaries",
        )
        indexer.index_summaries("rezumate.json")
        _rag_ready = True

    if _rag is None:
        raise RuntimeError("RAG initialization failed")

    return _rag


class MessageCreate(BaseModel):
    message_text: str
    sent_by: Literal["user", "assistant"]


@router.post(
    "/conversations/{conversation_id}/messages",
    status_code=201,
)
def create_message(
    conversation_id: int,
    data: MessageCreate,
    user_id: int = Depends(get_current_user_id),
):
    message_text = data.message_text.strip()

    if not message_text:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty",
        )

    if data.sent_by != "user":
        raise HTTPException(
            status_code=422,
            detail="Only user messages can be created from this endpoint",
        )

    message_text = _sanitize_text(message_text)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT conversation_id
            FROM librarian.conversations
            WHERE conversation_id = ?
              AND user_id = ?
            """,
            conversation_id,
            user_id,
        )

        if not cursor.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Conversation not found",
            )

        cursor.execute(
            """
            INSERT INTO librarian.messages (
                conversation_id,
                message_text,
                sent_by
            )
            OUTPUT
                INSERTED.message_id,
                INSERTED.conversation_id,
                INSERTED.message_text,
                INSERTED.sent_at,
                INSERTED.sent_by
            VALUES (?, ?, ?)
            """,
            conversation_id,
            message_text,
            data.sent_by,
        )

        message = cursor.fetchone()

        cursor.execute(
            """
            UPDATE librarian.conversations
            SET last_reply = SYSUTCDATETIME()
            WHERE conversation_id = ?
              AND user_id = ?
            """,
            conversation_id,
            user_id,
        )

        connection.commit()

        return {
            "message_id": message.message_id,
            "conversation_id": message.conversation_id,
            "message_text": message.message_text,
            "sent_at": message.sent_at,
            "sent_by": message.sent_by,
        }

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

class TranscribeRequest(BaseModel):
    audio: str


@router.post(
    "/transcribe",
    status_code=200,
)
def transcribe_audio(
        body: TranscribeRequest,
        user_id: int = Depends(get_current_user_id),
):
    rag = _get_rag()

    payload = body.audio.strip()
    if not payload:
        raise HTTPException(status_code=422, detail="Audio payload cannot be empty")

    if "," in payload and payload.lower().startswith("data:"):
        payload = payload.split(",", 1)[1]

    try:
        audio_bytes = base64.b64decode(payload, validate=True)
    except Exception:
        raise HTTPException(status_code=422, detail="Invalid base64 audio payload")

    if not audio_bytes:
        raise HTTPException(status_code=422, detail="Decoded audio is empty")

    audio_file = io.BytesIO(audio_bytes)
    audio_file.name = "audio.wav"

    try:
        transcribed_audio = rag.openai_client.audio.transcriptions.create(
            model="gpt-transcribe",
            file=audio_file,
        )
    except Exception as error:
        print(f"[ERROR] Transcription failed: {error}", flush=True)
        raise HTTPException(status_code=503, detail="Transcription service unavailable")

    text = getattr(transcribed_audio, "text", "").strip()
    if not text:
        raise HTTPException(status_code=502, detail="Transcription returned empty text")

    return text

@router.post(
    "/conversations/{conversation_id}/answer",
    status_code=201,
)
def get_answer(
    conversation_id: int,
    top_k: int = Query(default=3, ge=1, le=10),
    history_limit: int = Query(default=DEFAULT_HISTORY_LIMIT, ge=1, le=MAX_HISTORY_LIMIT),
    user_id: int = Depends(get_current_user_id),
):
    read_connection = get_connection()

    try:
        cursor = read_connection.cursor()

        cursor.execute(
            """
            SELECT conversation_id
            FROM librarian.conversations
            WHERE conversation_id = ?
              AND user_id = ?
            """,
            conversation_id,
            user_id,
        )

        if not cursor.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Conversation not found",
            )

        cursor.execute(
            """
            SELECT message_id, message_text, sent_by
            FROM librarian.messages
            WHERE conversation_id = ?
            ORDER BY sent_at ASC, message_id ASC
            """,
            conversation_id,
        )
        rows = cursor.fetchall()

    finally:
        read_connection.close()

    if not rows:
        raise HTTPException(
            status_code=409,
            detail="No user message found in conversation",
        )

    last_message = rows[-1]
    if last_message.sent_by != "user":
        raise HTTPException(
            status_code=409,
            detail="Last message must be from user before requesting an answer",
        )

    user_query = str(last_message.message_text).strip()
    if not user_query:
        raise HTTPException(
            status_code=422,
            detail="Last user message is empty",
        )

    history_rows = rows[-history_limit:]
    conversation_history = "\n".join(
        f"{row.sent_by}: {row.message_text}" for row in history_rows
    )

    try:
        rag = _get_rag()
        assistant_text = rag.answer(
            query=user_query,
            conversation_history=conversation_history,
            top_k=top_k,
        ).strip()
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="RAG service is unavailable",
        )

    if not assistant_text:
        raise HTTPException(
            status_code=502,
            detail="RAG returned an empty response",
        )

    write_connection = get_connection()

    try:
        cursor = write_connection.cursor()

        cursor.execute(
            """
            INSERT INTO librarian.messages (
                conversation_id,
                message_text,
                sent_by
            )
            OUTPUT
                INSERTED.message_id,
                INSERTED.conversation_id,
                INSERTED.message_text,
                INSERTED.sent_at,
                INSERTED.sent_by
            VALUES (?, ?, ?)
            """,
            conversation_id,
            assistant_text,
            "assistant",
        )
        assistant_message = cursor.fetchone()

        cursor.execute(
            """
            UPDATE librarian.conversations
            SET last_reply = SYSUTCDATETIME()
            WHERE conversation_id = ?
              AND user_id = ?
            """,
            conversation_id,
            user_id,
        )

        write_connection.commit()

        return {
            "conversation_id": conversation_id,
            "in_reply_to_message_id": last_message.message_id,
            "history_messages_used": len(history_rows),
            "message_id": assistant_message.message_id,
            "message_text": assistant_message.message_text,
            "sent_at": assistant_message.sent_at,
            "sent_by": assistant_message.sent_by,
        }

    except HTTPException:
        write_connection.rollback()
        raise

    except Exception:
        write_connection.rollback()
        raise

    finally:
        write_connection.close()
