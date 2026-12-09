import asyncio
import hashlib
import hmac
import logging
import base64
import os
import re
import secrets
import httpx
from fastapi import FastAPI, HTTPException, Request, Depends, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from pymongo import AsyncMongoClient
from typing import Optional
from dotenv import load_dotenv
from crewai.crews.crew_output import CrewOutput
from bson import ObjectId
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from assignment.crew import Assignment

app = FastAPI(
    title="Student Wellbeing Companion API",
    description="API for student wellbeing conversations and account services.",
)

def parse_csv_env(name: str, default: str) -> list[str]:
    return [
        value.strip().rstrip("/")
        for value in os.getenv(name, default).split(",")
        if value.strip()
    ]


frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
cors_origins = parse_csv_env("CORS_ORIGINS", frontend_url) or [frontend_url]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)

crew_instance = Assignment().crew()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "virtual_psychiatrist")
APP_ENV = os.getenv("APP_ENV", "development").lower()
COOKIE_SECURE = os.getenv(
    "COOKIE_SECURE", "true" if APP_ENV == "production" else "false"
).lower() == "true"
COOKIE_SAMESITE = os.getenv(
    "COOKIE_SAMESITE", "none" if APP_ENV == "production" else "lax"
).lower()
SESSION_MAX_AGE = 60 * 60 * 24 * 7
MAX_AUDIO_BYTES = 10 * 1024 * 1024

client = AsyncMongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db["users"]
chat_collection = db["chat_history"]
sessions_collection = db["sessions"]
password_reset_collection = db["password_reset_tokens"]


@app.get("/health/")
async def health_check():
    return {"status": "ok"}


class User(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)


class RegisterUser(User):
    email: str = Field(
        min_length=5, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )


class ForgotPasswordRequest(BaseModel):
    email: str = Field(
        min_length=5, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class RecoveryEmailRequest(BaseModel):
    email: str = Field(
        min_length=5, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    current_password: str = Field(min_length=8, max_length=128)


class UserPublic(BaseModel):
    id: str
    username: str


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
        dklen=32,
        maxmem=64 * 1024 * 1024,
    )
    return "scrypt$16384$8$1${}${}".format(
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, n, r, p, salt_text, digest_text = encoded.split("$", 5)
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
            maxmem=64 * 1024 * 1024,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


async def send_password_reset_email(recipient: str, reset_url: str) -> None:
    api_key = os.getenv("BREVO_API_KEY")
    sender_email = os.getenv("BREVO_SENDER_EMAIL")
    sender_name = os.getenv("BREVO_SENDER_NAME", "Student Wellbeing Companion")

    if not api_key or not sender_email:
        if os.getenv("APP_ENV", "development").lower() == "production":
            raise RuntimeError("Brevo email delivery is not configured")
        logging.warning("Local password reset link for %s: %s", recipient, reset_url)
        return

    payload = {
        "sender": {"name": sender_name, "email": sender_email},
        "to": [{"email": recipient}],
        "subject": "Reset your Student Wellbeing Companion password",
        "textContent": (
            "We received a request to reset your password. "
            "Use the link below within 30 minutes. If you did not request this, "
            "you can ignore this email.\n\n"
            f"{reset_url}\n"
        ),
    }
    async with httpx.AsyncClient(timeout=20.0) as http:
        response = await http.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={"api-key": api_key, "accept": "application/json"},
            json=payload,
        )
        response.raise_for_status()


def get_simple_conversation_reply(user_message: str) -> Optional[str]:
    normalized = re.sub(r"[^a-z0-9]+", " ", user_message.lower()).strip()
    normalized = re.sub(r"\s+", " ", normalized)

    replies = {
        "hi": "Hi! How can I help?",
        "hello": "Hello! How can I help?",
        "hey": "Hey! What's up?",
        "hi how are you": "Hi! I'm doing well, thanks for asking. How are you?",
        "hello how are you": "Hello! I'm doing well, thanks for asking. How are you?",
        "how are you": "I'm doing well, thanks for asking! How are you?",
        "how are you doing": "I'm doing well, thanks for asking! How are you?",
        "good morning": "Good morning! How can I help?",
        "good afternoon": "Good afternoon! How can I help?",
        "good evening": "Good evening! How can I help?",
        "thanks": "You're welcome!",
        "thank you": "You're welcome!",
        "thanks so much": "You're welcome!",
        "thank you so much": "You're welcome!",
        "okay": "Okay.",
        "ok": "Okay.",
        "alright": "Alright.",
        "got it": "Got it.",
        "sounds good": "Sounds good.",
        "cool": "Cool!",
        "bye": "Goodbye! Take care.",
    }
    return replies.get(normalized)


async def get_chatbot_response(user_id: str, user_message: str) -> str:
    try:
        simple_reply = get_simple_conversation_reply(user_message)
        if simple_reply:
            return simple_reply

        chat_history = await chat_collection.find_one({"user_id": user_id})
        previous_messages = ""

        if chat_history and "messages" in chat_history:
            previous_messages = "\n".join(
                [
                    f"User: {msg['user']}\nBot: {msg['bot']}"
                    for msg in chat_history["messages"][-10:]
                ]
            )

        conversation_context = f"{previous_messages}\nUser: {user_message}\nBot:"

        inputs = {
            "context": conversation_context,
            "user_message": user_message,
            "student_issue": user_message,
        }

        response = await asyncio.to_thread(crew_instance.kickoff, inputs=inputs)

        if isinstance(response, CrewOutput):
            return response.raw

        return str(response)
    except Exception as e:
        logging.exception("Error in chatbot response")
        raise HTTPException(
            status_code=502, detail="Assistant service is unavailable"
        ) from e


@app.post("/register/", response_model=UserPublic)
async def register_user(user: RegisterUser):
    normalized_email = user.email.strip().lower()
    existing_user = await collection.find_one({"username": user.username})
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already taken")
    existing_email = await collection.find_one({"email": normalized_email})
    if existing_email:
        raise HTTPException(status_code=400, detail="Email is already registered")

    hashed_password = await asyncio.to_thread(hash_password, user.password)
    result = await collection.insert_one(
        {
            "username": user.username,
            "email": normalized_email,
            "hashed_password": hashed_password,
        }
    )
    return UserPublic(id=str(result.inserted_id), username=user.username)


@app.post("/forgot-password/", status_code=202)
async def forgot_password(request_data: ForgotPasswordRequest):
    # Always return the same response so callers cannot discover registered emails.
    response_body = {
        "message": "If an account with that email exists, password reset instructions have been sent."
    }
    email = request_data.email.strip().lower()
    user = await collection.find_one({"email": email})
    if not user:
        return response_body

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    user_id = str(user["_id"])

    await password_reset_collection.delete_many({"user_id": user_id})
    await password_reset_collection.insert_one(
        {"token_hash": token_hash, "user_id": user_id, "expires_at": expires_at}
    )

    reset_url = f"{frontend_url}/reset-password?token={quote(raw_token)}"
    try:
        await send_password_reset_email(email, reset_url)
    except Exception:
        # Do not reveal whether an account exists or whether email delivery failed.
        logging.exception("Could not deliver password reset email")
        if os.getenv("APP_ENV", "development").lower() != "production":
            logging.warning("Local password reset link for %s: %s", email, reset_url)
    return response_body


@app.post("/reset-password/")
async def reset_password(request_data: ResetPasswordRequest):
    token_hash = hashlib.sha256(request_data.token.encode("utf-8")).hexdigest()
    reset_record = await password_reset_collection.find_one(
        {
            "token_hash": token_hash,
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }
    )
    if not reset_record:
        raise HTTPException(
            status_code=400, detail="This password reset link is invalid or expired."
        )

    hashed_password = await asyncio.to_thread(hash_password, request_data.new_password)
    await collection.update_one(
        {"_id": ObjectId(reset_record["user_id"])},
        {"$set": {"hashed_password": hashed_password}},
    )
    await password_reset_collection.delete_many({"user_id": reset_record["user_id"]})
    await sessions_collection.delete_many({"user_id": reset_record["user_id"]})
    return {"message": "Password reset successfully. Please log in with your new password."}


@app.post("/login/")
async def login_user(user: User):
    existing_user = await collection.find_one({"username": user.username})

    if not existing_user or not verify_password(
        user.password, existing_user.get("hashed_password", "")
    ):
        raise HTTPException(status_code=400, detail="Invalid username or password")

    user_id = str(existing_user["_id"])
    session_token = secrets.token_urlsafe(32)
    session_hash = hashlib.sha256(session_token.encode("utf-8")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=SESSION_MAX_AGE)
    await sessions_collection.insert_one(
        {
            "token_hash": session_hash,
            "user_id": user_id,
            "expires_at": expires_at,
        }
    )
    response = JSONResponse(content={"message": "Login successful"})
    response.set_cookie(
        key="session_token",
        value=session_token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/",
    )

    return response


@app.post("/logout/")
async def logout_user(request: Request):
    session_token = request.cookies.get("session_token")
    if session_token:
        token_hash = hashlib.sha256(session_token.encode("utf-8")).hexdigest()
        await sessions_collection.delete_one({"token_hash": token_hash})
    response = JSONResponse(content={"message": "Logout successful"})
    response.delete_cookie(
        key="session_token", secure=COOKIE_SECURE, samesite=COOKIE_SAMESITE, path="/"
    )
    return response


async def get_current_user(request: Request):
    session_token = request.cookies.get("session_token")
    if not session_token:
        raise HTTPException(status_code=401, detail="User not authenticated")
    token_hash = hashlib.sha256(session_token.encode("utf-8")).hexdigest()
    session = await sessions_collection.find_one(
        {
            "token_hash": token_hash,
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }
    )
    if not session:
        raise HTTPException(status_code=401, detail="User not authenticated")
    return session["user_id"]


@app.get("/user/")
async def get_current_user_details(user_id: str = Depends(get_current_user)):
    user = await collection.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "email": user.get("email"),
    }


@app.put("/user/recovery-email/")
async def update_recovery_email(
    request_data: RecoveryEmailRequest,
    user_id: str = Depends(get_current_user),
):
    user = await collection.find_one({"_id": ObjectId(user_id)})
    if not user or not verify_password(
        request_data.current_password, user.get("hashed_password", "")
    ):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    email = request_data.email.strip().lower()
    existing_email = await collection.find_one(
        {"email": email, "_id": {"$ne": ObjectId(user_id)}}
    )
    if existing_email:
        raise HTTPException(status_code=400, detail="Email is already registered")

    await collection.update_one({"_id": ObjectId(user_id)}, {"$set": {"email": email}})
    return {"message": "Recovery email saved for this account."}


@app.post("/chat/")
async def chat_with_bot(message: Message, user_id: str = Depends(get_current_user)):
    try:
        bot_response = await get_chatbot_response(user_id, message.text)

        chat_history = await chat_collection.find_one({"user_id": user_id})

        if not chat_history:
            chat_history = {"user_id": user_id, "messages": []}

        message_entry = {"user": message.text, "bot": bot_response}

        chat_history["messages"].append(message_entry)

        await chat_collection.update_one(
            {"user_id": user_id},
            {"$set": {"messages": chat_history["messages"]}},
            upsert=True,
        )

        return {"response": bot_response}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error during chat processing: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/chat/")
async def get_chat_history(user_id: str = Depends(get_current_user)):
    chat_history = await chat_collection.find_one({"user_id": user_id})

    return {
        "user_id": user_id,
        "chat_history": chat_history["messages"] if chat_history else [],
    }


@app.delete("/chat/")
async def delete_chat_history(user_id: str = Depends(get_current_user)):
    await chat_collection.delete_one({"user_id": user_id})
    return {"message": "Chat history deleted."}


@app.post("/transcribe-audio/")
async def transcribe_audio(
    file: UploadFile = File(...), user_id: str = Depends(get_current_user)
):
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503, detail="Audio transcription is not configured"
        )

    mime_type = (file.content_type or "").split(";", 1)[0].strip().lower()
    allowed_types = {
        "audio/webm",
        "audio/ogg",
        "audio/wav",
        "audio/mpeg",
        "audio/mp4",
        "audio/aac",
    }
    if mime_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Unsupported audio format")

    audio_bytes = await file.read(MAX_AUDIO_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Audio file is empty")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio exceeds the 10 MB limit")

    model = os.getenv("GEMINI_TRANSCRIPTION_MODEL", "gemini-3.5-transcribe")
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": "Transcribe the speech in this audio. Return only the spoken words."
                    },
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": base64.b64encode(audio_bytes).decode("ascii"),
                        }
                    },
                ]
            }
        ],
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=60.0) as http:
            response = await http.post(
                url, headers={"x-goog-api-key": api_key}, json=payload
            )
        response.raise_for_status()
        body = response.json()
        parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        transcript = " ".join(part.get("text", "") for part in parts).strip()
        if not transcript:
            raise HTTPException(
                status_code=502, detail="The transcription service returned no text"
            )
        return {"text": transcript}
    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        logging.warning(
            "Gemini transcription request failed with status %s", e.response.status_code
        )
        raise HTTPException(status_code=502, detail="Audio transcription failed") from e
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as e:
        logging.exception("Gemini transcription request failed")
        raise HTTPException(status_code=502, detail="Audio transcription failed") from e


def run():
    import uvicorn

    uvicorn.run("assignment.main:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    run()
