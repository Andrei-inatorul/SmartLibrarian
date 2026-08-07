import os
from datetime import datetime, timedelta, timezone

import jwt
import pyodbc
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash

load_dotenv()

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173",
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

JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_TTL = timedelta(hours=1)

if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET is missing from the .env file")

password_hasher = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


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


def create_token(user_id: int):
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + ACCESS_TOKEN_TTL,
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


def get_current_user_id(
    token: str = Depends(oauth2_scheme),
    response: Response = None,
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

        user_id = int(subject)

        if response is not None:
            response.headers["X-Access-Token"] = create_token(user_id)
            response.headers["X-Token-Type"] = "bearer"

        return user_id

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_error

