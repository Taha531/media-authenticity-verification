"""Plain-language explanation of an analysis result, written by an LLM.

Works with any OpenAI-compatible chat API (Gemini, Groq, Ollama, OpenRouter...),
chosen by LLM_BASE_URL / LLM_API_KEY / LLM_MODEL. The model never sees the media:
it only rewrites the facts extracted here, and is told not to add any."""
from __future__ import annotations

import time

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
    "say the media is definitely real or definitely fake: this is a model's estimate. "
    "Never use technical names: no measurement identifiers (words joined by underscores), "
    "and no terms like SRM, TSC, Grad-CAM, percentile, p_fake or certainty score. Describe "
    "each finding in everyday words using its 'in_plain_words' and 'compared_to_real_videos' "
    "fields, and give the probability as a percentage."
)

# Everyday wording for the video model's temporal measurements (tsc_descriptors_np).
PLAIN = {
    "flicker_index": "the balance between fast flicker in the finest detail and slow, broad change",
    "temporal_whiteness": "whether the finest detail flickers randomly over time, as real camera noise does",
    "temporal_whiteness_coarse": "whether the broader image detail changes randomly over time, as real footage does",
    "temporal_peakiness": "whether flicker is concentrated at one steady rate, which editing tools can leave behind",
    "temporal_hf_ratio": "how much of the change over time is quick flicker rather than slow change",
    "radial_hf_ratio": "how much of the picture's energy sits in fine detail rather than broad shapes",
    "fine_ring_acf1": "how similar the fine detail stays from one frame to the next; very similar can mean computer-generated",
    "coarse_ring_acf1": "how similar the broad image structure stays from one frame to the next",
    "spectral_drift": "how much the overall texture of the picture drifts during the clip",
    "map_energy": "the overall amount of frame-to-frame texture change",
}


def _compared(pct) -> str:
    if pct is None:
        return ""
    return (f"higher than {pct:.0f}% of real videos" if pct >= 50
            else f"lower than {100 - pct:.0f}% of real videos")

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
                {"in_plain_words": PLAIN.get(i.get("name"), i.get("meaning") or ""),
                 "compared_to_real_videos": _compared(i.get("percentile")),
                 "why_it_matters": i.get("why") or ""}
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
    payload = {
        "model": settings.llm_model,
        "temperature": 0.3,
        **({"reasoning_effort": settings.llm_reasoning_effort} if settings.llm_reasoning_effort else {}),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(facts(result), ensure_ascii=False)},
        ],
    }
    for attempt in range(2):                      # one retry on "busy" / rate-limit answers
        r = httpx.post(f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                       headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                       json=payload, timeout=90)
        if r.status_code not in (429, 503) or attempt:
            break
        time.sleep(2)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"].strip()
    return {"text": text, "model": settings.llm_model}
