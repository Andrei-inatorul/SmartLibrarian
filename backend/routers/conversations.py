from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from app_dependencies import get_connection, get_current_user_id

router = APIRouter()


class ConversationCreate(BaseModel):
    title: str


class ConversationUpdate(BaseModel):
    title: str


@router.get("/conversations")
def list_conversations(
    user_id: int = Depends(get_current_user_id),
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                c.conversation_id,
                c.title,
                c.last_reply,
                COUNT(m.message_id) AS message_count
            FROM librarian.conversations AS c
            LEFT JOIN librarian.messages AS m
                ON m.conversation_id = c.conversation_id
            WHERE c.user_id = ?
            GROUP BY
                c.conversation_id,
                c.title,
                c.last_reply
            ORDER BY c.last_reply DESC
            """,
            user_id,
        )

        rows = cursor.fetchall()

        return [
            {
                "conversation_id": row.conversation_id,
                "title": row.title,
                "last_reply": row.last_reply,
                "message_count": row.message_count,
            }
            for row in rows
        ]

    finally:
        connection.close()


@router.post("/conversations", status_code=201)
def create_conversation(
    data: ConversationCreate,
    user_id: int = Depends(get_current_user_id),
):
    title = data.title.strip()

    if not title:
        raise HTTPException(
            status_code=422,
            detail="Conversation title cannot be empty",
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO librarian.conversations (
                user_id,
                title
            )
            OUTPUT
                INSERTED.conversation_id,
                INSERTED.user_id,
                INSERTED.title,
                INSERTED.last_reply
            VALUES (?, ?)
            """,
            user_id,
            title,
        )

        conversation = cursor.fetchone()
        connection.commit()

        return {
            "conversation_id": conversation.conversation_id,
            "user_id": conversation.user_id,
            "title": conversation.title,
            "last_reply": conversation.last_reply,
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user_id),
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                conversation_id,
                title,
                last_reply
            FROM librarian.conversations
            WHERE conversation_id = ?
              AND user_id = ?
            """,
            conversation_id,
            user_id,
        )

        conversation = cursor.fetchone()

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found",
            )

        cursor.execute(
            """
            SELECT
                message_id,
                message_text,
                sent_at,
                sent_by
            FROM librarian.messages
            WHERE conversation_id = ?
            ORDER BY sent_at ASC, message_id ASC
            """,
            conversation_id,
        )

        messages = cursor.fetchall()

        return {
            "conversation_id": conversation.conversation_id,
            "title": conversation.title,
            "last_reply": conversation.last_reply,
            "messages": [
                {
                    "message_id": message.message_id,
                    "message_text": message.message_text,
                    "sent_at": message.sent_at,
                    "sent_by": message.sent_by,
                }
                for message in messages
            ],
        }

    finally:
        connection.close()


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user_id),
):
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
            DELETE FROM librarian.messages
            WHERE conversation_id = ?
            """,
            conversation_id,
        )

        cursor.execute(
            """
            DELETE FROM librarian.conversations
            WHERE conversation_id = ?
              AND user_id = ?
            """,
            conversation_id,
            user_id,
        )

        connection.commit()

        return Response(status_code=204)

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


