import json
import logging
import re
import time
from typing import Type, TypeVar
import openai
from pydantic import BaseModel, ValidationError
from openai import OpenAI

from config import settings

logger = logging.getLogger("research_agent.llm")
T = TypeVar("T", bound=BaseModel)


class CallTelemetry:
    def __init__(self):
        self.total_llm_calls = 0
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_tasks_run = 0

    def record_call(self, prompt_tokens: int, completion_tokens: int):
        self.total_llm_calls += 1
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens


telemetry = CallTelemetry()


def get_client() -> OpenAI:
    return OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
    )


def log_telemetry(system: str, user: str, output: str, prompt_tokens: int, completion_tokens: int, latency: float, schema_name: str | None = None):
    entry = {
        "timestamp": time.time(),
        "schema": schema_name,
        "latency_sec": round(latency, 3),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "system": system,
        "user": user,
        "output": output,
    }
    try:
        with open(settings.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception as e:
        logger.warning("Could not write call log: %s", e)


def llm_text(system: str, user: str, max_tokens: int = 1500, temperature: float = 0.2, retries: int = 4) -> str:
    """
    Standard text completion for free-form outputs (e.g., final synthesis).
    """
    if telemetry.total_llm_calls >= settings.global_max_llm_calls:
        raise RuntimeError(f"Global LLM call limit reached ({settings.global_max_llm_calls})")

    client = get_client()
    last_err: Exception | None = None
    
    for attempt in range(retries + 1):
        try:
            start_time = time.time()
            response = client.chat.completions.create(
                model=settings.llm_model,
                temperature=temperature,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            
            latency = time.time() - start_time
            usage = response.usage
            p_tokens = usage.prompt_tokens if usage else 0
            c_tokens = usage.completion_tokens if usage else 0
            telemetry.record_call(p_tokens, c_tokens)

            content = response.choices[0].message.content or ""
            log_telemetry(system, user, content, p_tokens, c_tokens, latency, schema_name="text")
            return content
        except openai.RateLimitError as rate_e:
            last_err = rate_e
            wait_time = max(5.0 * (attempt + 1), 6.0)
            msg = str(rate_e)
            m = re.search(r"try again in\s+(?:(\d+)m)?\s*([\d.]+)s", msg)
            if m:
                mins = float(m.group(1) or 0)
                secs = float(m.group(2) or 0)
                wait_time = max(mins * 60 + secs + 2.0, wait_time)
            logger.warning("llm_text rate limit on attempt %d/%d. Waiting %.1fs...", attempt + 1, retries + 1, wait_time)
            time.sleep(wait_time)
        except Exception as e:
            last_err = e
            logger.warning("llm_text error on attempt %d/%d: %s", attempt + 1, retries + 1, e)

    raise ValueError(f"Failed llm_text after {retries + 1} attempts: {last_err}")


def llm_structured(
    system: str,
    user: str,
    schema: Type[T],
    max_tokens: int = 1500,
    temperature: float = 0.0,
    retries: int = 4
) -> T:
    """
    Structured extraction strictly utilizing Pydantic models.
    Tries OpenAI structured output parsing (`parse`), with fallback to JSON schema validation.
    No regex or brittle string slicing is used.
    """
    if telemetry.total_llm_calls >= settings.global_max_llm_calls:
        raise RuntimeError(f"Global LLM call limit reached ({settings.global_max_llm_calls})")

    client = get_client()
    last_err: Exception | None = None

    # Ensure minimum token headroom to prevent JSON truncation
    token_limit = max(max_tokens, 800)
    schema_name = schema.__name__

    json_instruction = (
        f"\nYou must output a valid JSON object strictly conforming to the {schema_name} schema. "
        "Start your response immediately with the opening curly brace '{' without any preamble, explanation, markdown fences, or conversational text."
    )
    system_prompt = system if json_instruction in system else f"{system}\n{json_instruction}"

    for attempt in range(retries + 1):
        if telemetry.total_llm_calls >= settings.global_max_llm_calls:
            raise RuntimeError(f"Global LLM call limit reached ({settings.global_max_llm_calls})")

        start_time = time.time()
        try:
            # First attempt: Try OpenAI native beta.chat.completions.parse with Pydantic model
            try:
                user_content = user if attempt == 0 else f"{user}\nNote: respond with valid JSON starting immediately with '{{'."
                completion = client.beta.chat.completions.parse(
                    model=settings.llm_model,
                    temperature=temperature,
                    max_tokens=token_limit,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                    response_format=schema,
                )
                latency = time.time() - start_time
                usage = completion.usage
                p_tokens = usage.prompt_tokens if usage else 0
                c_tokens = usage.completion_tokens if usage else 0
                telemetry.record_call(p_tokens, c_tokens)

                parsed = completion.choices[0].message.parsed
                if parsed is not None:
                    log_telemetry(system_prompt, user, parsed.model_dump_json(), p_tokens, c_tokens, latency, schema_name=schema_name)
                    return parsed
            except openai.RateLimitError:
                raise
            except Exception as parse_e:
                logger.debug("Beta parse failed, attempting json_object fallback: %s", parse_e)
                fallback_comp = client.chat.completions.create(
                    model=settings.llm_model,
                    temperature=temperature,
                    max_tokens=token_limit,
                    messages=[
                        {"role": "system", "content": f"{system_prompt}\nJSON Schema: {json.dumps(schema.model_json_schema())}"},
                        {"role": "user", "content": f"{user}\nNote: respond strictly with valid JSON conforming to {schema_name}. Start immediately with '{{'."},
                    ],
                    response_format={"type": "json_object"},
                )
                latency = time.time() - start_time
                usage = fallback_comp.usage
                p_tokens = usage.prompt_tokens if usage else 0
                c_tokens = usage.completion_tokens if usage else 0
                telemetry.record_call(p_tokens, c_tokens)

                raw_content = fallback_comp.choices[0].message.content or "{}"
                cleaned = raw_content.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                elif cleaned.startswith("```"):
                    cleaned = cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()

                validated = schema.model_validate_json(cleaned)
                log_telemetry(system_prompt, user, cleaned, p_tokens, c_tokens, latency, schema_name=schema_name)
                return validated

        except openai.RateLimitError as rate_e:
            last_err = rate_e
            wait_time = max(5.0 * (attempt + 1), 6.0)
            msg = str(rate_e)
            m = re.search(r"try again in\s+(?:(\d+)m)?\s*([\d.]+)s", msg)
            if m:
                mins = float(m.group(1) or 0)
                secs = float(m.group(2) or 0)
                wait_time = max(mins * 60 + secs + 2.0, wait_time)
            logger.warning(
                "Rate limit (429) hit on attempt %d/%d for %s (Error: %s). Backing off for %.1fs...",
                attempt + 1, retries + 1, schema_name, rate_e, wait_time
            )
            time.sleep(wait_time)
        except openai.BadRequestError as bad_req_e:
            last_err = bad_req_e
            failed_gen = ""
            if hasattr(bad_req_e, "body") and isinstance(bad_req_e.body, dict):
                failed_gen = bad_req_e.body.get("failed_generation", "")
            logger.warning(
                "Groq API 400 Grammar Failure on attempt %d/%d for %s: %s | Failed generation: %s",
                attempt + 1, retries + 1, schema_name, bad_req_e, failed_gen
            )
        except ValidationError as val_e:
            last_err = val_e
            logger.warning(
                "Pydantic ValidationError on attempt %d/%d for %s: %s",
                attempt + 1, retries + 1, schema_name, val_e
            )
        except Exception as e:
            last_err = e
            logger.warning(
                "Structured extraction unexpected error on attempt %d/%d for %s: %s",
                attempt + 1, retries + 1, schema_name, e
            )

    raise ValueError(f"Failed to generate valid {schema_name} after {retries + 1} attempts: {last_err}")
