import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv
from pydantic_ai import Agent, RunContext
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.usage import UsageLimits

from src.db import DEFAULT_DB
from src.agent_loop import SYSTEM_PROMPT, AgentResult
from src.tools import (
    get_customer_orders,
    process_refund,
    issue_or_check_certificate,
    search_docs,
)

load_dotenv()

@dataclass
class ShopDeps:
    db_path: Path

@dataclass
class TrackedDeps(ShopDeps):
    calls: list[str] = field(default_factory=list)

def _build_pydantic_agent() -> Agent[TrackedDeps, str]:
    provider = OpenAIProvider(
        base_url=os.getenv("LLM_BASE_URL", "http://77.50.203"),
        api_key=os.getenv("LLM_API_KEY"),
    )
    model = OpenAIChatModel(os.getenv("LLM_MODEL", "qwen3.6-27b"), provider=provider)

    agent = Agent(
        model=model,
        deps_type=TrackedDeps,
        system_prompt=SYSTEM_PROMPT,
    )

    @agent.tool
    def tool_get_customer_orders(ctx: RunContext[TrackedDeps], email: str) -> str:
        """Найти покупателя по email и получить список всех его заказов, статусов, цен и прогресса."""
        ctx.deps.calls.append("get_customer_orders")
        return get_customer_orders(email=email, db_path=ctx.deps.db_path)

    @agent.tool
    def tool_process_refund(ctx: RunContext[TrackedDeps], email: str, order_id: str, reason: str) -> str:
        """Оформить возврат средств по оплаченному заказу покупателя с проверкой всех правил магазина."""
        ctx.deps.calls.append("process_refund")
        return process_refund(email=email, order_id=order_id, reason=reason, db_path=ctx.deps.db_path)

    @agent.tool
    def tool_issue_or_check_certificate(ctx: RunContext[TrackedDeps], email: str, order_id: str) -> str:
        """Проверить дату выдачи сертификата или выдать сертификат по заказу, если пройдено >= 80% курса."""
        ctx.deps.calls.append("issue_or_check_certificate")
        return issue_or_check_certificate(email=email, order_id=order_id, db_path=ctx.deps.db_path)

    @agent.tool
    def tool_search_docs(ctx: RunContext[TrackedDeps], query: str) -> str:
        """Найти правила магазина (возвраты, сертификаты, ограничения) или программу/преподавателя/даты курсов."""
        ctx.deps.calls.append("search_docs")
        return search_docs(query=query)

    return agent

def run_pydantic_agent(
    user_message: str,
    db_path: Path = DEFAULT_DB,
    max_steps: int = 6,
) -> AgentResult:
    agent = _build_pydantic_agent()
    deps = TrackedDeps(db_path=db_path)
    start_time = time.perf_counter()

    try:
        result = agent.run_sync(
            user_message,
            deps=deps,
            usage_limits=UsageLimits(request_limit=max_steps),
        )
        duration = round(time.perf_counter() - start_time, 3)
        usage = result.usage
        total_tokens = (usage.total_tokens or 0) if usage else 0
        steps = len(result.all_messages()) // 2 or 1
        clean_text = re.sub(r"<think>.*?</think>", "", str(result.output), flags=re.DOTALL).strip()
        return AgentResult(
            answer=clean_text,
            steps=steps,
            total_tokens=total_tokens,
            duration_sec=duration,
            tool_calls_made=deps.calls,
            stopped_by_limit=False,
        )
    except UsageLimitExceeded:
        duration = round(time.perf_counter() - start_time, 3)
        limit_msg = (
            f"Я достиг максимального лимита шагов ({max_steps}) и не смог полностью завершить задачу. "
            "Пожалуйста, уточните ваш запрос или разбейте его на несколько простых вопросов."
        )
        return AgentResult(
            answer=limit_msg,
            steps=max_steps,
            total_tokens=0,
            duration_sec=duration,
            tool_calls_made=deps.calls,
            stopped_by_limit=True,
        )
    except Exception as exc:
        duration = round(time.perf_counter() - start_time, 3)
        return AgentResult(
            answer=f"Ошибка выполнения PydanticAI: {exc}",
            steps=1,
            total_tokens=0,
            duration_sec=duration,
            tool_calls_made=deps.calls,
            stopped_by_limit=False,
        )
