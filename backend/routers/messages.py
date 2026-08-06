from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app_dependencies import get_connection, get_current_user_id
from RAG import ChromaIndexer, RAG

router = APIRouter()

DEFAULT_HISTORY_LIMIT = 20
MAX_HISTORY_LIMIT = 100

_rag: RAG | None = None
_rag_ready = False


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
