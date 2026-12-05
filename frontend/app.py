import os
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
import requests

from analytics_dashboard import (
    show_analytics_dashboard
)
# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AI Knowledge Platform",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load environment configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

# Backend API configuration
BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).strip().rstrip("/")

AUTH_URL = f"{BACKEND_URL}/api/auth"


# =====================================================
# SESSION STATE
# =====================================================

def initialize_session():

    defaults = {
        "authenticated": False,
        "auth_token": None,
        "username": None,
        "email": None,
        "chat_history": [],
        "conversation_id": None,
        "chat_notice": None,
        "auth_page": "Login"
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


initialize_session()


# =====================================================
# API HELPERS
# =====================================================

def get_auth_headers():

    return {
        "Authorization": f"Token {st.session_state.auth_token}"
    }


def check_backend():

    try:
        response = requests.get(
            f"{BACKEND_URL}/api/health/",
            timeout=5
        )

        if response.status_code == 200:
            return response.json()

        return None

    except requests.RequestException:
        return None


# =====================================================
# AUTHENTICATION FUNCTIONS
# =====================================================

def login_user(username, password):

    try:
        response = requests.post(
            f"{AUTH_URL}/login/",
            json={
                "username": username,
                "password": password
            },
            timeout=15
        )

        result = response.json()

        if response.status_code == 200:

            st.session_state.authenticated = True
            st.session_state.auth_token = result["token"]
            st.session_state.username = result["username"]
            st.session_state.email = result["email"]
            st.session_state.chat_history = []
            st.session_state.conversation_id = None
            st.session_state.chat_notice = None

            return True, result["message"]

        return False, result.get(
            "error",
            str(result)
        )

    except requests.RequestException as error:
        return False, f"Backend connection error: {error}"


def register_user(username, email, password, confirm_password):

    if not username.strip():
        return False, "Please enter a username."

    if not email.strip():
        return False, "Please enter your email."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if password != confirm_password:
        return False, "Passwords do not match."

    try:
        response = requests.post(
            f"{AUTH_URL}/register/",
            json={
                "username": username.strip(),
                "email": email.strip(),
                "password": password
            },
            timeout=15
        )

        result = response.json()

        if response.status_code == 201:

            st.session_state.authenticated = True
            st.session_state.auth_token = result["token"]
            st.session_state.username = result["username"]
            st.session_state.email = result["email"]
            st.session_state.chat_history = []
            st.session_state.conversation_id = None
            st.session_state.chat_notice = None

            return True, result["message"]

        if isinstance(result, dict):
            errors = []

            for field, messages in result.items():
                errors.append(
                    f"{field}: {messages}"
                )

            return False, "\n".join(errors)

        return False, "Registration failed."

    except requests.RequestException as error:
        return False, f"Backend connection error: {error}"


def logout_user():

    try:
        requests.post(
            f"{AUTH_URL}/logout/",
            headers=get_auth_headers(),
            timeout=10
        )

    except requests.RequestException:
        pass

    st.session_state.authenticated = False
    st.session_state.auth_token = None
    st.session_state.username = None
    st.session_state.email = None
    st.session_state.chat_history = []
    st.session_state.conversation_id = None
    st.session_state.chat_notice = None

    st.rerun()


# =====================================================
# LOGIN AND SIGNUP PAGE
# =====================================================

def show_auth_page():

    st.markdown(
        """
        <style>
        .main {
            background-color: #f7f9fc;
        }
        .auth-heading {
            text-align: center;
            font-size: 34px;
            font-weight: 700;
            color: #17365d;
        }
        .auth-subheading {
            text-align: center;
            color: #64748b;
            font-size: 15px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        st.write("")
        st.write("")

        st.markdown(
            '<div class="auth-heading">🧠 AI Knowledge Platform</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="auth-subheading">'
            'Intelligent Knowledge Retrieval and Query Resolution'
            '</div>',
            unsafe_allow_html=True
        )

        st.write("")
        st.divider()

        auth_choice = st.radio(
            "Choose an option",
            ["Login", "Sign Up"],
            horizontal=True,
            key="auth_page"
        )

        if auth_choice == "Login":

            st.subheader("Welcome Back")

            st.write("Log in to access your knowledge workspace.")

            with st.form("login_form"):

                username = st.text_input(
                    "Username",
                    placeholder="Enter your username"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:

                    if not username or not password:
                        st.error(
                            "Please enter both username and password."
                        )

                    else:

                        with st.spinner("Verifying credentials..."):

                            success, message = login_user(
                                username,
                                password
                            )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

        else:

            st.subheader("Create Your Account")

            st.write(
                "Register to start building your knowledge workspace."
            )

            with st.form("signup_form"):

                new_username = st.text_input(
                    "Username",
                    placeholder="Choose a username"
                )

                new_email = st.text_input(
                    "Email Address",
                    placeholder="Enter your email"
                )

                new_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Minimum 8 characters"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password",
                    placeholder="Re-enter your password"
                )

                submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True,
                    type="primary"
                )

                if submitted:

                    with st.spinner("Creating your account..."):

                        success, message = register_user(
                            new_username,
                            new_email,
                            new_password,
                            confirm_password
                        )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

        st.divider()

        st.caption(
            "Secure access to your AI-powered knowledge platform."
        )


# =====================================================
# AUTHENTICATION GATE
# =====================================================

if not st.session_state.authenticated:

    show_auth_page()
    st.stop()


# =====================================================
# MAIN APPLICATION
# =====================================================

backend_status = check_backend()

st.sidebar.title("🧠 AI Knowledge Platform")
st.sidebar.caption("Intelligent Query Resolution System")

st.sidebar.success(
    f"Welcome, {st.session_state.username}!"
)

st.sidebar.caption(
    st.session_state.email or ""
)

if backend_status:
    st.sidebar.success("Backend Connected")
else:
    st.sidebar.error("Backend Disconnected")

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Document Management",
        "AI Chat",
        "Analytics",
        "Settings"
    ]
)

st.sidebar.divider()

if st.sidebar.button(
    "Logout",
    use_container_width=True
):
    logout_user()


# =====================================================
# DASHBOARD
# =====================================================

if page == "Dashboard":

    st.title("AI Knowledge Platform")

    st.subheader(
        "Intelligent Knowledge Retrieval System"
    )

    st.write(
        "Upload knowledge documents and interact "
        "with them using natural language."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Documents", "—")

    with col2:
        st.metric("Queries", "—")

    with col3:
        st.metric("Knowledge Domains", "—")

    st.divider()

    st.subheader("System Status")

    if backend_status:
        st.success(backend_status["message"])
    else:
        st.warning(
            "Django backend is not running. "
            "Start the backend to enable API communication."
        )

    st.subheader("Getting Started")

    st.info(
        "Step 1: Upload knowledge documents.\n\n"
        "Step 2: Process and index documents.\n\n"
        "Step 3: Ask questions using AI Chat.\n\n"
        "Step 4: View AI-generated answers with source citations."
    )


# =====================================================
# DOCUMENT MANAGEMENT
# =====================================================

elif page == "Document Management":

    st.title("Document Management")

    st.write(
        "Upload PDF, DOCX, TXT and CSV documents "
        "to build your knowledge base."
    )

    uploaded_files = st.file_uploader(
        "Choose your documents",
        type=["pdf", "docx", "txt", "csv"],
        accept_multiple_files=True
    )

    if uploaded_files:

        for uploaded_file in uploaded_files:

            st.write(
                f"📄 {uploaded_file.name} "
                f"({uploaded_file.size:,} bytes)"
            )

            if st.button(
                f"Upload {uploaded_file.name}",
                key=f"upload_{uploaded_file.name}"
            ):

                with st.spinner(
                    "Extracting, chunking and indexing document..."
                ):

                    try:

                        response = requests.post(
                            f"{BACKEND_URL}/api/documents/",
                            headers=get_auth_headers(),
                            files={
                                "file": (
                                    uploaded_file.name,
                                    uploaded_file.getvalue(),
                                    uploaded_file.type
                                )
                            },
                            timeout=300
                        )

                        result = response.json()

                        if response.status_code == 201:

                            st.success(
                                result.get(
                                    "message",
                                    "Document uploaded successfully."
                                )
                            )

                            st.json(result.get("ingestion", {}))

                        else:

                            st.error(
                                result.get(
                                    "error",
                                    str(result)
                                )
                            )

                    except requests.RequestException as error:

                        st.error(
                            f"Backend connection error: {error}"
                        )

    st.divider()

    st.subheader("Uploaded Knowledge Base")

    try:

        response = requests.get(
            f"{BACKEND_URL}/api/documents/",
            headers=get_auth_headers(),
            timeout=15
        )

        if response.status_code == 200:

            documents = response.json()

            if documents:

                st.dataframe(
                    documents,
                    use_container_width=True
                )

            else:

                st.info("No documents uploaded yet.")

        elif response.status_code == 401:

            st.error("Your session is invalid. Please log in again.")

        else:

            st.warning(
                f"Unable to retrieve document list: "
                f"{response.status_code}"
            )

    except requests.RequestException:

        st.error("Cannot connect to Django backend.")


# =====================================================
# AI CHAT — QWEN RESPONSE GENERATION
# =====================================================


# =====================================================
# AI CHAT — DOCUMENT-SPECIFIC QWEN RETRIEVAL
# =====================================================

elif page == "AI Chat":

    st.title("AI Knowledge Assistant")
    st.write("Ask questions and continue previous conversations.")

    def api_get(path):
        response = requests.get(
            f"{BACKEND_URL}{path}", headers=get_auth_headers(), timeout=15
        )
        response.raise_for_status()
        return response.json()

    def load_list(path):
        data = api_get(path)
        if isinstance(data, dict):
            data = data.get("results", [])
        if not isinstance(data, list):
            raise ValueError("Unexpected list response.")
        return data

    def show_sources(message):
        for index, source in enumerate(message.get("sources", []), 1):
            with st.expander(f"Source {index}: {source.get('source', 'Unknown')}"):
                st.write("Similarity:", source.get("similarity", "Unavailable"))
                st.write("Chunk:", source.get("chunk_index"))
                if source.get("page_number") is not None:
                    st.write("Page:", source["page_number"])
        if "retrieved_chunks" in message:
            st.caption(f"Retrieved passages: {message['retrieved_chunks']}")
        if message.get("resolved_query"):
            st.caption(f"Resolved query: {message['resolved_query']}")
        if "memory_messages_used" in message:
            st.caption(f"Memory messages used: {message['memory_messages_used']}")

    if st.session_state.chat_notice:
        st.info(st.session_state.chat_notice)
        st.session_state.chat_notice = None

    st.sidebar.divider()
    st.sidebar.subheader("Conversations")
    if st.sidebar.button("+ New Chat", use_container_width=True):
        st.session_state.conversation_id = None
        st.session_state.chat_history = []
        st.rerun()

    try:
        conversations = load_list("/api/conversations/")
    except (requests.RequestException, ValueError):
        conversations = []
        st.sidebar.warning("Unable to load conversations. Check your login and backend.")

    for conversation in conversations:
        cid = str(conversation["id"])
        title = conversation.get("title") or "New Conversation"
        if st.sidebar.button(
            title, key=f"conversation_{cid}", use_container_width=True,
            type="primary" if cid == st.session_state.conversation_id else "secondary"
        ):
            try:
                detail = api_get(f"/api/conversations/{cid}/")
                st.session_state.chat_history = detail["messages"]
                st.session_state.conversation_id = cid
                st.rerun()
            except (requests.RequestException, ValueError, KeyError):
                st.sidebar.error("Unable to open this conversation.")

    try:
        available_documents = load_list("/api/documents/")
    except (requests.RequestException, ValueError):
        st.error("Unable to load documents. Check your login and backend.")
        st.stop()

    document_options = {"All My Documents": None}
    for document in available_documents:
        if document.get("id") and document.get("title") and document.get("status") == "completed":
            did = str(document["id"])
            document_options[f"{document['title']} ({did[:8]})"] = did

    selected_document = st.selectbox(
        "Select Knowledge Source", list(document_options),
        help="The selected source applies to your next question."
    )
    selected_document_id = document_options[selected_document]
    top_k = st.slider("Maximum retrieved passages", 1, 10, 4)
    st.caption("Historical messages are saved in PostgreSQL. Source details are available for new answers in this session.")
    st.divider()

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                show_sources(message)

    prompt = st.chat_input("Ask a question about your knowledge base...")
    if prompt and prompt.strip():
        prompt = prompt.strip()
        with st.chat_message("user"):
            st.write(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Searching documents and generating your answer..."):
                request_data = {"query": prompt, "top_k": top_k}
                if selected_document_id:
                    request_data["document_id"] = selected_document_id
                if st.session_state.conversation_id:
                    request_data["conversation_id"] = st.session_state.conversation_id
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/api/agents/ask/",
                        headers=get_auth_headers(), json=request_data,
                        timeout=(5, 660)
                    )
                    if response.status_code == 200:
                        result = response.json()
                        cid = str(result["conversation_id"])
                        answer = result["answer"]
                        st.session_state.conversation_id = cid
                        st.session_state.chat_history.extend([
                            {"role": "user", "content": prompt},
                            {"role": "assistant", "content": answer,
                             "sources": result.get("sources", []),
                             "retrieved_chunks": result.get("retrieved_chunks", 0),
                             "resolved_query": result.get("resolved_query"),
                             "memory_messages_used": result.get("memory_messages_used", 0)}
                        ])
                        st.rerun()
                    elif response.status_code in (401, 403):
                        st.error("Authentication failed. Please log out and log in again.")
                    else:
                        try:
                            error = response.json().get("error", "Unable to generate an answer.")
                        except (ValueError, AttributeError):
                            error = "Unexpected backend response."
                        st.error(error)
                except requests.Timeout:
                    st.error("Request timed out. Check saved conversations before retrying; the backend may have saved your answer.")
                except (requests.RequestException, ValueError, KeyError):
                    st.error("Unable to complete the request. Check the backend and saved conversations before retrying.")


# =====================================================
# ANALYTICS
# =====================================================

elif page == "Analytics":

    show_analytics_dashboard(
        backend_url=BACKEND_URL,
        headers=get_auth_headers()
    )


# =====================================================
# SETTINGS
# =====================================================

elif page == "Settings":

    st.title("Application Settings")

    st.write("Backend URL:", BACKEND_URL)

    st.write(
        "Logged-in username:",
        st.session_state.username
    )

    st.write(
        "Email:",
        st.session_state.email
    )

    if backend_status:
        st.success("Django API is responding.")
    else:
        st.error("Django API is unavailable.")

    st.info(
        "Your authentication token is held in the "
        "current Streamlit session."
    )
