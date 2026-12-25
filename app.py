import json
import os

import streamlit as st
from dotenv import load_dotenv
from groq import Groq

import main


load_dotenv()


def get_groq_api_key():
    try:
        secret_key = st.secrets["GROQ_API_KEY"]
    except (KeyError, FileNotFoundError):
        secret_key = ""
    if isinstance(secret_key, str) and secret_key.strip():
        return secret_key.strip()

    return os.environ.get("GROQ_API_KEY", "").strip()


def get_groq_model():
    try:
        secret_model = st.secrets["GROQ_MODEL"]
    except (KeyError, FileNotFoundError):
        secret_model = ""
    if isinstance(secret_model, str) and secret_model.strip():
        return secret_model.strip()

    return os.environ.get("GROQ_MODEL", "").strip() or main.GROQ_MODEL


def ask_groq(question):
    api_key = get_groq_api_key()
    if not api_key:
        return "Groq API key is missing. Add GROQ_API_KEY to the project's .env file."

    client = Groq(api_key=api_key)
    prompt = (
        "User's EEE question:\n"
        "{}\n\n"
        "Local formula search results from eee_formulas.py:\n"
        "{}".format(question, main.search_formula_reference(question))
    )
    messages = [
        {"role": "system", "content": main.GROQ_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    for tool_round in range(4):
        try:
            response = client.chat.completions.create(
                model=get_groq_model(),
                messages=messages,
                tools=[main.GROQ_CALCULATOR_TOOL],
                tool_choice="auto",
                temperature=0.2,
                timeout=90,
            )
        except Exception as error:
            return "Groq request failed: {}".format(error)

        message = response.choices[0].message
        tool_calls = getattr(message, "tool_calls", None) or []
        if not tool_calls:
            answer = getattr(message, "content", None)
            if not isinstance(answer, str) or not answer.strip():
                return "Groq returned no text answer. Try again."
            return answer.strip()

        if tool_round == 3:
            return "Groq exceeded the local calculator tool-call limit."

        messages.append({
            "role": "assistant",
            "content": getattr(message, "content", None),
            "tool_calls": tool_calls,
        })
        for tool_call in tool_calls:
            call_id = getattr(tool_call, "id", None)
            function = getattr(tool_call, "function", None)
            if not call_id or function is None:
                return "Groq returned a malformed tool call."

            function_name = getattr(function, "name", None)
            function_arguments = getattr(function, "arguments", "{}")
            if function_name != "eee_calculator":
                tool_result = {"error": "Unsupported tool name."}
            else:
                try:
                    arguments = json.loads(function_arguments)
                except (TypeError, ValueError):
                    tool_result = {"error": "Tool arguments were not valid JSON."}
                else:
                    tool_result = main.execute_groq_calculation(arguments)

            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "name": "eee_calculator",
                "content": json.dumps(tool_result),
            })


st.set_page_config(page_title="EEE Agent", page_icon="bolt", layout="wide")
st.title("EEE Agent")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Ask an EEE question..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = ask_groq(prompt)
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
