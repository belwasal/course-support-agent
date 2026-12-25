import base64
import os
from datetime import date
from pathlib import Path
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

st.markdown("""
<style>
.snowflakes {
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    pointer-events: none;
    z-index: 9999;
    overflow: hidden;
}
.snowflake {
    position: absolute;
    top: -10%;
    color: #93C5FD;
    font-size: 1.2em;
    user-select: none;
    opacity: 0.75;
    animation-name: snowfall;
    animation-timing-function: linear;
    animation-iteration-count: infinite;
}
@keyframes snowfall {
    0% {
        transform: translateY(0vh) translateX(0px) rotate(0deg);
    }
    50% {
        transform: translateY(50vh) translateX(20px) rotate(180deg);
    }
    100% {
        transform: translateY(110vh) translateX(-15px) rotate(360deg);
    }
}
.snowflake:nth-child(1)  { left: 5%;  animation-duration: 9s;  animation-delay: 0s;   font-size: 1.1em; }
.snowflake:nth-child(2)  { left: 12%; animation-duration: 12s; animation-delay: 2s;   font-size: 1.5em; }
.snowflake:nth-child(3)  { left: 20%; animation-duration: 8s;  animation-delay: 4s;   font-size: 0.9em; }
.snowflake:nth-child(4)  { left: 28%; animation-duration: 14s; animation-delay: 1s;   font-size: 1.3em; }
.snowflake:nth-child(5)  { left: 35%; animation-duration: 10s; animation-delay: 3s;   font-size: 1.0em; }
.snowflake:nth-child(6)  { left: 43%; animation-duration: 11s; animation-delay: 5s;   font-size: 1.6em; }
.snowflake:nth-child(7)  { left: 50%; animation-duration: 9s;  animation-delay: 1.5s; font-size: 1.2em; }
.snowflake:nth-child(8)  { left: 58%; animation-duration: 13s; animation-delay: 2.5s; font-size: 0.9em; }
.snowflake:nth-child(9)  { left: 65%; animation-duration: 10s; animation-delay: 0.5s; font-size: 1.4em; }
.snowflake:nth-child(10) { left: 73%; animation-duration: 12s; animation-delay: 4.5s; font-size: 1.1em; }
.snowflake:nth-child(11) { left: 80%; animation-duration: 8.5s;animation-delay: 2s;   font-size: 1.5em; }
.snowflake:nth-child(12) { left: 88%; animation-duration: 11s; animation-delay: 3.5s; font-size: 1.0em; }
.snowflake:nth-child(13) { left: 94%; animation-duration: 9.5s;animation-delay: 1s;   font-size: 1.3em; }
.snowflake:nth-child(14) { left: 16%; animation-duration: 15s; animation-delay: 6s;   font-size: 1.2em; }
.snowflake:nth-child(15) { left: 69%; animation-duration: 13s; animation-delay: 5.5s; font-size: 1.4em; }
</style>
<div class="snowflakes" aria-hidden="true">
  <div class="snowflake">❄</div>
  <div class="snowflake">❅</div>
  <div class="snowflake">❆</div>
  <div class="snowflake">❄</div>
  <div class="snowflake">❅</div>
  <div class="snowflake">❆</div>
  <div class="snowflake">❄</div>
  <div class="snowflake">❅</div>
  <div class="snowflake">❆</div>
  <div class="snowflake">❄</div>
  <div class="snowflake">❅</div>
  <div class="snowflake">❆</div>
  <div class="snowflake">❄</div>
  <div class="snowflake">❅</div>
  <div class="snowflake">❆</div>
</div>
""", unsafe_allow_html=True)

st.title("🎓 Агент поддержки магазина онлайн-курсов")
st.caption(f"Сегодня: {today_str} | Модель: {model_name}")

banner_path = Path("assets/banner.jpg")
if banner_path.exists():
    st.image(str(banner_path), use_container_width=True)
else:
    svg_banner = """
    <svg width="800" height="160" viewBox="0 0 800 160" xmlns="http://w3.org">
      <defs>
        <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#1E3A8A"/>
          <stop offset="100%" stop-color="#3B82F6"/>
        </linearGradient>
      </defs>
      <rect width="800" height="160" rx="16" fill="url(#bg)"/>
      <circle cx="720" cy="30" r="70" fill="#60A5FA" fill-opacity="0.2"/>
      <circle cx="80" cy="140" r="55" fill="#93C5FD" fill-opacity="0.15"/>
      <text x="40" y="72" fill="#FFFFFF" font-family="sans-serif" font-size="26" font-weight="bold">
        Онлайн-школа IT-профессий • Служба заботы
      </text>
      <text x="40" y="108" fill="#DBEAFE" font-family="sans-serif" font-size="16">
        Проверка заказов • Оформление возвратов • Выдача сертификатов • Помощь по курсам
      </text>
    </svg>
    """.strip()
    b64 = base64.b64encode(svg_banner.encode("utf-8")).decode("utf-8")
    st.markdown(
        f'<img src="data:image/svg+xml;base64,{b64}" style="width:100%; border-radius:12px; margin-bottom:12px;"/>',
        unsafe_allow_html=True,
    )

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

if prompt := st.chat_input("Напишите ваш вопрос (например: Какие заказы у user@example.com?)"):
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
