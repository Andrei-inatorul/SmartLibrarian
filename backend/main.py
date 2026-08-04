import os
from datetime import datetime, timedelta, timezone

import jwt
import pyodbc
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel

load_dotenv()
app = FastAPI()

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_DRIVER = os.getenv(
    "DB_DRIVER",
    "ODBC Driver 18 for SQL Server",
)

DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_TRUST_CERTIFICATE = os.getenv(
    "DB_TRUST_CERTIFICATE",
    "no",
)

def resolve_sql_server_driver() -> str:
    configured_driver = DB_DRIVER.strip()
    installed_drivers = pyodbc.drivers()

    if configured_driver in installed_drivers:
        return configured_driver

    fallback_drivers = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "SQL Server",
    ]

    for driver in fallback_drivers:
        if driver in installed_drivers:
            return driver

    raise RuntimeError(
        "No compatible SQL Server ODBC driver is installed. "
        f"Configured driver: {configured_driver}. "
        f"Installed drivers: {installed_drivers}"
    )


def build_connection_string() -> str:
    driver = resolve_sql_server_driver()
    return (
        f"DRIVER={{{driver}}};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        f"UID={DB_USER};"
        f"PWD={DB_PASSWORD};"
        f"TrustServerCertificate={DB_TRUST_CERTIFICATE};"
    )

def get_connection():
    return pyodbc.connect(build_connection_string())


JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"

if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is missing from the .env file")

password_hasher = PasswordHash.recommended()

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str

class LoginRequest(BaseModel):
    username: str
    password: str
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
def create_token(user_id: int):
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


@app.post("/register")
def register(data: RegisterRequest):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT user_id FROM librarian.users WHERE email = ?",
            data.email.lower(),
        )

        if cursor.fetchone():
            raise HTTPException(
                status_code=400,
                detail="Email already exists",
            )
        cursor = connection.cursor()
        cursor.execute(
            "SELECT user_id FROM librarian.users WHERE username = ?",
            data.username
        )
        if cursor.fetchone():
            raise HTTPException(
                status_code=400,
                detail="username already in use",
            )


        hashed_password = password_hasher.hash(data.password)

        cursor.execute(
            """
            INSERT INTO librarian.users (username, email, password_hash)
            VALUES (?, ?, ?)
            """,
            data.username,
            data.email.lower(),
            hashed_password,
        )

        connection.commit()

        return {"message": "User created"}

    finally:
        connection.close()


def get_current_user_id(
    token: str = Depends(oauth2_scheme),
) -> int:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )

        subject = payload.get("sub")

        if subject is None:
            raise credentials_error

        return int(subject)

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_error

@app.post("/login")
def login(data: LoginRequest):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT user_id, password_hash
            FROM librarian.users
            WHERE username = ?
            """,
            data.username,
        )

        user = cursor.fetchone()

    finally:
        connection.close()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    if not password_hasher.verify(
        data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    return {
        "access_token": create_token(user.user_id),
        "token_type": "bearer",
    }


@app.get("/me")
def get_current_user(
    user_id: int = Depends(get_current_user_id),
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT user_id, username, email
            FROM librarian.users
            WHERE user_id = ?
            """,
            user_id,
        )

        user = cursor.fetchone()

    finally:
        connection.close()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return {
        "user_id": user.user_id,
        "username": user.username,
        "email": user.email,
    }

class ConversationCreate(BaseModel):
    title: str


class ConversationUpdate(BaseModel):
    title: str

from typing import Literal
class MessageCreate(BaseModel):
    message_text: str
    sent_by: Literal["user", "assistant"]

@app.get("/conversations")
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

@app.post("/conversations", status_code=201)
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

@app.get("/conversations/{conversation_id}")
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

@app.post(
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

