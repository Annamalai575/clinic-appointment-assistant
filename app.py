import os
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from database.seed import seed_database
from chatbot.intent_classifier import IntentClassifier
from chatbot.dialogue_manager import DialogueManager
from chatbot.response_generator import ResponseGenerator

load_dotenv()
st.set_page_config(page_title="CityCare Clinic Assistant", page_icon="🏥", layout="centered")

DB_PATH = os.getenv("HOSPITAL_DB_PATH", "clinic.db")
seed_database(DB_PATH)

@st.cache_resource
def load_classifier():
    return IntentClassifier(threshold=float(os.getenv("INTENT_THRESHOLD", "0.35")))

classifier = load_classifier()
generator = ResponseGenerator()

if "messages" not in st.session_state:
    st.session_state.messages = [{"role":"assistant","content":
        "Welcome to **CityCare Multispeciality Clinic (Demo)**. I can help you book, check, reschedule or cancel appointments, and answer hospital and pharmacy questions."}]
if "dialogue_state" not in st.session_state:
    st.session_state.dialogue_state = DialogueManager(DB_PATH).initial_state()

st.markdown("""
<style>
.main {background-color:#f7fafc;}
.block-container {max-width:850px;padding-top:2rem;}
.stChatMessage {border-radius:14px;}
[data-testid="stChatInput"] {border-radius:14px;}
</style>
""", unsafe_allow_html=True)

st.title("🏥 CityCare Clinic Assistant")
st.caption("Hybrid AI appointment booking • Demo environment")

with st.sidebar:
    st.subheader("Hospital information")
    st.write("**Clinic:** CityCare Multispeciality Clinic (Demo)")
    st.write("**Hours:** Monday–Saturday, 8 AM–8 PM")
    st.write("**Pharmacy:** Available (demo details)")
    st.divider()
    st.subheader("Suggested questions")
    suggestions = [
        "I want to book an appointment",
        "What specialties are available?",
        "Where is the hospital located?",
        "Is the pharmacy open on Sunday?",
        "What documents should I bring?"
    ]
    for suggestion in suggestions:
        if st.button(suggestion, use_container_width=True):
            st.session_state.pending_prompt = suggestion
    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.dialogue_state = DialogueManager(DB_PATH).initial_state()
        st.rerun()
    st.caption("Demo data only. Replace hospital details and support contacts before real deployment.")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Type your message...")
if st.session_state.get("pending_prompt"):
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    st.session_state.messages.append({"role":"user","content":prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = classifier.predict(prompt)
            manager = DialogueManager(DB_PATH)
            answer, new_state = manager.handle(prompt, result, st.session_state.dialogue_state)
            st.session_state.dialogue_state = new_state
            # Avoid LLM rewriting operational confirmations or prompts that require exact user action.
            if os.getenv("OPENAI_API_KEY") and not any(x in answer.lower() for x in
                    ["reply yes","appointment id:","booking confirmed","has been cancelled","rescheduled"]):
                answer = generator.generate(prompt, answer)
            st.markdown(answer)
            with st.expander("Conversation diagnostics"):
                st.write({"intent":result["intent"],"confidence":round(result["confidence"],3),
                          "needs_clarification":result["needs_clarification"]})
    st.session_state.messages.append({"role":"assistant","content":answer})
