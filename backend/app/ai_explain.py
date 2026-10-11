"""Plain-language explanation of an analysis result, written by an LLM.

Works with any OpenAI-compatible chat API (Gemini, Groq, Ollama, OpenRouter...),
chosen by LLM_BASE_URL / LLM_API_KEY / LLM_MODEL. The model never sees the media:
it only rewrites the facts extracted here, and is told not to add any."""
from __future__ import annotations

import httpx

from .config import settings

SYSTEM_PROMPT = (
    "You explain the result of a deepfake-detection tool to a non-expert, such as a teacher "
    "or an exam panel. Write about 150 words of plain English in two short paragraphs. "
    "No bullet points, no markdown, no headings. Use ONLY the facts in the JSON you are "
    "given: do not invent numbers, causes, people or claims. Explain what the verdict "
    "means, how confident the model is (turn the probability into everyday words), what "
    "any unusual measurements suggest in simple terms, and the most important limitation. "
    "If the verdict is UNCERTAIN, say clearly that the tool cannot tell either way. Never "
    "say the media is definitely real or definitely fake: this is a model's estimate."
)

DETAIL_KEYS = ("p_fake", "face_ratio", "frames", "uncertain_band", "seconds_analysed",
               "clip_seconds", "limitations", "fake_threshold", "real_threshold")


class AIUnavailable(Exception):
    """No LLM is configured; the UI shows that instead of an explanation."""


def facts(result: dict) -> dict:
    """The compact, image-free facts the LLM is allowed to use."""
    d = result.get("details") or {}
    f = {k: result.get(k) for k in ("media_type", "model", "decision", "score", "explanation")}
    f.update({k: d[k] for k in DETAIL_KEYS if k in d})
    for p in d.get("panels") or []:
        if not isinstance(p, dict):
            continue
        if p.get("type") == "measurements":
            items = p.get("items") or []
            f["measurements_checked"] = len(items)
            f["unusual_measurements"] = [
                {k: i.get(k) for k in ("name", "value", "percentile", "meaning", "why")}
                for i in items
                if i.get("p5") is not None and i.get("p95") is not None
                and not (i["p5"] <= i["value"] <= i["p95"])
            ]
        elif p.get("type") == "frames":
            f["heatmaps"] = ("Grad-CAM heatmaps were produced showing which face regions "
                             "most influenced the score")
    return f


def explain(result: dict) -> dict:
    if not settings.llm_api_key and "localhost" not in settings.llm_base_url:
        raise AIUnavailable("No AI provider is configured (set LLM_API_KEY in backend/.env).")
    import json
    r = httpx.post(
        f"{settings.llm_base_url.rstrip('/')}/chat/completions",
        headers={"Authorization": f"Bearer {settings.llm_api_key}"},
        json={
            "model": settings.llm_model,
            "temperature": 0.3,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(facts(result), ensure_ascii=False)},
            ],
        },
        timeout=90,
    )
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"].strip()
    return {"text": text, "model": settings.llm_model}
