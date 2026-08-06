import json
import re

from anthropic import Anthropic

from app.config import settings
from app.profiling import build_summary_for_ai

PROMPT_TEMPLATE = """You are a data analyst. Given this dataset summary, identify the most \
interesting, surprising, or decision-relevant findings. Respond with ONLY a JSON array \
(no markdown fences, no preamble) of 3 to 6 objects, each with keys:
- "title": under 10 words
- "detail": 1-2 plain-English sentences
- "importance": "high", "medium", or "low"
- "type": "trend", "anomaly", "correlation", "distribution", or "data-quality"

Dataset summary:
{summary}"""


def generate_insights(profile: dict) -> list[dict]:
    """
    Calls the Claude API with a compact statistical summary of the dataset
    (never the raw rows) and asks for a ranked list of plain-English findings.
    Raises on API failure — the caller (Celery task) is responsible for
    marking the dataset's insights_status as failed.
    """
    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured on the server.")

    client = Anthropic(api_key=settings.anthropic_api_key)
    summary = build_summary_for_ai(profile)

    message = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1000,
        messages=[{"role": "user", "content": PROMPT_TEMPLATE.format(summary=summary)}],
    )

    text = "".join(block.text for block in message.content if block.type == "text")
    text = re.sub(r"```json|```", "", text).strip()

    try:
        parsed = json.loads(text)
        if not isinstance(parsed, list):
            raise ValueError("Expected a JSON array")
        return parsed
    except (json.JSONDecodeError, ValueError) as e:
        raise RuntimeError(f"Could not parse insights from the model response: {e}") from e
