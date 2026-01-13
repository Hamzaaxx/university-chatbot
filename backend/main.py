import io
from datetime import datetime
from typing import Optional

import PyPDF2
import requests
from config import LLM_MODEL, OLLAMA_URL
from db import get_connection
from enset_context import load_enset_context
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from schemas import (
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    LoginRequest,
    RegisterRequest,
    UploadPDFResponse,
)

# ======================================================
# ✅ FASTAPI APP
# ======================================================
app = FastAPI(
    title="ENSET Assistant API",
    description="API for ENSET Assistant (Ollama + PDF + MySQL login/chat history)",
    version="2.0",
)

# ======================================================
# ✅ CORS
# ======================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for local use
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================================================
# ✅ ENSET DEFAULT CONTEXT
# ======================================================
ENSET_CONTEXT = """.."""

# ======================================================
# ✅ PDF STORAGE IN MEMORY (NO DB)
# ======================================================
pdf_store = {}  # {user_id: {"filename": str, "content": str}}


# ======================================================
# ✅ OLLAMA HELPERS
# ======================================================
def check_ollama_status() -> bool:
    try:
        r = requests.get(OLLAMA_URL, timeout=3)
        return r.status_code in [200, 404]
    except:
        return False


def ask_ollama(question: str, context: str) -> str:
    try:
        payload = {
            "model": LLM_MODEL,
            "prompt": f"CONTEXTE:\n{context}\n\nQUESTION:\n{question}\n\nRÉPONSE:",
            "stream": False,
        }
        response = requests.post(
            f"{OLLAMA_URL}/api/generate", json=payload, timeout=400
        )

        if response.status_code == 200:
            data = response.json()
            return data.get("response", "No response from model")
        return f"Ollama error: {response.status_code}"
    except Exception as e:
        return f"Ollama connection error: {str(e)}"


def get_pdf_context(user_id: int) -> Optional[str]:
    pdf_data = pdf_store.get(str(user_id))
    if pdf_data:
        return pdf_data.get("content")
    return None


# ======================================================
# ✅ AUTH (SIMPLE LOGIN)
# ======================================================
@app.post("/auth/register", tags=["Auth"])
def register(data: RegisterRequest):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        # Check email exists
        cur.execute("SELECT id FROM users WHERE email=%s", (data.email,))
        if cur.fetchone():
            cur.close()
            conn.close()
            return {"success": False, "message": "Email already exists"}

        cur.execute(
            "INSERT INTO users (email, password, first_name, last_name) VALUES (%s,%s,%s,%s)",
            (data.email, data.password, data.first_name, data.last_name),
        )
        conn.commit()
        user_id = cur.lastrowid

        cur.close()
        conn.close()

        return {"success": True, "user_id": user_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MySQL error: {e}")


@app.post("/auth/login", tags=["Auth"])
def login(data: LoginRequest):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute("SELECT id, password FROM users WHERE email=%s", (data.email,))
        user = cur.fetchone()

        cur.close()
        conn.close()

        if not user:
            return {"success": False, "message": "User not found"}

        if user["password"] != data.password:
            return {"success": False, "message": "Wrong password"}

        return {"success": True, "user_id": user["id"]}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MySQL error: {e}")


# ======================================================
# ✅ HEALTH
# ======================================================
@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    ollama_status = "running" if check_ollama_status() else "not running"

    return {
        "status": "healthy",
        "mongodb_status": "disabled",
        "ollama_status": ollama_status,
        "model": LLM_MODEL,
        "timestamp": datetime.now().isoformat(),
    }


# ======================================================
# ✅ CHAT (SAVE INTO MYSQL)
# ======================================================
@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # PDF Context if uploaded
    pdf_context = get_pdf_context(request.user_id)

    if pdf_context:
        context = f"CONTENU DU PDF UPLOADÉ:\n\n{pdf_context}"
    else:
        context = load_enset_context()

    # Ask Ollama
    answer = ask_ollama(request.question, context)
    timestamp = datetime.now().isoformat()

    # Save in MySQL
    chat_id = request.chat_id

    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        # create chat session if no chat_id
        if not chat_id:
            cur.execute(
                "INSERT INTO chats (chat, user_id) VALUES (%s, %s)",
                ("New Chat", request.user_id),
            )
            conn.commit()
            chat_id = cur.lastrowid

        # user message
        cur.execute(
            "INSERT INTO messages (message, is_assistant, user_id, chat_id) VALUES (%s,%s,%s,%s)",
            (request.question, False, request.user_id, chat_id),
        )

        # assistant message
        cur.execute(
            "INSERT INTO messages (message, is_assistant, user_id, chat_id) VALUES (%s,%s,%s,%s)",
            (answer, True, None, chat_id),
        )

        conn.commit()
        cur.close()
        conn.close()

    except Exception as e:
        print(f"⚠️ MySQL saving error: {e}")

    return {
        "answer": answer,
        "timestamp": timestamp,
        "model": LLM_MODEL,
        "chat_id": chat_id,
    }


@app.get("/chats/{user_id}", tags=["Chats"])
def get_user_chats(user_id: int):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT id_c, chat, created_at
            FROM chats
            WHERE user_id = %s
            ORDER BY created_at DESC
        """,
            (user_id,),
        )
        chats = cur.fetchall()

        cur.close()
        conn.close()

        return {"chats": chats}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MySQL error: {e}")


@app.get("/messages/{chat_id}", tags=["Chats"])
def get_chat_messages(chat_id: int):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT message, is_assistant, created_at
            FROM messages
            WHERE chat_id = %s
            ORDER BY created_at ASC
        """,
            (chat_id,),
        )
        messages = cur.fetchall()

        cur.close()
        conn.close()

        return {"messages": messages}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MySQL error: {e}")


@app.get("/user/{user_id}", tags=["Auth"])
def get_user_info(user_id: int):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            "SELECT id, email, first_name, last_name FROM users WHERE id=%s", (user_id,)
        )
        user = cur.fetchone()

        cur.close()
        conn.close()

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        return {
            "id": user["id"],
            "email": user["email"],
            "first_name": user["first_name"],
            "last_name": user["last_name"],
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MySQL error: {e}")


# ======================================================
# ✅ HISTORY (MYSQL)
# ======================================================
@app.get(
    "/history/{user_id}", response_model=ChatHistoryResponse, tags=["Chat History"]
)
async def get_chat_history(user_id: int, limit: int = 50):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT m.message, m.is_assistant, m.created_at
            FROM messages m
            JOIN chats c ON m.chat_id = c.id_c
            WHERE c.user_id = %s
            ORDER BY m.created_at DESC
            LIMIT %s
        """,
            (user_id, limit),
        )

        rows = cur.fetchall()
        cur.close()
        conn.close()

        # Convert into pairs (question, answer)
        history = []
        temp_question = None

        for row in reversed(rows):
            if row["is_assistant"] == 0:
                temp_question = row["message"]
            else:
                if temp_question:
                    history.append(
                        {
                            "user_id": str(user_id),
                            "question": temp_question,
                            "answer": row["message"],
                            "timestamp": row["created_at"].isoformat(),
                            "model": LLM_MODEL,
                        }
                    )
                    temp_question = None

        return {"history": history, "count": len(history)}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MySQL error: {e}")


@app.delete("/history/{user_id}", tags=["Chat History"])
async def clear_chat_history(user_id: int):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            DELETE m FROM messages m
            JOIN chats c ON m.chat_id = c.id_c
            WHERE c.user_id = %s
        """,
            (user_id,),
        )

        cur.execute("DELETE FROM chats WHERE user_id = %s", (user_id,))
        conn.commit()

        cur.close()
        conn.close()

        return {"status": "success", "message": "History deleted"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MySQL error: {e}")


# ======================================================
# ✅ PDF UPLOAD
# ======================================================
@app.post("/upload/pdf", response_model=UploadPDFResponse, tags=["PDF"])
async def upload_pdf(file: UploadFile = File(...), user_id: int = 0):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files allowed")

    try:
        content = await file.read()

        reader = PyPDF2.PdfReader(io.BytesIO(content))
        extracted = ""

        for page in reader.pages:
            extracted += page.extract_text() + "\n"

        pdf_store[str(user_id)] = {
            "filename": file.filename,
            "content": extracted[:15000],  # limit
        }

        return {"message": "PDF uploaded and processed", "filename": file.filename}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF processing error: {e}")


@app.get("/upload/pdf/{user_id}/status", tags=["PDF"])
async def pdf_status(user_id: int):
    data = pdf_store.get(str(user_id))
    if data:
        return {"has_pdf": True, "filename": data["filename"]}
    return {"has_pdf": False}


@app.delete("/upload/pdf/{user_id}", tags=["PDF"])
async def delete_pdf(user_id: int):
    if str(user_id) in pdf_store:
        del pdf_store[str(user_id)]
        return {"status": "success", "message": "PDF deleted"}
    return {"status": "not found", "message": "No PDF found"}
