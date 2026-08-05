from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app_dependencies import create_token, get_connection, get_current_user_id, password_hasher

router = APIRouter()


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/register")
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
            data.username,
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


@router.post("/login")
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


@router.get("/me")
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


