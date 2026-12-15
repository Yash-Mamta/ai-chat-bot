"""A single-user Streamlit AI chatbot with local conversation history."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st
from openai import APIConnectionError, APIError, AuthenticationError, OpenAI, RateLimitError


ROOT = Path(__file__).resolve().parent
HISTORY_FILE = ROOT / "chat_history.json"
MODELS = {
    "GPT-6 Luna · fast": "gpt-6-luna",
    "GPT-6.2 Sol · balanced": "gpt-6.2-sol",
    "GPT-6.3 Astra · advanced": "gpt-6.3-astra",
}
DEFAULT_INSTRUCTIONS = "You are a helpful, clear, and friendly assistant. Answer directly and use readable formatting."


def load_conversations() -> dict:
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def save_conversations() -> None:
    temporary = HISTORY_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(st.session_state.conversations, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(HISTORY_FILE)


def make_conversation() -> str:
    conversation_id = str(uuid.uuid4())
    st.session_state.conversations[conversation_id] = {
        "title": "New chat",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "messages": [],
    }
    st.session_state.active_conversation = conversation_id
    save_conversations()
    return conversation_id


def get_secret_key() -> str:
    try:
        return str(st.secrets.get("OPENAI_API_KEY", ""))
    except Exception:
        return ""


st.set_page_config(page_title="AI Chat · Reel Finder", page_icon="💬", layout="wide")

if "conversations" not in st.session_state:
    st.session_state.conversations = load_conversations()
if "active_conversation" not in st.session_state:
    st.session_state.active_conversation = None
if "api_key" not in st.session_state:
    st.session_state.api_key = os.getenv("OPENAI_API_KEY") or get_secret_key()
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = DEFAULT_INSTRUCTIONS

if not st.session_state.conversations:
    make_conversation()
elif st.session_state.active_conversation not in st.session_state.conversations:
    st.session_state.active_conversation = next(iter(st.session_state.conversations))

st.markdown("""
<style>
  .stApp { background: #10131c; color: #f5f5f7; }
  .block-container { max-width: 1050px; padding-top: 1.5rem; padding-bottom: 2rem; }
  [data-testid="stSidebar"] { background: #171a25; }
  .chat-hero { padding: 1.4rem 1.7rem; border: 1px solid #2d3242; border-radius: 18px;
    background: linear-gradient(120deg, #20263a, #171a27); margin-bottom: 1.2rem; }
  .chat-hero h1 { margin: 0; font-size: 2rem; }
  .chat-hero p { color: #bec3d1; margin: .4rem 0 0; }
  .stChatMessage { border: 1px solid #2d3242; border-radius: 14px; background: #171a25; }
  .hint { color: #aab1c2; font-size: .9rem; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("💬 AI Chat")
    st.caption("A private chat workspace on this computer")
    if st.button("＋  New chat", use_container_width=True, type="primary"):
        make_conversation()
        st.rerun()

    conversation_ids = sorted(
        st.session_state.conversations,
        key=lambda cid: st.session_state.conversations[cid].get("created_at", ""),
        reverse=True,
    )
    labels = {
        cid: st.session_state.conversations[cid].get("title", "New chat")[:42]
        for cid in conversation_ids
    }
    selected_id = st.selectbox(
        "Recent chats",
        conversation_ids,
        index=conversation_ids.index(st.session_state.active_conversation),
        format_func=lambda cid: labels[cid],
        label_visibility="collapsed",
    )
    st.session_state.active_conversation = selected_id

    st.divider()
    st.subheader("Settings")
    st.session_state.api_key = st.text_input(
        "OpenAI API key",
        value=st.session_state.api_key,
        type="password",
        help="You can also set OPENAI_API_KEY in the environment or Streamlit secrets.",
        placeholder="sk-…",
    )
    model_label = st.selectbox("Model", list(MODELS), index=0)
    reasoning_effort = st.select_slider("Reasoning effort", options=["low", "medium", "high"], value="low")
    st.session_state.system_prompt = st.text_area("Assistant instructions", value=st.session_state.system_prompt, height=100)
    st.caption("The API key stays in this app session. Chat transcripts are saved to a local file.")

    st.divider()
    active = st.session_state.conversations[st.session_state.active_conversation]
    transcript = "\n\n".join(f"## {m['role'].title()}\n\n{m['content']}" for m in active["messages"])
    st.download_button(
        "↓  Export this chat",
        data=transcript or "No messages yet.",
        file_name="chat.md",
        mime="text/markdown",
        use_container_width=True,
    )
    if st.button("Clear this chat", use_container_width=True, disabled=not active["messages"]):
        active["messages"] = []
        active["title"] = "New chat"
        save_conversations()
        st.rerun()
    if st.button("Delete this chat", use_container_width=True, disabled=len(st.session_state.conversations) <= 1):
        del st.session_state.conversations[st.session_state.active_conversation]
        st.session_state.active_conversation = next(iter(st.session_state.conversations))
        save_conversations()
        st.rerun()

active = st.session_state.conversations[st.session_state.active_conversation]
st.markdown("<div class='chat-hero'><h1>AI Chat</h1><p>Ask a question, brainstorm, write, or learn something new.</p></div>", unsafe_allow_html=True)

if not active["messages"]:
    st.markdown("### What can I help with?")
    st.markdown("<p class='hint'>Your conversation history is stored locally in this project folder.</p>", unsafe_allow_html=True)
    samples = ["Explain a tricky idea simply", "Help me plan a productive week", "Draft a friendly email"]
    sample_cols = st.columns(len(samples))
    for i, sample in enumerate(samples):
        if sample_cols[i].button(sample, use_container_width=True, disabled=not bool(st.session_state.api_key.strip())):
            st.session_state.pending_prompt = sample

for item in active["messages"]:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])

prompt = st.chat_input("Message AI Chat…")
if not st.session_state.api_key.strip():
    st.info("You can type a message now. Add an OpenAI API key in the sidebar to send it.")
if prompt and not st.session_state.api_key.strip():
    st.session_state.pending_prompt = prompt
    prompt = None
if "pending_prompt" in st.session_state:
    if st.session_state.api_key.strip():
        prompt = st.session_state.pop("pending_prompt")
    else:
        st.caption("Your message is saved for this session and will send after you add the API key.")

if prompt:
    user_message = {"role": "user", "content": prompt}
    active["messages"].append(user_message)
    if active["title"] == "New chat":
        active["title"] = prompt.strip().replace("\n", " ")[:42] or "New chat"
    save_conversations()

    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        placeholder = st.empty()
        collected = []
        try:
            client = OpenAI(api_key=st.session_state.api_key.strip())
            response_stream = client.responses.create(
                model=MODELS[model_label],
                instructions=st.session_state.system_prompt.strip() or DEFAULT_INSTRUCTIONS,
                input=[{"role": item["role"], "content": item["content"]} for item in active["messages"]],
                reasoning={"effort": reasoning_effort},
                stream=True,
                store=False,
            )
            for event in response_stream:
                if event.type == "response.output_text.delta":
                    collected.append(event.delta)
                    placeholder.markdown("".join(collected) + "▌")
            answer = "".join(collected).strip() or "I couldn't generate a text response. Please try again."
            placeholder.markdown(answer)
            active["messages"].append({"role": "assistant", "content": answer})
            save_conversations()
        except AuthenticationError:
            placeholder.error("The API key was rejected. Check the key in the sidebar.")
            active["messages"].pop()
            save_conversations()
        except RateLimitError:
            placeholder.error("The API rate limit was reached. Check your account's API usage and try again shortly.")
            active["messages"].pop()
            save_conversations()
        except APIConnectionError:
            placeholder.error("Could not connect to the OpenAI API. Check your internet connection and try again.")
            active["messages"].pop()
            save_conversations()
        except APIError as error:
            placeholder.error(f"The API returned an error: {error}")
            active["messages"].pop()
            save_conversations()

