"""Incident Response Agent: suggests fixes using memory of past incidents."""
import re
import streamlit as st

BANK = "incident-memory"
SEED = [
    "Service: payment API. Symptom: 500 errors after deploy. Root cause: database connection pool exhausted. Fix: raised pool size and rolled back the migration. Restarting did not help.",
    "Service: login. Symptom: users logged out randomly. Root cause: cache server out of memory. Fix: increased memory and set an eviction policy.",
    "Service: website. Symptom: browser security warning. Root cause: expired SSL certificate. Fix: renewed certificate and enabled auto-renewal.",
]


def secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""


def hindsight():
    if not secret("HINDSIGHT_API_KEY"):
        return None
    from hindsight_client import Hindsight
    return Hindsight(base_url="https://vectorize.io",
                     api_key=secret("HINDSIGHT_API_KEY"))


def words(text):
    return set(re.findall(r"[a-z0-9]{3,}", text.lower())) - {
        "the", "and", "service", "symptom", "root", "cause", "fix", "after", "not", "did"}


def remember(text):
    st.session_state.memory.append(text)
    try:
        client = hindsight()
        if client:
            client.retain(bank_id=BANK, content=text)
    except Exception as e:
        st.warning(f"Saved for this session only. Hindsight error: {e}")


def recall(query):
    try:
        client = hindsight()
        if client:
            found = client.recall(bank_id=BANK, query=query).results
            return [r.text for r in found][:5], "Hindsight"
    except Exception as e:
        st.warning(f"Using local memory. Hindsight error: {e}")
    scored = [(len(words(query) & words(m)), m) for m in st.session_state.memory]
    return [m for score, m in sorted(scored, reverse=True) if score > 0][:3], "local"


def advise(problem, past):
    history = "\n".join(past) or "No similar incidents."
    if secret("GROQ_API_KEY"):
        try:
            from groq import Groq
            reply = Groq(api_key=secret("GROQ_API_KEY")).chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {"role": "system", "content": "You are an incident response assistant. Give the likely cause and short numbered steps. Use the past incidents only if relevant, and say when you are guessing."},
                    {"role": "user", "content": f"Past incidents:\n{history}\n\nNew incident:\n{problem}"},
                ])
            return reply.choices[0].message.content
        except Exception as e:
            st.warning(f"AI model error: {e}")
    if past:
        return f"Closest past incident:\n\n{past[0]}"
    return "No similar incident yet. Check recent deploys, logs and resource limits, then save the fix below."


st.set_page_config(page_title="Incident Response Agent", page_icon="🚨")
st.session_state.setdefault("memory", list(SEED))
st.title("Incident Response Agent")
st.write("Describe a problem. The agent checks how similar ones were fixed before.")

use_memory = st.toggle("Use memory", value=True)
problem = st.text_area("What is going wrong?", placeholder="Payment API is returning 500 errors")
if st.button("Get help", type="primary") and problem.strip():
    past, source = recall(problem) if use_memory else ([], "off")
    st.subheader("Suggestion")
    st.write(advise(problem, past))
    with st.expander(f"Memories used: {len(past)} (memory: {source})"):
        for item in past:
            st.write(item)

st.subheader("Teach the agent")
with st.form("save", clear_on_submit=True):
    service = st.text_input("Service")
    symptom = st.text_input("Symptom")
    fix = st.text_area("Root cause and fix")
    if st.form_submit_button("Save incident"):
        if service and symptom and fix:
            remember(f"Service: {service}. Symptom: {symptom}. Root cause and fix: {fix}")
            st.success("Incident saved")
        else:
            st.error("Fill in all three fields.")

if secret("HINDSIGHT_API_KEY") and st.button("Load sample incidents into Hindsight"):
    for item in SEED:
        remember(item)
    st.success("Samples loaded")
      
