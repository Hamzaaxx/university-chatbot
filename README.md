# 🎓 University Chatbot – ENSET Mohammedia

An AI-powered university chatbot built to help students get instant answers about courses, schedules, and administrative procedures — available 24/7.

> **Projet Tutoré SGBDR** | Filière : II-CCN | ENSET Mohammedia | 2025-2026

---

## 📋 Table of Contents

- [About](#about)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Database Schema](#database-schema)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)

---

## 🧠 About

Students at ENSET Mohammedia often face difficulties getting quick answers about formations, schedules, administrative procedures, or department contacts. This chatbot provides an intelligent virtual assistant capable of:

- Answering frequently asked questions automatically
- Analyzing uploaded PDF documents
- Persisting conversation history

---

## ✨ Features

- 🤖 **AI-Powered Responses** – Local LLM via Ollama (Llama3), no internet required
- 📄 **PDF Analysis** – Upload and ask questions about any PDF document
- 🔐 **Secure Authentication** – User registration & login with hashed passwords
- 💬 **Conversation History** – All chats saved and retrievable
- 🎨 **Modern UI** – Clean, responsive interface built with Streamlit
- 🔒 **Full Data Privacy** – Everything runs locally, no cloud dependency

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Language** | Python 3.10+ |
| **Backend** | FastAPI |
| **Frontend** | Streamlit |
| **AI Model** | Ollama (Llama3) |
| **Database** | MySQL |
| **Auth** | Passlib (bcrypt) |
| **PDF Parsing** | PyPDF |
| **HTTP Client** | HTTPX |
| **Data Validation** | Pydantic |
| **DB Modeling** | MERISE / PowerAMC |

---

## 🏗️ Architecture

```
┌─────────────────┐       HTTP/REST       ┌─────────────────┐
│   Frontend      │ ───────────────────►  │    Backend      │
│  (Streamlit)    │                       │   (FastAPI)     │
│   Port: 8501    │                       │   Port: 8000    │
└─────────────────┘                       └────────┬────────┘
                                                   │
                              ┌────────────────────┤
                              │                    │
                    ┌─────────▼──────┐   ┌─────────▼──────┐
                    │    MySQL DB    │   │     Ollama     │
                    │  (Persistent  │   │  (AI Model)    │
                    │    Storage)   │   │  Port: 11434   │
                    └───────────────┘   └────────────────┘
```

---

## 🗄️ Database Schema

```
users
├── id (PK)
├── email (unique)
├── password (hashed)
├── first_name
├── last_name
└── created_at

chats
├── id (PK)
├── chat (title)
├── user_id (FK → users)
└── created_at

messages
├── id (PK)
├── message
├── is_assistant (boolean)
├── user_id (FK → users)
├── chat_id (FK → chats)
└── created_at
```

---

## 🚀 Installation

### Prerequisites

- Python 3.10+
- MySQL Server
- [Ollama](https://ollama.ai/) installed

### 1. Clone the repository

```bash
git clone https://github.com/Hamzaaxx/university-chatbot.git
cd university-chatbot
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up MySQL

Create a database and update the connection config in the backend settings file.

### 4. Pull the AI model

```bash
ollama pull llama3
```

### 5. Start all services

```bash
# Terminal 1 – Start Ollama
ollama serve

# Terminal 2 – Start Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 3 – Start Frontend
cd frontend
streamlit run app.py
```

Then open your browser at **http://localhost:8501**

---

## 💡 Usage

1. **Register / Login** with your email and password
2. **Start a new chat** and ask any question about ENSET
3. **Upload a PDF** to ask questions about its content
4. **Browse your chat history** from the sidebar

---

## 📁 Project Structure

```
university-chatbot/
├── Resources/
│   └── Logo.png                # Project logo
├── backend/
│   ├── __pycache__/
│   ├── config.py               # Centralized configuration
│   ├── db.py                   # MySQL connection & pool
│   ├── enset_context.py        # ENSET knowledge base logic
│   ├── enset_data.json         # ENSET static knowledge data
│   ├── main.py                 # FastAPI app & routes
│   └── schemas.py              # Pydantic data models
├── frontend/
│   └── ...                     # Streamlit interface
├── .gitignore
└── requirements.txt
```

---


## 📄 License

This project was developed as part of an academic tutored project at **ENSET Mohammedia**, Université Hassan II de Casablanca.
