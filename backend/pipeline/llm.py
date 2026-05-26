import os, json, re, logging, time
from typing import Any
from dotenv import load_dotenv
load_dotenv()

logger = logging.getLogger(__name__)
_token_usage = {"input": 0, "output": 0}

COST_TABLE = {
    "llama-3.3-70b-versatile":  {"input": 0.59, "output": 0.79},
    "llama-3.1-8b-instant":     {"input": 0.05, "output": 0.08},
    "gpt-4o-mini":              {"input": 0.15, "output": 0.60},
}

def reset_token_usage():
    _token_usage["input"] = 0
    _token_usage["output"] = 0

def get_cost_estimate() -> float:
    model = os.getenv("MODEL", "llama-3.1-8b-instant")
    rates = COST_TABLE.get(model, {"input": 0.05, "output": 0.08})
    return (_token_usage["input"] / 1_000_000 * rates["input"] +
            _token_usage["output"] / 1_000_000 * rates["output"])

def _fix_truncated_json(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r',\s*$', '', raw)

    in_string = False
    escaped   = False
    for ch in raw:
        if escaped:
            escaped = False
            continue
        if ch == '\\':
            escaped = True
            continue
        if ch == '"':
            in_string = not in_string

    if in_string:
        raw += '"'

    raw = re.sub(r',\s*$', '', raw.rstrip())

    stack = []
    in_str = False
    esc    = False
    for ch in raw:
        if esc:
            esc = False
            continue
        if ch == '\\' and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch in ('{', '['):
                stack.append(ch)
            elif ch == '}' and stack and stack[-1] == '{':
                stack.pop()
            elif ch == ']' and stack and stack[-1] == '[':
                stack.pop()

    for bracket in reversed(stack):
        raw += ']' if bracket == '[' else '}'

    return raw

def _clean_json(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"^```json\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"^```\s*", "", raw)
    raw = re.sub(r"```$", "", raw)
    raw = raw.strip()
    match = re.search(r'\{.*', raw, re.DOTALL)
    if match:
        raw = match.group(0)
    return _fix_truncated_json(raw)

def call_llm(system_prompt: str, user_prompt: str,
             expect_json: bool = True, temperature: float = 0.2) -> Any:
    model   = os.getenv("MODEL", "llama-3.1-8b-instant")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("No OPENAI_API_KEY found in .env")

    full_system = system_prompt
    if expect_json:
        full_system += (
            "\n\nCRITICAL RULES:"
            "\n1. Return VALID JSON ONLY. No markdown. No backticks."
            "\n2. Start with { and end with }."
            "\n3. Be concise — use short field names, minimal nesting."
            "\n4. Max 3 items in any array. Do not over-generate."
        )

    from openai import OpenAI
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=model,
                temperature=temperature,
                max_tokens=4000,
                messages=[
                    {"role": "system", "content": full_system},
                    {"role": "user",   "content": user_prompt},
                ],
            )
            _token_usage["input"]  += response.usage.prompt_tokens
            _token_usage["output"] += response.usage.completion_tokens
            raw = response.choices[0].message.content

            if not expect_json:
                return raw

            cleaned = _clean_json(raw)
            return json.loads(cleaned)

        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse failed attempt {attempt+1}: {e}")
            logger.warning(f"Raw (first 200): {raw[:200]}")
            if attempt == 2:
                raise ValueError(f"LLM returned invalid JSON after 3 attempts: {e}")

        except Exception as e:
            msg = str(e)
            if "rate_limit" in msg or "429" in msg:
                logger.warning(f"Rate limit — waiting 10s...")
                time.sleep(10)
            else:
                logger.error(f"LLM call failed: {e}")
                raise RuntimeError(f"LLM call failed: {e}")