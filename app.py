import os
from datetime import date
import streamlit as st
from dotenv import load_dotenv
from src.db import init_db, DEFAULT_DB
from src.agent_loop import run_agent

load_dotenv()

MONTHS_RU = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}
today = date.today()
today_str = f"{today.day} {MONTHS_RU[today.month]} {today.year}"
model_name = os.getenv("LLM_MODEL", "qwen3.6-27b")

st.set_page_config(page_title="Поддержка магазина курсов", page_icon="🎓", layout="centered")
st.title("🎓 Агент поддержки магазина онлайн-курсов")
st.caption(f"Сегодня: {today_str} | Модель: {model_name}")

with st.sidebar:
    st.header("Управление")
    if st.button("🔄 Сбросить БД к исходному состоянию"):
        init_db(DEFAULT_DB)
        st.session_state.messages = []
        st.success("База shop.db пересоздана из shop.sql!")
    max_steps = st.slider("Лимит шагов агента", min_value=2, max_value=10, value=6)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("meta"):
            st.caption(msg["meta"])

if prompt := st.chat_input("Напишите ваш вопрос (например: Какие заказы у anna.belova@example.com?)"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]

    with st.chat_message("assistant"):
        with st.spinner("Агент проверяет базу и правила..."):
            res = run_agent(
                user_message=prompt,
                history=history,
                max_steps=max_steps,
                trace_tag="streamlit",
            )
            st.markdown(res.answer)
            meta_info = (
                f"Шагов: {res.steps} | Токенов: {res.total_tokens} | "
                f"Время: {res.duration_sec} с | Инструменты: {', '.join(res.tool_calls_made) or 'нет'}"
            )
            st.caption(meta_info)

    st.session_state.messages.append({
        "role": "assistant",
        "content": res.answer,
        "meta": meta_info,
    })
