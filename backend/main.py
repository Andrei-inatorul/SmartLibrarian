from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app_dependencies import FRONTEND_URL
from routers import auth, conversations, messages

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Access-Token", "X-Token-Type"],
)

app.include_router(auth.router)
app.include_router(conversations.router)
app.include_router(messages.router)