"""Gemini-backed SVG generation with bounded retry and usage accounting."""
import asyncio
import json
import os
import re
import httpx
from concepts import CONCEPTS
from validator import validate_svg

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

class GenerationError(RuntimeError):
    pass

def _clean_svg(text):
    match = re.search(r"<svg\b[\s\S]*?</svg>", text)
    return match.group(0).strip() if match else text.strip()

async def _call_model(client, prompt):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise GenerationError("GEMINI_API_KEY is missing on the server")
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = API_URL.format(model=model)
    payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4}}
    for attempt in range(4):
        try:
            response = await client.post(url, headers={"x-goog-api-key": key}, json=payload, timeout=75)
        except httpx.RequestError as exc:
            raise GenerationError("Gemini request failed") from exc
        if response.status_code in (429, 503) and attempt < 3:
            await asyncio.sleep(2 ** attempt)
            continue
        if response.is_error:
            raise GenerationError(f"Gemini returned HTTP {response.status_code}")
        body = response.json()
        try:
            answer = "".join(p.get("text", "") for p in body["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError, TypeError):
            raise GenerationError("Gemini returned no text content")
        return answer, body.get("usageMetadata", {}), attempt, model
    raise GenerationError("Retry limit exceeded")

async def generate(concept):
    instructions = ("Return ONLY a self-contained SVG XML. Use xmlns='http://www.w3.org/2000/svg' and viewBox='0 0 600 360'. "
                    "SVG must contain a <title>, at least three <text> labels and at least one <animate> element. "
                    "Make a correct, attractive educational diagram for GCSE learners. Use simple rect/circle/ellipse/line/text shapes. "
                    "Keep ALL elements and text comfortably inside the viewBox. Avoid transforms, paths, scripts, images, fonts, "
                    "external resources, URLs and event handlers. Use dark text on a light background. "
                    "Science concept: " + concept["name"] + ". " + concept["prompt"])
    stats = {"model": None, "input_tokens": 0, "output_tokens": 0, "estimated_cost_usd": 0.0, "retries": 0}
    svg = ""
    checks = {}
    async with httpx.AsyncClient() as client:
        for validation_attempt in range(2):
            text, usage, api_retries, model = await _call_model(client, instructions)
            svg = _clean_svg(text)
            checks = validate_svg(svg)
            stats["model"] = model
            stats["input_tokens"] += usage.get("promptTokenCount", 0)
            stats["output_tokens"] += usage.get("candidatesTokenCount", 0)
            stats["retries"] += api_retries
            if all(checks.values()): break
            if validation_attempt == 0:
                stats["retries"] += 1
                failed = [k for k,v in checks.items() if not v]
                instructions += "\nPrevious SVG failed checks: " + ", ".join(failed) + ". Fix those failures and regenerate from scratch."
    input_rate = float(os.getenv("INPUT_USD_PER_MILLION", "0"))
    output_rate = float(os.getenv("OUTPUT_USD_PER_MILLION", "0"))
    stats["estimated_cost_usd"] = round((stats["input_tokens"] * input_rate + stats["output_tokens"] * output_rate) / 1_000_000, 8)
    return {**concept, "svg": svg if all(checks.values()) else "", "checks": checks, "passed": all(checks.values()), **stats}

async def generate_all():
    results = []
    for concept in CONCEPTS:
        try:
            results.append(await generate(concept))
        except GenerationError as error:
            results.append({**concept, "svg": "", "checks": {}, "passed": False, "error": str(error), "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), "input_tokens": 0, "output_tokens": 0, "estimated_cost_usd": 0, "retries": 0})
    with open("results.json", "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)
    return results

if __name__ == "__main__":
    asyncio.run(generate_all())
