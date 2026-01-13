from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str
    password: str
    first_name: str | None = None
    last_name: str | None = None


class LoginRequest(BaseModel):
    email: str
    password: str


class ChatRequest(BaseModel):
    user_id: int
    question: str
    chat_id: Optional[int] = None


class QuestionRequest(BaseModel):
    """Request model for chat questions"""

    question: str = Field(..., description="The question to ask", min_length=1)
    user_id: Optional[str] = Field(default="anonymous", description="User identifier")

    class Config:
        json_schema_extra = {
            "example": {
                "question": "Quelles sont les formations initiales ?",
                "user_id": "user_123",
            }
        }


class ChatResponse(BaseModel):
    """Response model for chat answers"""

    answer: str = Field(..., description="The answer to the question")
    timestamp: str = Field(..., description="ISO format timestamp")
    model: str = Field(..., description="LLM model used")
    chat_id: Optional[int] = Field(None, description="Chat session id")

    class Config:
        json_schema_extra = {
            "example": {
                "answer": "Voici les formations initiales...",
                "timestamp": "2025-01-15T10:30:00",
                "model": "phi3",
                "chat_id": 1,
            }
        }


class HealthResponse(BaseModel):
    """Response model for health check"""

    status: str = Field(..., description="Overall system status")
    mongodb_status: str = Field(..., description="MongoDB connection status")
    ollama_status: str = Field(..., description="Ollama service status")
    model: str = Field(..., description="LLM model being used")
    timestamp: str = Field(..., description="ISO format timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "mongodb_status": "connected",
                "ollama_status": "running",
                "model": "phi3",
                "timestamp": "2025-01-15T10:30:00",
            }
        }


class ChatHistoryItem(BaseModel):
    """Single chat history item"""

    user_id: str
    question: str
    answer: str
    timestamp: str
    model: Optional[str] = "phi3"


class ChatHistoryResponse(BaseModel):
    """Response model for chat history"""

    history: List[Dict[str, Any]] = Field(..., description="List of chat messages")
    count: int = Field(..., description="Number of messages returned")

    class Config:
        json_schema_extra = {
            "example": {
                "history": [
                    {
                        "user_id": "user_123",
                        "question": "Qu'est-ce que l'ENSET ?",
                        "answer": "L'ENSET est...",
                        "timestamp": "2025-01-15T10:30:00",
                        "model": "phi3",
                    }
                ],
                "count": 1,
            }
        }


class UploadPDFResponse(BaseModel):
    message: str = Field(..., description="Status message")
    filename: str = Field(..., description="Uploaded PDF file name")
