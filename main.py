from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from typing import Optional
import sys
import os
import requests
import io
from pypdf import PdfReader

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from schemas import QuestionRequest, ChatResponse, HealthResponse, ChatHistoryResponse
from config import MONGO_URI, DB_NAME, OLLAMA_URL, LLM_MODEL
from pymongo import MongoClient

# ======================================================
# 🚀 FastAPI APP
# ======================================================
app = FastAPI(
    title="ENSET Chatbot API",
    description="Ollama-powered chatbot for ENSET Mohammedia with PDF support",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================================================
# 🔌 DATABASE CONNECTION
# ======================================================
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client[DB_NAME]
    enset_collection = db["enset_data"]
    chat_history_collection = db["chat_history"]
    pdf_content_collection = db["pdf_content"]
    client.server_info()
    print("✅ MongoDB connected successfully")
except Exception as e:
    print(f"⚠️ MongoDB connection failed: {e}")
    print("⚠️ App will work without chat history saving")
    db = None
    chat_history_collection = None
    pdf_content_collection = None

# ======================================================
# 📚 IN-MEMORY PDF STORAGE (if no MongoDB)
# ======================================================
pdf_storage = {
    "content": None,
    "filename": None,
    "uploaded_at": None
}

# ======================================================
# 📚 ENSET KNOWLEDGE BASE
# ======================================================
ENSET_CONTEXT = """
ENSET MOHAMMEDIA - BASE DE CONNAISSANCES

ÉTABLISSEMENT:
- Nom: École Normale Supérieure de l'Enseignement Technique (ENSET Mohammedia)
- Type: Établissement public d'enseignement supérieur
- Adresse: Boulevard Hassan II, BP 159 Mohammedia, Maroc
- Téléphones: (212) 5 23 32 22 20 / (212) 5 23 32 35 30
- Fax: (212) 5 23 32 25 46
- Email: eseg@enset-media.ac.ma
- Site web: www.enset-media.ac.ma

FORMATIONS INITIALES:

Cycle Ingénieur:
1. GIL – Génie Industriel et Logistique
2. GMSI – Génie Mécanique des Systèmes Industriels
3. GECSI – Génie Électrique et Contrôle des Systèmes Industriels
4. GEER – Génie Électrique et Énergies Renouvelables
5. GLSID – Génie du Logiciel et des Systèmes Informatiques Distribués
6. II-BDCC – Ingénierie Informatique: Big Data et Cloud Computing
7. II-CCN – Ingénierie Informatique: Cybersécurité et Confiance Numérique

Licence d'Éducation:
- SES-SEG – Enseignement Secondaire en Sciences Économiques et Gestion

Masters:
1. MRMI – Mécanique, Robotique et Matériaux Innovants
2. ICMD – Ingénierie Commerciale et Marketing Digital
3. SDIA – Systèmes Distribués et Intelligence Artificielle
4. TNPEIC – Transformation Numérique des Processus Éducatifs et Ingénierie des Compétences

FORMATIONS CONTINUES:

Licences Professionnelles:
- Gestion: GRH, CVM, GFC, IDF
- Informatique: ACSRI, DWM
- Génie Électrique: GE, GEAI, GEM, GSE, SEI
- Génie Mécanique: GMASI, GMMI, IAA, II, MESI

Masters Professionnels:
1. CGIF – Contrôle de Gestion et Ingénierie Financière
2. II-BDCC – Ingénierie Informatique, Big Data et Cloud Computing
3. SDIA – Science des Données et Intelligence Artificielle
4. GIL – Génie Industriel et Logistique

ADMISSION:
- Cycle Ingénieur: Accessible après classes préparatoires ou concours national
- Pré-candidature: Ouvre généralement jusqu'à fin août
- Documents: Photo, CIN, CV, Relevés de notes S1 et S2
- Contact admission: eseg@enset-media.ac.ma
"""

# ======================================================
# 📄 PDF FUNCTIONS
# ======================================================
def extract_text_from_pdf(pdf_file) -> str:
    """Extract text from PDF file"""
    try:
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text
    except Exception as e:
        return f"Erreur lors de l'extraction du PDF: {str(e)}"

def get_pdf_context(user_id: str) -> Optional[str]:
    """Get PDF context for user"""
    # Try MongoDB first
    if pdf_content_collection is not None:
        try:
            doc = pdf_content_collection.find_one({"user_id": user_id})
            if doc:
                return doc.get("content")
        except:
            pass
    
    # Fallback to in-memory storage
    if pdf_storage["content"]:
        return pdf_storage["content"]
    
    return None

def save_pdf_context(user_id: str, content: str, filename: str):
    """Save PDF context"""
    timestamp = datetime.now().isoformat()
    
    # Try MongoDB first
    if pdf_content_collection is not None:
        try:
            pdf_content_collection.update_one(
                {"user_id": user_id},
                {
                    "$set": {
                        "content": content,
                        "filename": filename,
                        "uploaded_at": timestamp
                    }
                },
                upsert=True
            )
            return True
        except:
            pass
    
    # Fallback to in-memory
    pdf_storage["content"] = content
    pdf_storage["filename"] = filename
    pdf_storage["uploaded_at"] = timestamp
    return True

def clear_pdf_context(user_id: str):
    """Clear PDF context"""
    # Try MongoDB first
    if pdf_content_collection is not None:
        try:
            pdf_content_collection.delete_one({"user_id": user_id})
        except:
            pass
    
    # Clear in-memory
    pdf_storage["content"] = None
    pdf_storage["filename"] = None
    pdf_storage["uploaded_at"] = None

# ======================================================
# 🤖 OLLAMA INTEGRATION
# ======================================================
def check_ollama_status():
    """Check if Ollama is running"""
    try:
        response = requests.get(f"{OLLAMA_URL.replace('/api/generate', '/api/tags')}", timeout=2)
        return response.status_code == 200
    except:
        return False

def ask_ollama(question: str, context: str) -> str:
    """Send question to Ollama and get response"""
    
    if not check_ollama_status():
        return """❌ **Ollama n'est pas démarré!**

Pour utiliser ce chatbot:
1. Ouvrez un nouveau terminal
2. Exécutez: `ollama serve`
3. Rechargez cette page"""

    prompt = f"""Tu es l'assistant officiel de l'ENSET Mohammedia.

CONTEXTE:
{context}

INSTRUCTIONS:
- Réponds UNIQUEMENT en utilisant les informations du contexte ci-dessus
- Si l'information n'est pas dans le contexte, dis que tu ne sais pas
- Sois précis, clair et professionnel
- Réponds en français
- Structure ta réponse avec des points si approprié

QUESTION: {question}

RÉPONSE:"""

    payload = {
        "model": LLM_MODEL,
        "prompt": prompt,
        "temperature": 0.7,
        "num_predict": 512,
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
        
        data = response.json()
        
        if "response" in data and data["response"].strip():
            return data["response"].strip()
        else:
            return "⚠️ Le modèle n'a pas pu générer de réponse. Veuillez reformuler votre question."
            
    except requests.exceptions.Timeout:
        return "❌ Délai d'attente dépassé. Le modèle prend trop de temps à répondre."
    except requests.exceptions.RequestException as e:
        return f"❌ Erreur de connexion à Ollama: {str(e)}"
    except Exception as e:
        return f"❌ Erreur inattendue: {str(e)}"

# ======================================================
# 🔌 API ENDPOINTS
# ======================================================
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": "ENSET Mohammedia Chatbot API with Ollama & PDF Support",
        "version": "1.0.0",
        "model": LLM_MODEL,
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check API health status"""
    mongodb_status = "connected" if db is not None else "disconnected"
    ollama_status = "running" if check_ollama_status() else "not running"
    
    return {
        "status": "healthy",
        "mongodb_status": mongodb_status,
        "ollama_status": ollama_status,
        "model": LLM_MODEL,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: QuestionRequest):
    """Main chat endpoint - answers from ENSET data or uploaded PDF"""
    if not request.question or not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    # Check if user has uploaded PDF
    pdf_context = get_pdf_context(request.user_id)
    
    if pdf_context:
        # Use PDF context
        context = f"CONTENU DU PDF UPLOADÉ:\n\n{pdf_context}"
    else:
        # Use default ENSET context
        context = ENSET_CONTEXT
    
    # Get answer from Ollama
    answer = ask_ollama(request.question, context)
    
    # Generate timestamp
    timestamp = datetime.now().isoformat()
    
    # Save to chat history
    if chat_history_collection is not None:
        try:
            chat_history_collection.insert_one({
                "user_id": request.user_id,
                "question": request.question,
                "answer": answer,
                "timestamp": timestamp,
                "model": LLM_MODEL,
                "used_pdf": bool(pdf_context)
            })
        except Exception as e:
            print(f"⚠️ Failed to save chat history: {e}")
    
    return {
        "answer": answer,
        "timestamp": timestamp,
        "model": LLM_MODEL
    }

@app.post("/upload/pdf", tags=["PDF"])
async def upload_pdf(file: UploadFile = File(...), user_id: str = "anonymous"):
    """Upload and process PDF file"""
    
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    try:
        # Read PDF content
        content = await file.read()
        pdf_file = io.BytesIO(content)
        
        # Extract text
        text = extract_text_from_pdf(pdf_file)
        
        if not text or len(text.strip()) < 50:
            raise HTTPException(status_code=400, detail="PDF appears to be empty or unreadable")
        
        # Save PDF content
        save_pdf_context(user_id, text, file.filename)
        
        return {
            "status": "success",
            "message": "PDF uploaded successfully",
            "filename": file.filename,
            "characters": len(text),
            "preview": text[:200] + "..."
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")

@app.delete("/upload/pdf/{user_id}", tags=["PDF"])
async def delete_pdf(user_id: str):
    """Delete uploaded PDF for user"""
    clear_pdf_context(user_id)
    return {
        "status": "success",
        "message": "PDF deleted successfully"
    }

@app.get("/upload/pdf/{user_id}/status", tags=["PDF"])
async def get_pdf_status(user_id: str):
    """Check if user has uploaded PDF"""
    pdf_context = get_pdf_context(user_id)
    
    if pdf_context:
        filename = pdf_storage.get("filename", "unknown.pdf")
        uploaded_at = pdf_storage.get("uploaded_at", "unknown")
        
        return {
            "has_pdf": True,
            "filename": filename,
            "uploaded_at": uploaded_at,
            "characters": len(pdf_context)
        }
    else:
        return {
            "has_pdf": False
        }

@app.get("/enset/info", tags=["ENSET Info"])
async def get_enset_info():
    """Get general information about ENSET"""
    return {
        "etablissement": "ENSET Mohammedia",
        "nom_complet": "École Normale Supérieure de l'Enseignement Technique",
        "type": "Établissement public d'enseignement supérieur",
        "adresse": "Boulevard Hassan II, BP 159 Mohammedia, Maroc",
        "telephone": ["(212) 5 23 32 22 20", "(212) 5 23 32 35 30"],
        "fax": "(212) 5 23 32 25 46",
        "email": "eseg@enset-media.ac.ma",
        "site_web": "www.enset-media.ac.ma"
    }

@app.get("/history/{user_id}", response_model=ChatHistoryResponse, tags=["Chat History"])
async def get_chat_history(user_id: str, limit: int = 20):
    """Get chat history for a specific user"""
    if chat_history_collection is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        history = list(chat_history_collection.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit))
        
        return {
            "history": history,
            "count": len(history)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching history: {str(e)}")

@app.delete("/history/{user_id}", tags=["Chat History"])
async def clear_chat_history(user_id: str):
    """Clear all chat history for a specific user"""
    if chat_history_collection is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        result = chat_history_collection.delete_many({"user_id": user_id})
        
        return {
            "status": "success",
            "message": f"Deleted {result.deleted_count} messages",
            "deleted_count": result.deleted_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing history: {str(e)}")

# ======================================================
# 🚀 RUN SERVER
# ======================================================
if __name__ == "__main__":
    import uvicorn
    from config import API_HOST, API_PORT
    
    print("=" * 60)
    print("🚀 Starting ENSET Chatbot API Server with Ollama + PDF")
    print("=" * 60)
    print(f"📡 Server: http://{API_HOST}:{API_PORT}")
    print(f"📚 API Docs: http://{API_HOST}:{API_PORT}/docs")
    print(f"🔧 Health Check: http://{API_HOST}:{API_PORT}/health")
    print(f"🤖 Model: {LLM_MODEL}")
    print(f"📄 PDF Support: Enabled")
    print("=" * 60)
    print("\n⚠️  IMPORTANT: Make sure Ollama is running!")
    print("   Run in another terminal: ollama serve")
    print("=" * 60)
    
    uvicorn.run(app, host=API_HOST, port=API_PORT)