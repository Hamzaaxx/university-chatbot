from datetime import datetime

import pytz
import requests
import streamlit as st

# ======================================================
# ⚙️ CONFIGURATION
# ======================================================
API_BASE_URL = "http://localhost:8000"
TIMEZONE = "Africa/Casablanca"

# ======================================================
# 🎨 PAGE CONFIGURATION
# ======================================================
st.set_page_config(
    page_title="ENSET Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ======================================================
# 🧠 SESSION STATE INIT
# ======================================================
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# user_id will come from login (MySQL)
if "user_id" not in st.session_state:
    st.session_state.user_id = None

# track chat_id (for MySQL chats table)
if "chat_id" not in st.session_state:
    st.session_state.chat_id = None

if "prefilled_question" not in st.session_state:
    st.session_state.prefilled_question = None

if "pdf_uploaded" not in st.session_state:
    st.session_state.pdf_uploaded = False

if "pdf_filename" not in st.session_state:
    st.session_state.pdf_filename = None


# ======================================================
# 🔐 AUTH UI (LOGIN / REGISTER)
# ======================================================
def login_page():
    st.title("🔐 ENSET Assistant Login")

    tab1, tab2 = st.tabs(["Login", "Register"])

    # ---------------- LOGIN ----------------
    with tab1:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")

        if st.button("Login", use_container_width=True):
            if not email or not password:
                st.warning("Please enter email and password")
                return

            try:
                res = requests.post(
                    f"{API_BASE_URL}/auth/login",
                    json={"email": email, "password": password},
                    timeout=10,
                ).json()

                if res.get("success"):
                    st.session_state.user_id = res["user_id"]
                    st.session_state.chat_id = None
                    st.session_state.chat_history = []
                    st.success("✅ Logged in successfully")
                    st.rerun()
                else:
                    st.error(res.get("message", "Login failed"))

            except Exception as e:
                st.error(f"Backend error: {e}")

    # ---------------- REGISTER ----------------
    with tab2:
        first_name = st.text_input("First name", key="reg_first_name")
        last_name = st.text_input("Last name", key="reg_last_name")
        email = st.text_input("Email", key="reg_email")
        password = st.text_input("Password", type="password", key="reg_password")

        if st.button("Register", use_container_width=True):
            if not email or not password:
                st.warning("Please enter email and password")
                return

            try:
                res = requests.post(
                    f"{API_BASE_URL}/auth/register",
                    json={
                        "email": email,
                        "password": password,
                        "first_name": first_name,
                        "last_name": last_name,
                    },
                    timeout=10,
                ).json()

                if res.get("success"):
                    st.success("✅ Account created! Now login.")
                else:
                    st.error(res.get("message", "Register failed"))

            except Exception as e:
                st.error(f"Backend error: {e}")


# If not logged in => show login page and stop
if st.session_state.user_id is None:
    login_page()
    st.stop()


# ======================================================
# 🔌 API FUNCTIONS
# ======================================================
def check_pdf_status():
    try:
        response = requests.get(
            f"{API_BASE_URL}/upload/pdf/{st.session_state.user_id}/status", timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            if data.get("has_pdf"):
                st.session_state.pdf_uploaded = True
                st.session_state.pdf_filename = data.get("filename")
            else:
                st.session_state.pdf_uploaded = False
                st.session_state.pdf_filename = None
    except:
        pass


def upload_pdf(file):
    try:
        files = {"file": (file.name, file, "application/pdf")}
        params = {"user_id": st.session_state.user_id}

        response = requests.post(
            f"{API_BASE_URL}/upload/pdf", files=files, params=params, timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            st.session_state.pdf_uploaded = True
            st.session_state.pdf_filename = file.name
            return True, data.get("message", "PDF uploaded")
        else:
            return False, f"Error: {response.status_code}"
    except Exception as e:
        return False, f"Error: {str(e)}"


def delete_pdf():
    try:
        response = requests.delete(
            f"{API_BASE_URL}/upload/pdf/{st.session_state.user_id}", timeout=5
        )
        if response.status_code == 200:
            st.session_state.pdf_uploaded = False
            st.session_state.pdf_filename = None
            return True
    except:
        pass
    return False


def ask_question(question: str):
    try:
        response = requests.post(
            f"{API_BASE_URL}/chat",
            json={
                "question": question,
                "user_id": st.session_state.user_id,
                "chat_id": st.session_state.chat_id,  # ✅ important
            },
            timeout=120,
        )

        if response.status_code == 200:
            return response.json()
        else:
            return {
                "answer": f"Error: {response.status_code}",
                "timestamp": datetime.now().isoformat(),
                "model": "error",
            }
    except Exception as e:
        return {
            "answer": f"Connection error: {str(e)}",
            "timestamp": datetime.now().isoformat(),
            "model": "error",
        }


def load_chat_history():
    try:
        response = requests.get(
            f"{API_BASE_URL}/history/{st.session_state.user_id}",
            params={"limit": 50},
            timeout=5,
        )

        if response.status_code == 200:
            data = response.json()
            return data.get("history", [])
    except:
        pass
    return []


def clear_history():
    # local clear only (and reset MySQL chat session)
    st.session_state.chat_history = []
    st.session_state.chat_id = None


# ======================================================
# 🎨 SIMPLE & CLEAN CSS
# ======================================================
st.markdown(
    """
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .main { background-color: #f7f9fc; }

    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e0e0e0;
    }

    .chat-message {
        padding: 0.75rem 1rem;
        margin: 0.5rem 0;
        border-radius: 12px;
        max-width: 65%;
        animation: fadeIn 0.3s;
        word-wrap: break-word;
    }

    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(5px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .user-message {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        margin-left: auto;
        margin-right: 1rem;
        border-bottom-right-radius: 4px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.1);
    }

    .bot-message {
        background-color: white;
        color: #2d3748;
        border: 1px solid #e2e8f0;
        margin-right: auto;
        margin-left: 1rem;
        border-bottom-left-radius: 4px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.05);
    }

    .simple-title {
        text-align: center;
        padding: 2rem 0;
        font-size: 2rem;
        font-weight: 600;
        color: #2d3748;
    }

    [data-testid="stFileUploader"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border: none;
        border-radius: 12px;
        padding: 1.5rem;
    }

    [data-testid="stFileUploader"] label {
        color: white !important;
        font-weight: 500;
    }

    [data-testid="stFileUploader"] button {
        background-color: white !important;
        color: #667eea !important;
        border: none !important;
        border-radius: 8px !important;
    }

    [data-testid="stFileUploader"] section {
        border: 2px dashed rgba(255,255,255,0.5) !important;
        border-radius: 8px !important;
    }

    [data-testid="stFileUploader"] small {
        color: rgba(255,255,255,0.8) !important;
    }

    .stButton button {
        width: 100%;
        border-radius: 8px;
        border: 1px solid #e2e8f0;
        background-color: white;
        color: #2d3748;
        padding: 0.5rem 1rem;
        transition: all 0.2s;
    }

    .stButton button:hover {
        background-color: #f7fafc;
        border-color: #667eea;
    }

    .badge-pdf {
        background-color: #d1ecf1;
        color: #0c5460;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
        display: inline-block;
        margin: 0.5rem 0;
    }

    .welcome {
        text-align: center;
        padding: 3rem 2rem;
        color: #718096;
    }

    .welcome h1 {
        color: #2d3748;
        font-size: 2rem;
        margin-bottom: 1rem;
    }

    .stChatInput input {
        border-radius: 25px !important;
        border: 2px solid #e2e8f0 !important;
    }

    .stChatInput input:focus {
        border-color: #667eea !important;
    }
</style>
""",
    unsafe_allow_html=True,
)


# ======================================================
# 📌 SIDEBAR
# ======================================================
with st.sidebar:
    st.title("🎓 ENSET Assistant")
    st.caption("Assistant Intelligent")

    st.markdown(f"✅ User ID: **{st.session_state.user_id}**")

    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.user_id = None
        st.session_state.chat_id = None
        st.session_state.chat_history = []
        st.session_state.pdf_uploaded = False
        st.session_state.pdf_filename = None
        st.rerun()

    st.markdown("---")

    # NEW CHAT BUTTON
    if st.button("➕ Nouveau Chat", use_container_width=True, type="primary"):
        clear_history()
        st.rerun()

    st.markdown("---")

    # Check PDF status silently
    check_pdf_status()

    # PDF Upload
    st.subheader("📄 Document PDF")

    if st.session_state.pdf_uploaded:
        st.markdown(
            f'<div class="badge-pdf">📄 {st.session_state.pdf_filename}</div>',
            unsafe_allow_html=True,
        )
        if st.button("🗑️ Supprimer PDF", use_container_width=True):
            if delete_pdf():
                st.success("PDF supprimé")
                st.rerun()
    else:
        pdf_file = st.file_uploader("Charger un PDF", type=["pdf"])
        if pdf_file:
            with st.spinner("Chargement..."):
                success, message = upload_pdf(pdf_file)
                if success:
                    st.success("✓ PDF chargé")
                    st.rerun()
                else:
                    st.error(message)

    st.markdown("---")

    # Quick questions
    st.subheader("💡 Questions rapides")

    questions = {
        "Présentation": "Qu'est-ce que l'ENSET Mohammedia ?",
        "Formations": "Quelles sont les formations ?",
        "Informatique": "Formations en informatique",
        "Admission": "Comment s'inscrire ?",
        "Contact": "Coordonnées de l'ENSET",
    }

    for label, question in questions.items():
        if st.button(f"📌 {label}", use_container_width=True):
            st.session_state.prefilled_question = question
            st.rerun()

    st.markdown("---")

    # History
    st.subheader("🗂️ Historique")

    if st.button("📥 Charger historique", use_container_width=True):
        history = load_chat_history()
        if history:
            st.session_state.chat_history = [
                (h["question"], h["answer"], h["timestamp"][:16])
                for h in reversed(history)
            ]
            st.success(f"✓ {len(history)} messages chargés")
            st.rerun()
        else:
            st.info("Aucun historique trouvé")


# ======================================================
# 💬 MAIN CHAT
# ======================================================
st.markdown(
    '<div class="simple-title">💬 Chat avec ENSET Assistant</div>',
    unsafe_allow_html=True,
)

if not st.session_state.chat_history:
    st.markdown(
        """
    <div class="welcome">
        <h1>👋 Bienvenue!</h1>
        <p>Posez vos questions sur l'ENSET Mohammedia</p>
        <p>Vous pouvez aussi charger un PDF pour l'analyser</p>
    </div>
    """,
        unsafe_allow_html=True,
    )

for user_msg, bot_msg, timestamp in st.session_state.chat_history:
    st.markdown(
        f'<div class="chat-message user-message">{user_msg} 👤</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="chat-message bot-message">🤖 {bot_msg}</div>',
        unsafe_allow_html=True,
    )

question = st.chat_input("💭 Écrivez votre message...")

final_question = None

if st.session_state.prefilled_question:
    final_question = st.session_state.prefilled_question
    st.session_state.prefilled_question = None
elif question:
    final_question = question

if final_question:
    st.markdown(
        f'<div class="chat-message user-message">{final_question} 👤</div>',
        unsafe_allow_html=True,
    )

    time_now = datetime.now(pytz.timezone(TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    with st.spinner("🤖 Assistant réfléchit..."):
        response = ask_question(final_question)

    answer = response.get("answer", "Erreur")

    # ✅ important: save chat_id from backend
    if response.get("chat_id"):
        st.session_state.chat_id = response["chat_id"]

    st.session_state.chat_history.append((final_question, answer, time_now))
    st.rerun()
