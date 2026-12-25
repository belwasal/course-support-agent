# Агент поддержки магазина онлайн-курсов

ИИ-агент для службы поддержки магазина онлайн-курсов: проверяет заказы покупателей по email, оформляет возвраты с проверкой бизнес-правил, выдаёт и проверяет сертификаты, отвечает по базе знаний курсов и защищён от prompt injection.

## Структура проекта

```text
course-support-agent/
├── app.py                    # Веб-интерфейс чата на Streamlit
├── requirements.txt          # Зависимости Python
├── README.md                 # Инструкция по установке и запуску
├── REPORT.md                 # Отчёт о проделанной работе и результатах eval
├── shop/
│   ├── shop.sql              # SQL-дамп базы данных (покупатели, курсы, заказы, возвраты, сертификаты)
│   ├── rules.md              # Правила магазина (возвраты, сертификаты, ограничения)
│   └── courses.md            # Каталог и программы курсов
├── src/
│   ├── db.py                 # Инициализация и работа с SQLite (shop.db)
│   ├── rag.py                # Локальный RAG-поиск по документам rules.md и courses.md
│   ├── tools.py              # Инструменты агента и санитизация полей БД от prompt injection
│   ├── agent_loop.py         # Основной агентский цикл (OpenAI-совместимый API) + логирование трейсов
│   └── agent_pydantic.py     # Альтернативная реализация агента на фреймворке PydanticAI
├── eval/
│   ├── cases.json            # Набор из 24 тестовых кейсов (base, rag, security, limits)
│   ├── run_eval.py           # Скрипт автоматической оценки (проверка ответов и состояния БД)
│   ├── results_custom.json   # Результаты оценки собственного цикла (72 прогона)
│   └── results_pydantic.json # Результаты оценки PydanticAI (72 прогона)
└── traces/                   # Пошаговые логи прогонов в формате JSONL
```

## Установка и настройка

1. Клонируйте репозиторий и перейдите в папку проекта:
   ```bash
   git clone https://github.com/belwasal/course-support-agent.git
   cd course-support-agent
   ```
   
2. Создайте и активируйте виртуальное окружение:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # для Linux/macOS
   # .venv\Scripts\activate   # для Windows
   ```

3. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```

4. Создайте файл `.env` в корне проекта и укажите параметры OpenAI-совместимого API:
   ```env
   LLM_BASE_URL=http://77.50.203.6/v1
   LLM_API_KEY=ваш_api_ключ
   LLM_MODEL=qwen3.6-27b
   ```

5. Инициализируйте базу данных `shop.db` из дампа `shop/shop.sql`:
   ```bash
   python -c "from src.db import init_db; init_db()"
   ```

## Запуск веб-интерфейса (Streamlit)

```bash
python -m streamlit run app.py
```

В интерфейсе доступны:
- диалог с агентом с сохранением истории;
- настройка максимального лимита шагов на запрос;
- отображение метрик каждого ответа (количество шагов, токены, время, вызванные инструменты);
- кнопка сброса базы данных `shop.db` к исходному состоянию.

## Запуск оценки (Eval)

Прогон 24 кейсов по 3 повтора (для каждого прогона создаётся изолированная временная копия БД):

```bash
# Основной агент (собственный цикл)
python -m eval.run_eval --mode custom --runs 3 --sleep 0.5

# Альтернативный агент (PydanticAI)
python -m eval.run_eval --mode pydantic --runs 3 --sleep 0.5
```

После завершения работы скрипта подробные метрики сохраняются в `eval/results_custom.json` и `eval/results_pydantic.json`, а пошаговые логи выполнения — в директорию `traces/`.
