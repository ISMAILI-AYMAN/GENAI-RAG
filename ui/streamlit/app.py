"""Streamlit dev UI — upload, documents, SSE chat."""

from __future__ import annotations

import json
import os
import time

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
API_KEY = os.getenv("API_KEY", "dev-local-key")
HEADERS = {"X-API-Key": API_KEY}

st.set_page_config(page_title="Sovereign RAG", layout="wide")
st.title("Sovereign Enterprise RAG")

tab_upload, tab_docs, tab_chat = st.tabs(["Upload", "Documents", "Chat"])


def _stream_sse(query: str):
    answer = ""
    with httpx.stream(
        "POST",
        f"{API_URL}/query/stream",
        json={"query": query},
        headers=HEADERS,
        timeout=180.0,
    ) as resp:
        if resp.status_code != 200:
            st.error(resp.text)
            return
        buffer = ""
        for chunk in resp.iter_bytes():
            buffer += chunk.decode("utf-8", errors="ignore")
            while "\n\n" in buffer:
                part, buffer = buffer.split("\n\n", 1)
                event = "message"
                data = ""
                for line in part.split("\n"):
                    if line.startswith("event:"):
                        event = line[6:].strip()
                    if line.startswith("data:"):
                        data = line[5:].strip()
                if not data:
                    continue
                payload = json.loads(data)
                if event == "token":
                    answer += payload.get("t", "")
                    yield answer
                if event == "error":
                    st.warning(payload.get("message", payload.get("code", "Error")))


with tab_upload:
    uploaded = st.file_uploader("Upload PDF", type=["pdf"])
    if uploaded and st.button("Ingest", type="primary"):
        files = {"file": (uploaded.name, uploaded.getvalue(), "application/pdf")}
        resp = httpx.post(f"{API_URL}/ingest", files=files, headers=HEADERS, timeout=120.0)
        if resp.status_code != 202:
            st.error(resp.text)
        else:
            data = resp.json()
            task_id = data["task_id"]
            progress = st.progress(0)
            for _ in range(300):
                status = httpx.get(f"{API_URL}/ingest/{task_id}", headers=HEADERS).json()
                progress.progress(status.get("progress_pct", 0) / 100)
                st.caption(f"{status.get('stage')} — {status.get('status')}")
                if status.get("status") in ("completed", "failed"):
                    st.json(status)
                    break
                time.sleep(2)

with tab_docs:
    docs = httpx.get(f"{API_URL}/documents", headers=HEADERS).json().get("documents", [])
    for doc in docs:
        st.write(f"**{doc.get('filename')}** — {doc.get('chunks_created')} chunks")

with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask about your documents"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            placeholder = st.empty()
            answer = ""
            for partial in _stream_sse(prompt):
                answer = partial
                placeholder.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})
