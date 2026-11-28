import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from concepts import CONCEPTS
from generator import generate, GenerationError

BASE = Path(__file__).resolve().parent
app = FastAPI(title="Science Diagram Maker")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/api/results")
def results():
    path = BASE / "results.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

@app.post("/api/generate/{concept_id}")
async def generate_one(concept_id: str):
    concept = next((c for c in CONCEPTS if c["id"] == concept_id), None)
    if concept is None:
        raise HTTPException(status_code=404, detail="Unknown concept")
    try:
        return await generate(concept)
    except GenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
