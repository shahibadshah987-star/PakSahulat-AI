import sys
from io import BytesIO
from gtts import gTTS
import hashlib
import json
from pathlib import Path
import streamlit as st
import time
import re
import streamlit.components.v1 as components
from collections.abc import Iterator

# Allow importing from src/
sys.path.append(str(Path(__file__).parent / "src"))

from agent_graph import graph, transcribe_audio
from memory_manager import (
    authenticate_user,
    get_recent_turns,
    get_session_messages,
    get_user_facts,
    register_user,
    save_feedback,
)
st.set_page_config(
    page_title="PakSahulat AI — Sarkari Kaam Asaan",
    page_icon="🇵🇰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom Emerald & Gold Civic UI Styling ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600&family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    .stApp {
        background-color: #0b1914;
        color: #eef5f1;
        font-family: 'Plus Jakarta Sans', 'Noto Nastaliq Urdu', sans-serif;
    }

    section[data-testid="stSidebar"] {
        background-color: #07291c;
        border-right: 1px solid rgba(212, 175, 55, 0.28);
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #e6c665 !important;
        font-family: 'Plus Jakarta Sans', sans-serif;
        letter-spacing: 0.3px;
    }
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stMarkdown p {
        color: #d6e6de !important;
    }
    section[data-testid="stSidebar"] input {
        background-color: #0d3827 !important;
        color: #ffffff !important;
        border: 1px solid rgba(212, 175, 55, 0.35) !important;
        border-radius: 8px !important;
    }

    .hero-banner {
        background: linear-gradient(135deg, #073b27 0%, #0b4f35 55%, #062c1d 100%);
        border: 1px solid rgba(212, 175, 55, 0.45);
        border-radius: 14px;
        padding: 1.4rem 1.8rem;
        margin-bottom: 1.25rem;
        text-align: center;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.32);
    }
    .hero-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 2.45rem;
        font-weight: 700;
        color: #e8c766;
        margin: 0;
        letter-spacing: 0.6px;
    }
    .hero-subtitle {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.05rem;
        font-weight: 500;
        color: #f3f7f5;
        margin-top: 0.35rem;
        letter-spacing: 0.4px;
    }
    .hero-subtitle span {
        color: #d4af37;
        margin: 0 8px;
    }
    .hero-badges {
        margin-top: 0.75rem;
        display: flex;
        justify-content: center;
        gap: 0.55rem;
        flex-wrap: wrap;
    }
    .civic-badge {
        background-color: rgba(6, 36, 24, 0.75);
        border: 1px solid rgba(212, 175, 55, 0.45);
        color: #e6cf87;
        padding: 0.22rem 0.75rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.3px;
    }

    div[data-testid="stChatMessage"] {
        background-color: #10241d;
        border: 1px solid rgba(212, 175, 55, 0.22);
        border-radius: 12px;
        padding: 0.95rem 1.1rem;
        margin-bottom: 0.75rem;
    }

    div[data-testid="stExpander"] {
        background-color: #0b1d17;
        border: 1px solid rgba(212, 175, 55, 0.25);
        border-radius: 10px;
    }

    .stButton > button {
        background-color: #0d3b29;
        color: #f0dfa8;
        border: 1px solid rgba(212, 175, 55, 0.55);
        border-radius: 999px;
        font-size: 0.83rem;
        font-weight: 600;
        padding: 0.42rem 0.9rem;
        transition: all 0.2s ease;
        width: 100%;
    }
    .stButton > button:hover {
        background-color: #14543b;
        color: #ffffff;
        border-color: #e8c766;
        box-shadow: 0 0 12px rgba(212, 175, 55, 0.25);
    }

    .demo-label {
        font-size: 0.8rem;
        font-weight: 600;
        color: #c7b26b;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-top: 0.5rem;
        margin-bottom: 0.4rem;
    }

    div[data-testid="stChatInput"] textarea {
        background-color: #10261e !important;
        color: #f3f7f5 !important;
        border: 1px solid rgba(212, 175, 55, 0.45) !important;
        border-radius: 12px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Hero Header Banner ---
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-title">PakSahulat AI</div>
        <div class="hero-subtitle"><span>━━</span> Sarkari Kaam Asaan <span>━━</span></div>
        <div class="hero-badges">
            <span class="civic-badge">🇵🇰 Grounded Multi-Agent RAG</span>
            <span class="civic-badge">PECA 2016 &amp; 2025</span>
            <span class="civic-badge">HEC Attestation</span>
            <span class="civic-badge">NADRA Identity &amp; FRC</span>
            <span class="civic-badge">DGIP Passport</span>
            <span class="civic-badge">FIA / NCCIA</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Sidebar: User Identity, Session & Persistent Memory Inspector ---
# --- Sidebar: Citizen Account, Session & Persistent Memory Inspector ---
with st.sidebar:
    st.header("🧠 Agent Memory & Session")
    import uuid

    if "visitor_id" not in st.session_state:
        st.session_state.visitor_id = uuid.uuid4().hex[:8]
    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None
    if "auth_notice" not in st.session_state:
        st.session_state.auth_notice = ""

    if st.session_state.auth_user:
        active_name = st.session_state.auth_user["display_name"]
        user_id = st.session_state.auth_user["user_id"]
        st.success(f"Signed in as **{active_name}** (`{user_id}`)")
        if st.button("Sign Out (Switch to Guest)", width="stretch"):
            guest_id = f"citizen_{st.session_state.visitor_id}"
            st.session_state.auth_user = None
            st.session_state.messages = get_session_messages(f"session_{guest_id}")
            st.session_state.auth_notice = "Switched back to Demo Guest mode."
            st.rerun()
    else:
        user_id = f"citizen_{st.session_state.visitor_id}"
        st.caption(f"Mode: **Demo Guest** (`{user_id}`)")
        tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                login_user = st.text_input("Username")
                login_pass = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In", width="stretch"):
                    ok, display_name, msg = authenticate_user(login_user, login_pass)
                    if ok:
                        clean_uid = login_user.strip().lower()
                        st.session_state.auth_user = {
                            "user_id": clean_uid,
                            "display_name": display_name,
                        }
                        st.session_state.messages = get_session_messages(f"session_{clean_uid}")
                        st.session_state.auth_notice = msg
                        st.rerun()
                    else:
                        st.session_state.auth_notice = msg

        with tab_register:
            with st.form("register_form", clear_on_submit=True):
                reg_user = st.text_input("Username (e.g. shani_pk)")
                reg_name = st.text_input("Full Name (optional)")
                reg_pass = st.text_input("Password (4+ chars)", type="password")
                if st.form_submit_button("Create Account", width="stretch"):
                    ok, msg = register_user(reg_user, reg_name, reg_pass)
                    st.session_state.auth_notice = msg

    if st.session_state.auth_notice:
        st.caption(st.session_state.auth_notice)

    session_id = st.text_input(
        "Session ID (Short-Term Memory)",
        value=f"session_{user_id}",
    )

    if st.button("🧹 Clear Session Chat", width="stretch"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("📌 Long-Term User Profile")
    facts = get_user_facts(user_id)
    st.info(facts if facts else "No saved profile facts yet.")

    st.subheader("💬 Recent Session Turns")
    recent = get_recent_turns(session_id, limit=6)
    st.text(recent if recent else "No messages in this session yet.")
    
# --- Initialize UI Message State ---
if "messages" not in st.session_state:
    st.session_state.messages = []


def render_trace(trace_data: dict, prefix: str) -> None:
    """Safely render the multi-agent trace and grounded source chunks."""
    with st.expander("🔍 View Multi-Agent Trace & Grounded Sources"):
        st.markdown(
            f"**Router Decision:** Category = `{trace_data.get('category', 'N/A')}` | "
            f"Version Filter = `{trace_data.get('version', 'N/A')}` | "
            f"Rewritten Query = `{trace_data.get('query', '')}`"
        )
        st.markdown(f"**Critic Fact-Check Verdict:** `{trace_data.get('critique', 'APPROVED')}`")
        st.markdown("**Retrieved Official Chunks:**")
        chunks = trace_data.get("context", [])
        if not chunks:
            st.caption("No document chunks retrieved (Out-of-Scope or general greeting).")
        for idx, chunk in enumerate(chunks, 1):
            st.text_area(
                f"Source {idx}",
                chunk,
                height=110,
                disabled=True,
                key=f"{prefix}_src_{idx}",
            )
from io import BytesIO
from gtts import gTTS
def speak_reply_in_browser(reply_text: str) -> None:
    clean_text = re.sub(r"\[[^\]]*\]", "", reply_text)
    clean_text = re.sub(r"[*_`#>-]+", " ", clean_text)
    clean_text = re.sub(r"\s+", " ", clean_text).strip()
    short = clean_text[:250]
    cut = max(short.rfind(". "), short.rfind("? "), short.rfind("! "), short.rfind("۔"))
    clean_text = short[:cut + 1] if cut > 80 else short
    if not clean_text:
        return
    lang = "ur" if re.search(r"[\u0600-\u06FF]", clean_text) else "en"
    try:
        audio_bytes = BytesIO()
        gTTS(text=clean_text, lang=lang).write_to_fp(audio_bytes)
        audio_bytes.seek(0)
        st.session_state.pending_audio = audio_bytes.read()
    except Exception as e:
        st.error(f"Voice error: {e}")

import threading


def make_speech(reply_text: str):
    """Build the MP3 bytes for a reply. Safe to run in a background thread."""
    clean_text = re.sub(r"\[[^\]]*\]", "", reply_text)
    clean_text = re.sub(r"[*_`#>-]+", " ", clean_text)
    clean_text = re.sub(r"\s+", " ", clean_text).strip()
    short = clean_text[:240]
    cut = max(short.rfind(". "), short.rfind("? "), short.rfind("! "), short.rfind("\u06d4"))
    clean_text = short[:cut + 1] if cut > 80 else short
    if not clean_text:
        return None
    lang = "ur" if re.search(r"[\u0600-\u06FF]", clean_text) else "en"
    try:
        buf = BytesIO()
        gTTS(text=clean_text, lang=lang).write_to_fp(buf)
        return buf.getvalue()
    except Exception:
        return None

def stream_text(text: str, chunk_size: int = 12, delay: float = 0.015) -> Iterator[str]:
    for i in range(0, len(text), chunk_size):
        yield text[i : i + chunk_size]
        time.sleep(delay)


def handle_user_query(prompt_text: str) -> None:
    """Run the LangGraph pipeline and append the turn to session state."""
    msg_id = len(st.session_state.messages)
    st.session_state.messages.append({"id": msg_id, "role": "user", "content": prompt_text})

    with st.chat_message("user"):
        st.markdown(prompt_text)

    trace_data = None

    with st.chat_message("assistant"):
        try:
            with st.status("Running PakSahulat agents...", expanded=False) as status:
                status.write("Routing & retrieving legal/service documents...")
                result = graph.invoke(
                    {
                        "user_id": user_id,
                        "session_id": session_id,
                        "question": prompt_text,
                    }
                )
            status.update(label="Agents completed", state="complete", expanded=False)

            if not isinstance(result, dict):
                raise TypeError("Agent pipeline returned an invalid response.")

            answer = result.get("draft_answer")
            if not isinstance(answer, str) or not answer.strip():
                answer = "No response generated."
            want_voice = st.session_state.get("speak_next_reply", False)
            holder = {}
            if want_voice:
                def _worker():
                    holder["audio"] = make_speech(answer)
                voice_thread = threading.Thread(target=_worker, daemon=True)
                voice_thread.start()
            st.write_stream(stream_text(answer, chunk_size=24, delay=0.008))
            if want_voice:
                voice_thread.join(timeout=20)
                if holder.get("audio"):
                    st.session_state.pending_audio = holder["audio"]
            st.session_state.speak_next_reply = False
            context = result.get("context", [])
            if not isinstance(context, (list, tuple)):
                context = []

            trace_data = {
                "category": str(result.get("category") or "N/A"),
                "version": str(result.get("version_filter") or "N/A"),
                "query": str(result.get("standalone_query") or prompt_text),
                "critique": str(result.get("critique") or "APPROVED"),
                "context": [str(chunk) for chunk in context],
            }
        except Exception as exc:
            answer = (
                "⚠ Temporary service interruption while contacting the AI model. "
                "Please retry in a few seconds."
            )
            st.markdown(answer)

        if trace_data is not None:
            render_trace(trace_data, prefix=f"new_{msg_id}")

    st.session_state.messages.append(
        {
            "id": msg_id + 1,
            "role": "assistant",
            "content": answer,
            "trace": trace_data,
        }
    )
    st.rerun()
# --- Render Previous Chat Messages ---
if "rated_msgs" not in st.session_state:
    st.session_state.rated_msgs = {}

for idx, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            prev_question = ""
            if idx > 0 and st.session_state.messages[idx - 1]["role"] == "user":
                prev_question = st.session_state.messages[idx - 1]["content"]

            col_dl, col_up, col_down, _ = st.columns([2.2, 0.7, 0.7, 3.4])
            with col_dl:
                st.download_button(
                    label="Download Checklist (.txt)",
                    data=msg["content"],
                    file_name=f"paksahulat_checklist_{msg['id']}.txt",
                    mime="text/plain",
                    key=f"download_{msg['id']}",
                )
            with col_up:
                if st.button("👍", key=f"up_{msg['id']}", help="Helpful response"):
                    save_feedback(session_id, prev_question, msg["content"], "up")
                    st.session_state.rated_msgs[msg["id"]] = "up"
                    st.rerun()
            with col_down:
                if st.button("👎", key=f"down_{msg['id']}", help="Needs improvement"):
                    save_feedback(session_id, prev_question, msg["content"], "down")
                    st.session_state.rated_msgs[msg["id"]] = "down"
                    st.rerun()

            if msg["id"] in st.session_state.rated_msgs:
                choice = "👍 Helpful" if st.session_state.rated_msgs[msg["id"]] == "up" else "👎 Flagged for review"
                st.caption(f"Feedback saved: **{choice}**")

        if msg.get("trace"):
            render_trace(msg["trace"], prefix=str(msg["id"]))


# --- Play pending voice reply (after rerun, so it isn't wiped) ---
if st.session_state.get("pending_audio"):
    st.audio(st.session_state.pending_audio, format="audio/mp3", autoplay=True)
    st.session_state.pending_audio = None
# --- 1-Click Presentation Demo Chips ---
st.markdown('<div class="demo-label">⚡ 1-Click Demo Prompts</div>', unsafe_allow_html=True)
col1, col2, col3, col4, col5, col6 = st.columns(6,)

selected_demo = None
with col1:
    if st.button("HEC Degree (Urdu)"):
        selected_demo = "ایچ ای سی (HEC) سے ڈگری تصدیق کرانے کا آن لائن طریقہ اور فیس کیا ہے؟"
with col2:
    if st.button("NADRA FRC (Eng)"):
        selected_demo = "What are the categories, required documents, and official fee for a NADRA Family Registration Certificate (FRC)?"
with col3:
    if st.button("PECA 2025 (Roman)"):
        selected_demo = "PECA Amendment Act 2025 ke tehat fake news phailane ki kya saza aur jurmana hai?"
with col4:
    if st.button("PASSPORT"):
        selected_demo = "What is the current fee and processing time for a 10-year passport renewal in Pakistan?"
with col5:
    if st.button("FIA Complaint"):
        selected_demo = "How can I file a complaint with the Federal Investigation Agency (FIA) in Pakistan?"
with col6:
    if st.button("Out of Scope Test"):
        selected_demo = "What is the current rate of petrol and FBR income tax slabs in Pakistan?"

# --- Handle Input from Demo Button or Unified Chat/Voice Box ---
submission = st.chat_input(
    "Ask in English, Urdu (اردو), or Roman Urdu...",
    accept_audio=True,
)

voice_prompt = None
user_typed = None

if submission:
    if submission.text:
        user_typed = submission.text
    elif submission.audio:
        audio_bytes = submission.audio.getvalue()
        mime_type = getattr(submission.audio, "type", None) or "audio/wav"
        with st.spinner("Transcribing your voice query..."):
            try:
                voice_prompt = transcribe_audio(audio_bytes, mime_type=mime_type)
            except Exception as exc:
                st.error(f"Could not transcribe audio: {exc}")

if selected_demo:
    st.session_state.speak_next_reply = False
    handle_user_query(selected_demo)
elif voice_prompt:
    st.session_state.speak_next_reply = True
    handle_user_query(voice_prompt)
elif user_typed:
    st.session_state.speak_next_reply = False
    handle_user_query(user_typed)