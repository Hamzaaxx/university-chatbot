from datetime import datetime

import pytz
import requests
import streamlit as st

# ======================================================
# CONFIGURATION
# ======================================================
API_BASE_URL = "http://localhost:8000"
TIMEZONE = "Africa/Casablanca"

# ======================================================
# PAGE CONFIG
# ======================================================
st.set_page_config(
    page_title="ENSET Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ======================================================
# SESSION STATE
# ======================================================
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "user_name" not in st.session_state:
    st.session_state.user_name = None

if "chat_id" not in st.session_state:
    st.session_state.chat_id = None

if "prefilled_question" not in st.session_state:
    st.session_state.prefilled_question = None

if "pdf_uploaded" not in st.session_state:
    st.session_state.pdf_uploaded = False

if "pdf_filename" not in st.session_state:
    st.session_state.pdf_filename = None


# ======================================================
# API FUNCTIONS
# ======================================================
def load_user_name():
    """Get user first/last name from backend"""
    try:
        r = requests.get(f"{API_BASE_URL}/user/{st.session_state.user_id}", timeout=10)
        if r.status_code == 200:
            data = r.json()
            first = data.get("first_name") or ""
            last = data.get("last_name") or ""
            full = (first + " " + last).strip()
            if full:
                return full
            return data.get("email")  # fallback
    except:
        pass
    return "User"


def check_pdf_status():
    try:
        response = requests.get(
            f"{API_BASE_URL}/upload/pdf/{st.session_state.user_id}/status", timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            st.session_state.pdf_uploaded = bool(data.get("has_pdf"))
            st.session_state.pdf_filename = (
                data.get("filename") if data.get("has_pdf") else None
            )
    except:
        pass


def upload_pdf(file):
    try:
        files = {"file": (file.name, file, "application/pdf")}
        params = {"user_id": st.session_state.user_id}

        response = requests.post(
            f"{API_BASE_URL}/upload/pdf", files=files, params=params, timeout=60
        )

        if response.status_code == 200:
            st.session_state.pdf_uploaded = True
            st.session_state.pdf_filename = file.name
            return True, "PDF uploaded"
        else:
            return False, f"Error: {response.status_code}"
    except Exception as e:
        return False, f"Error: {str(e)}"


def delete_pdf():
    try:
        response = requests.delete(
            f"{API_BASE_URL}/upload/pdf/{st.session_state.user_id}", timeout=10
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
                "chat_id": st.session_state.chat_id,
            },
            timeout=300,
        )
        if response.status_code == 200:
            return response.json()
        return {"answer": f"Error: {response.status_code}"}
    except Exception as e:
        return {"answer": f"Connection error: {str(e)}"}


def clear_history():
    st.session_state.chat_history = []
    st.session_state.chat_id = None


def load_user_chats():
    try:
        r = requests.get(f"{API_BASE_URL}/chats/{st.session_state.user_id}", timeout=10)
        if r.status_code == 200:
            return r.json().get("chats", [])
    except:
        pass
    return []


def load_messages(chat_id: int):
    try:
        r = requests.get(f"{API_BASE_URL}/messages/{chat_id}", timeout=10)
        if r.status_code == 200:
            return r.json().get("messages", [])
    except:
        pass
    return []


# ======================================================
# AUTH UI
# ======================================================
def login_page():
    st.markdown("<h2 style='text-align:center;'>Login</h2>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")

        if st.button("Sign in", use_container_width=True):
            if not email or not password:
                st.warning("Enter email and password")
                return

            try:
                res = requests.post(
                    f"{API_BASE_URL}/auth/login",
                    json={"email": email, "password": password},
                    timeout=10,
                ).json()

                if res.get("success"):
                    st.session_state.user_id = res["user_id"]
                    st.session_state.user_name = load_user_name()  # ✅ NAME HERE
                    st.session_state.chat_id = None
                    st.session_state.chat_history = []
                    st.rerun()
                else:
                    st.error(res.get("message", "Login failed"))

            except Exception as e:
                st.error(f"Backend error: {e}")

    with tab2:
        first_name = st.text_input("First name", key="reg_first_name")
        last_name = st.text_input("Last name", key="reg_last_name")
        email = st.text_input("Email", key="reg_email")
        password = st.text_input("Password", type="password", key="reg_password")

        if st.button("Create account", use_container_width=True):
            if not email or not password:
                st.warning("Enter email and password")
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
                    st.success("Account created. Now login.")
                else:
                    st.error(res.get("message", "Register failed"))

            except Exception as e:
                st.error(f"Backend error: {e}")


if st.session_state.user_id is None:
    login_page()
    st.stop()

# Ensure name exists for already logged users
if not st.session_state.user_name:
    st.session_state.user_name = load_user_name()


# ======================================================
# MODERN CSS + ICONS
# ======================================================
st.markdown(
    """
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">

<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .main { background-color: #f7f9fc; }

    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e6e6e6;
    }

    .sidebar-title {
        font-size: 1.1rem;
        font-weight: 800;
        margin-bottom: 0.5rem;
        color: #111827;
    }

    .section-title {
        font-size: 0.9rem;
        font-weight: 800;
        color: #374151;
        margin-top: 0.8rem;
        margin-bottom: 0.4rem;
    }

    .pill {
        display: inline-block;
        padding: 0.25rem 0.6rem;
        border-radius: 999px;
        background: #eef2ff;
        color: #3730a3;
        font-size: 0.8rem;
        font-weight: 700;
        margin-bottom: 0.6rem;
    }

    .small-muted { color: #6b7280; font-size: 0.85rem; }

    .chat-message {
        padding: 0.75rem 1rem;
        margin: 0.5rem 0;
        border-radius: 14px;
        max-width: 70%;
        animation: fadeIn 0.2s;
        word-wrap: break-word;
        line-height: 1.4;
    }

    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(4px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .user-message {
        background: #111827;
        color: white;
        margin-left: auto;
        margin-right: 0.5rem;
        border-bottom-right-radius: 6px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.08);
    }

    .bot-message {
        background: white;
        color: #111827;
        border: 1px solid #e5e7eb;
        margin-right: auto;
        margin-left: 0.5rem;
        border-bottom-left-radius: 6px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }

    .title-main {
        text-align: center;
        padding: 1.2rem 0 0.2rem 0;
        font-size: 1.7rem;
        font-weight: 900;
        color: #111827;
    }

    .subtitle-main {
        text-align: center;
        color: #6b7280;
        margin-bottom: 1.5rem;
    }
</style>
""",
    unsafe_allow_html=True,
)


# ======================================================
# SIDEBAR
# ======================================================
with st.sidebar:
    st.markdown(
        "<div class='sidebar-title'><i class='fa-solid fa-graduation-cap'></i> ENSET Assistant</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='pill'><i class='fa-solid fa-user'></i> {st.session_state.user_name}</div>",
        unsafe_allow_html=True,
    )

    # ✅ Chats on top
    st.markdown(
        "<div class='section-title'><i class='fa-solid fa-comments'></i> Mes Chats</div>",
        unsafe_allow_html=True,
    )

    chats = load_user_chats()
    if chats:
        for c in chats:
            chat_label = c.get("chat") or "Chat"
            created_at = str(c.get("created_at"))[:16]
            btn_label = f"{chat_label}  |  {created_at}"

            if st.button(btn_label, use_container_width=True, key=f"chat_{c['id_c']}"):
                st.session_state.chat_id = c["id_c"]

                msgs = load_messages(c["id_c"])
                history = []
                temp_user = None

                for m in msgs:
                    if m["is_assistant"] == 0:
                        temp_user = m["message"]
                    else:
                        if temp_user:
                            history.append(
                                (temp_user, m["message"], str(m["created_at"])[:16])
                            )
                            temp_user = None

                st.session_state.chat_history = history
                st.rerun()
    else:
        st.markdown(
            "<div class='small-muted'>Aucun chat trouvé</div>", unsafe_allow_html=True
        )

    # Actions
    st.markdown(
        "<div class='section-title'><i class='fa-solid fa-wand-magic-sparkles'></i> Actions</div>",
        unsafe_allow_html=True,
    )

    if st.button("New chat", use_container_width=True, type="primary"):
        clear_history()
        st.rerun()

    # PDF
    st.markdown(
        "<div class='section-title'><i class='fa-solid fa-file-pdf'></i> PDF</div>",
        unsafe_allow_html=True,
    )
    check_pdf_status()

    if st.session_state.pdf_uploaded:
        st.markdown(
            f"<div class='small-muted'>File: {st.session_state.pdf_filename}</div>",
            unsafe_allow_html=True,
        )
        if st.button("Delete PDF", use_container_width=True):
            if delete_pdf():
                st.success("PDF deleted")
                st.rerun()
    else:
        pdf_file = st.file_uploader("Upload PDF", type=["pdf"])
        if pdf_file:
            with st.spinner("Uploading..."):
                success, msg = upload_pdf(pdf_file)
                if success:
                    st.success("PDF uploaded")
                    st.rerun()
                else:
                    st.error(msg)

    # Quick questions
    st.markdown(
        "<div class='section-title'><i class='fa-solid fa-lightbulb'></i> Quick Questions</div>",
        unsafe_allow_html=True,
    )

    questions = {
        "Présentation": "Qu'est-ce que l'ENSET Mohammedia ?",
        "Formations": "Quelles sont les formations ?",
        "Informatique": "Formations en informatique",
        "Admission": "Comment s'inscrire ?",
        "Contact": "Coordonnées de l'ENSET",
    }

    for label, question in questions.items():
        if st.button(label, use_container_width=True):
            st.session_state.prefilled_question = question
            st.rerun()

    # ✅ LOGOUT INSIDE SIDEBAR (BOTTOM)
    st.markdown("<div style='height: 70px;'></div>", unsafe_allow_html=True)
    st.markdown("<hr/>", unsafe_allow_html=True)

    if st.button("Logout", use_container_width=True):
        st.session_state.user_id = None
        st.session_state.user_name = None
        st.session_state.chat_id = None
        st.session_state.chat_history = []
        st.session_state.pdf_uploaded = False
        st.session_state.pdf_filename = None
        st.rerun()


# ======================================================
# MAIN CHAT
# ======================================================
st.markdown(
    "<div class='title-main'>Chat ENSET Assistant</div>", unsafe_allow_html=True
)
st.markdown(
    "<div class='subtitle-main'>Posez vos questions sur l’ENSET ou analysez un PDF</div>",
    unsafe_allow_html=True,
)

if not st.session_state.chat_history:
    st.info("Start a new conversation by sending a question.")

for user_msg, bot_msg, timestamp in st.session_state.chat_history:
    st.markdown(
        f"<div class='chat-message user-message'>{user_msg}</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='chat-message bot-message'>{bot_msg}</div>", unsafe_allow_html=True
    )

question = st.chat_input("Write your message...")

final_question = None
if st.session_state.prefilled_question:
    final_question = st.session_state.prefilled_question
    st.session_state.prefilled_question = None
elif question:
    final_question = question

if final_question:
    st.markdown(
        f"<div class='chat-message user-message'>{final_question}</div>",
        unsafe_allow_html=True,
    )

    time_now = datetime.now(pytz.timezone(TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    with st.spinner("Assistant is thinking..."):
        response = ask_question(final_question)

    answer = response.get("answer", "Error")

    if response.get("chat_id"):
        st.session_state.chat_id = response["chat_id"]

    st.session_state.chat_history.append((final_question, answer, time_now))
    st.rerun()
