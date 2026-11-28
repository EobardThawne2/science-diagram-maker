# Science Diagram Maker

Udhi Technologies internship assignment: generate and validate five animated GCSE science/math SVG diagrams, track token use and estimated costs, and review them on a browser dashboard.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY='your-key'
python generator.py
uvicorn app:app --reload
```

Open http://localhost:8000. On Windows PowerShell use .venv\Scripts\Activate.ps1 and $env:GEMINI_API_KEY='your-key'. Set GEMINI_MODEL to a model available to your account. The default follows the assignment's suggested gemini-3.5-flash-lite, but availability has not been verified. Set INPUT_USD_PER_MILLION and OUTPUT_USD_PER_MILLION according to actual pricing; the defaults are zero, not a claim of actual cost. Never commit your API key.

## Implementation

- generator.py: calls Gemini once per concept, with a single additional validation retry when a diagram fails; handles 429/503 errors with up to three retries and sums token usage across successful attempts.
- validator.py: checks SVG XML, coordinates, title and three text labels, animation, and unsafe/external content. **Known blocker:** conservative viewBox checking fails whenever text glyphs are present. Browser-based bounds validation is needed before any diagram can pass all checks. Animation extents also need validation.
- app.py: serves saved results and a live-generation endpoint.
- static/index.html: dashboard with sandboxed SVG preview, cost/retry display, localStorage-based approve/reject and reviewer notes. Browser-local review decisions persist through refresh in the same browser, but are not synchronized across reviewers.

## Results

| Concept | Pass/Fail | Cost | Retries |
|---|---|---|---|
| Pythagoras' theorem | Not run | N/A | N/A |
| Parts of a circle | Not run | N/A | N/A |
| Series circuit | Not run | N/A | N/A |
| Photosynthesis | Not run | N/A | N/A |
| States of matter | Not run | N/A | N/A |

results.json is initially empty. Complete the validator, run python generator.py with an API key and commit the real output before submitting.

## Failures and fixes

No live Gemini run has been executed. The viewBox/text-bounds limitation is unresolved. Record actual failures and fixes after testing.

## With one more day

Add browser-rendered bounding-box validation, animation extent checks, screenshot tests, per-reviewer server persistence, accessibility checks, and automated deployment tests.

## AI tools

ChatGPT assisted with the initial code scaffold and repository upload. Review all code and document any other tools used. Be ready to explain every line and make an edit live.

## Deployment

Deploy using Render Web Service with pip install -r requirements.txt as build command and uvicorn app:app --host 0.0.0.0 --port $PORT as start command. Set GEMINI_API_KEY, GEMINI_MODEL and accurate token pricing environment variables through Render, not the repository. Commit generated results.json so initial load makes no API call. Deployment has not been performed.
