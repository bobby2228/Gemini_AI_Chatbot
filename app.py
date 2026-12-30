import os
import uuid
import streamlit as st
from dotenv import load_dotenv
from google import genai

# 1. Page setup (must be the first Streamlit command)
st.set_page_config(
    page_title="Gemini AI ChatBot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Load API key
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("Gemini API key not found! Check your .env file.")
    st.stop()

MODEL_NAME = "gemini-3.5-flash-lite"


# 3. Helper functions
def create_new_chat():
    chat_id = str(uuid.uuid4())
    st.session_state.chats[chat_id] = {
        "title": "New Chat",
        "messages": [],
        "chat_session": st.session_state.client.chats.create(model=MODEL_NAME),
    }
    st.session_state.current_chat_id = chat_id


def apply_theme(dark_mode: bool):
    if dark_mode:
        bg_main = "#131314"
        bg_sidebar = "#1e1f20"
        bg_card = "#282a2c"
        text_color = "#e3e3e3"
        border_color = "#3c4043"
    else:
        bg_main = "#ffffff"
        bg_sidebar = "#f4f6f8"
        bg_card = "#f0f2f5"
        text_color = "#1a1a1a"
        border_color = "#dcdcdc"

    st.markdown(
        f"""
        <style>
            .stApp, [data-testid="stHeader"], [data-testid="stBottom"] > div {{
                background-color: {bg_main} !important;
                color: {text_color} !important;
            }}
            [data-testid="stSidebar"] {{
                background-color: {bg_sidebar} !important;
                border-right: 1px solid {border_color};
            }}
            [data-testid="stSidebar"] * , .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp label {{
                color: {text_color} !important;
            }}
            .stButton > button, [data-testid="stPopover"] > button {{
                background-color: {bg_card} !important;
                color: {text_color} !important;
                border: 1px solid {border_color} !important;
                border-radius: 8px;
            }}
            .stButton > button:hover {{
                border-color: #4285f4 !important;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# 4. Initialize session state
if "client" not in st.session_state:
    st.session_state.client = genai.Client(api_key=api_key)
    st.session_state.chats = {}
    st.session_state.dark_mode = True
    st.session_state.pending_prompt = None
    st.session_state.is_regenerate = False
    create_new_chat()

# Apply Dark / Light theme
apply_theme(st.session_state.dark_mode)

# 5. Collapsible Sidebar: Theme Toggle & Chat History
with st.sidebar:
    st.title("🤖 Gemini Chat")

    # Dark / Light Mode Toggle
    st.session_state.dark_mode = st.toggle(
        "🌙 Dark Mode" if st.session_state.dark_mode else "☀️ Light Mode",
        value=st.session_state.dark_mode,
    )

    if st.button("➕ New Chat", use_container_width=True):
        create_new_chat()
        st.rerun()

    st.divider()
    st.caption("Chat History")

    # Show newest chats first
    for cid in reversed(list(st.session_state.chats.keys())):
        chat_data = st.session_state.chats[cid]
        is_active = cid == st.session_state.current_chat_id
        col1, col2 = st.columns([5, 1])

        with col1:
            label = f"💬 {chat_data['title']}" if is_active else chat_data["title"]
            if st.button(label, key=f"select_{cid}", use_container_width=True):
                st.session_state.current_chat_id = cid
                st.rerun()

        with col2:
            if st.button("🗑️", key=f"delete_{cid}", help="Delete chat"):
                del st.session_state.chats[cid]
                if not st.session_state.chats:
                    create_new_chat()
                elif st.session_state.current_chat_id == cid:
                    st.session_state.current_chat_id = list(st.session_state.chats.keys())[-1]
                st.rerun()

# Active chat reference
current_chat = st.session_state.chats[st.session_state.current_chat_id]
messages = current_chat["messages"]

# 6. Empty-State Welcome Screen
if not messages:
    st.markdown("<div style='height: 8vh;'></div>", unsafe_allow_html=True)
    st.markdown(
        "<h1 style='text-align: center;'>How can I help you today?</h1>"
        "<p style='text-align: center; opacity: 0.7;'>Pick a starter prompt or type a message below.</p>",
        unsafe_allow_html=True,
    )

    starter_prompts = [
        ("💡 Explain a concept", "Explain how machine learning pipelines work in simple terms."),
        ("🐛 Debug Python code", "What are the most common Python errors and how do I fix them?"),
        ("📝 Summarize notes", "Give me a quick template to summarize technical articles."),
        ("🚀 Project ideas", "Suggest 5 beginner-friendly AI project ideas using the Gemini API."),
    ]

    col1, col2 = st.columns(2)
    for i, (label, prompt_text) in enumerate(starter_prompts):
        target_col = col1 if i % 2 == 0 else col2
        with target_col:
            if st.button(label, key=f"starter_{i}", use_container_width=True):
                st.session_state.pending_prompt = prompt_text
                st.rerun()

# 7. Display Chat History + Action Bar Under AI Responses
for idx, msg in enumerate(messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        if msg["role"] == "assistant":
            is_last = idx == len(messages) - 1
            a1, a2, a3, a4, _ = st.columns([1, 1, 1, 1, 8])

            # Copy button (uses popover with native one-click copy code block)
            with a1:
                with st.popover("📋"):
                    st.code(msg["content"], language="markdown")

            # Thumbs Up
            with a2:
                up_label = "👍✓" if msg.get("feedback") == "up" else "👍"
                if st.button(up_label, key=f"up_{st.session_state.current_chat_id}_{idx}", help="Good response"):
                    msg["feedback"] = None if msg.get("feedback") == "up" else "up"
                    st.rerun()

            # Thumbs Down
            with a3:
                down_label = "👎✓" if msg.get("feedback") == "down" else "👎"
                if st.button(down_label, key=f"down_{st.session_state.current_chat_id}_{idx}", help="Bad response"):
                    msg["feedback"] = None if msg.get("feedback") == "down" else "down"
                    st.rerun()

            # Regenerate (shown on the latest AI response)
            if is_last:
                with a4:
                    if st.button("🔄", key=f"regen_{st.session_state.current_chat_id}_{idx}", help="Regenerate"):
                        messages.pop()
                        last_user_msg = next(
                            (m["content"] for m in reversed(messages) if m["role"] == "user"),
                            None,
                        )
                        if last_user_msg:
                            st.session_state.pending_prompt = last_user_msg
                            st.session_state.is_regenerate = True
                            st.rerun()

# 8. Chat Input Handling (supports typed input, starter chips, and regenerate)
typed_prompt = st.chat_input("Ask Gemini anything...")
prompt = typed_prompt or st.session_state.pending_prompt

if prompt:
    st.session_state.pending_prompt = None

    if not st.session_state.is_regenerate:
        # Auto-title the chat from the first message
        if not messages:
            current_chat["title"] = prompt[:28] + ("..." if len(prompt) > 28 else "")

        messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
    else:
        st.session_state.is_regenerate = False

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = current_chat["chat_session"].send_message(prompt)
                reply = response.text
            except Exception as e:
                reply = f"⚠️ Error generating response: {e}"
        st.markdown(reply)

    messages.append({"role": "assistant", "content": reply, "feedback": None})
    st.rerun()