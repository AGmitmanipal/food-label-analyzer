# LabelLens — AI-Powered Food Label Analyzer

LabelLens is a full-stack food label analyzer that lets users upload one photo of a packaged food label, extracts structured data using the **Anthropic Claude API** (Vision + Files API + Structured Outputs), and performs **deterministic Python nutrition analysis**, ingredient explanations, a clearly labeled approximate nutrition estimate, and consumption guidance. Include the nutrition facts and ingredients panels in the same image when you want both analyzed.

> **Privacy note:** Uploaded images are validated and stripped of EXIF metadata before being uploaded to Anthropic's Files API, and are deleted immediately after processing inside a `try/finally` block. Scan history is saved strictly on the user's device (`localStorage`) without storing original images.

---

## Features

- **Strict image validation (Pillow):** Checks actual image contents (JPEG, PNG, WebP), enforces size/dimension/pixel limits, guards against decompression bombs, fixes EXIF orientation, and strips metadata.
- **Anthropic Files API integration:** Uploads validated images directly (no manual Base64 conversion) with bounded retries, timeouts, and guaranteed cleanup via `try/finally`.
- **Structured label extraction:** Uses `client.beta.messages.parse` with Pydantic (`NutritionLabel`) and `betas=["files-api-2025-04-14"]`. Treats all text inside images as untrusted data to defend against prompt injection.
- **Deterministic nutrition engine:** Computes per-serving, per-100g/ml, and whole-packet values, safe unit conversions, daily reference percentages (WHO, FSSAI, ICMR-NIN), and mathematical consistency checks in Python—never asking Claude to invent scores or percentages.
- **Expandable nutrient explanations:** Plain-language explanations for calories, protein, carbohydrates, total & added sugars, fats, fibre, sodium, and cholesterol with authoritative source links.
- **Ingredient-by-ingredient analysis:** Searchable, filterable, non-alarmist assessment of ingredients, allergens, and INS/E-numbers. Never infers quantities from list order alone.
- **Approximate nutrition estimate:** A reproducible, simplified per-100g/ml point model for explicitly recognized general solid-food and beverage categories. It is not an official Nutri-Score implementation and is unavailable when required values are missing, uncertain, or on an unknown basis.
- **Interactive portion calculator:** Client-side calculation for ½ serving, 1 serving, 2 servings, entire packet, or custom grams/ml with zero extra AI calls.
- **Review & edit extracted values:** Correct unclear readings and recalculate deterministically via `POST /api/recalculate`.
- **Product comparison & PDF export:** Compare two saved products per 100g/ml by preference (higher protein, lower added sugar, higher fibre, lower sodium) and download a clean PDF report generated with `jsPDF`.

---

## Architecture

```mermaid
flowchart LR
    U[User / Browser] -->|Upload one image| FE[Next.js Frontend]
    FE -->|POST /api/analyze| API[FastAPI Backend]
    API --> VAL[image_validator.py<br/>Pillow sanitize]
    VAL --> UP[file_upload.py<br/>Anthropic Files API]
    UP --> EXT[label_extractor.py<br/>Claude Vision + Structured Output]
    EXT -->|finally: delete| DEL[Anthropic file cleanup]
    EXT --> NUT[nutrition_analyzer.py<br/>WHO / FSSAI / ICMR-NIN]
    NUT --> SCR[score_calculator.py<br/>Approximate estimate]
    NUT --> ING[ingredient_analyzer.py<br/>Safe rules + Codex]
    SCR --> API
    ING --> API
    API -->|AnalysisResponse JSON| FE
    FE -->|Local only| LS[(localStorage History)]
```

---

## Folder Structure

```text
food-label-analyzer/
├── backend/
│   ├── main.py                   # FastAPI app, CORS, exception handling, logging
│   ├── config.py                 # Env settings, lazy Anthropic client, logging setup
│   ├── routes/
│   │   └── analyze.py            # GET /api/health, POST /api/analyze, POST /api/recalculate
│   ├── pipeline/
│   │   ├── image_validator.py    # Pillow validation, EXIF transpose, metadata stripping
│   │   ├── file_upload.py        # Anthropic Files API upload & guaranteed cleanup
│   │   ├── label_extractor.py    # Claude Vision + Files API + tool-use structured extraction
│   │   ├── nutrition_analyzer.py # Unit conversions, daily % ref, basis scaling, checks
│   │   ├── ingredient_analyzer.py# Non-alarmist ingredient, additive & allergen analysis
│   │   ├── score_calculator.py   # Conservative, application-specific nutrition estimate
│   │   └── pipeline.py           # Pipeline orchestration & consumption guidance
│   ├── models/
│   │   └── schemas.py            # Pydantic schemas with plausibility validation
│   ├── prompts/
│   │   ├── extraction_prompt.txt # Prompt-injection-hardened label extraction instructions
│   │   └── ingredient_prompt.txt # Reference rules for ingredient explanations
│   ├── data/
│   │   └── nutrition_references.json # WHO, FSSAI, ICMR-NIN verified adult reference values
│   ├── tests/                    # Pytest suite (mocked Claude API + TestClient)
│   ├── .env.example
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/                     # Next.js App Router + TypeScript + Tailwind CSS UI
│   ├── app/                      # layout.tsx, globals.css, page.tsx
│   ├── components/               # Header, UploadZone, ScoreBadge, NutrientBreakdown, etc.
│   ├── lib/                      # api.ts, utils.ts, storage.ts, pdf-export.ts, sample-data.ts
│   └── types/                    # nutrition.ts (mirrors backend AnalysisResponse)
├── README.md
└── LEARNING.md
```

---

## Setup & Running Locally

### 1. Backend (Python + uv)

```bash
cd backend

# Configure environment variables
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY and CLAUDE_MODEL

# Install the exact locked dependencies
uv sync

# Run FastAPI server
uv run uvicorn main:app --reload --port 8000
```

Backend environment variables (`.env`):

| Variable | Description | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key (backend only, never expose publicly) | *(required)* |
| `CLAUDE_MODEL` | Claude model ID supporting Vision & Structured Outputs | *(required)* |
| `MAX_UPLOAD_SIZE_MB` | Max upload size per image in MB | `10` |
| `FRONTEND_URL` | Allowed CORS origin(s), comma-separated | `http://localhost:3000` |
| `RATE_LIMIT_PER_MINUTE` | Max `POST /api/analyze` requests per IP per minute | `20` |
| `ANTHROPIC_TIMEOUT_SECONDS` | Request timeout for Anthropic SDK calls | `60` |
| `LOG_LEVEL` | Python log level | `INFO` |

### 2. Frontend (Next.js)

```bash
cd frontend
cp .env.local.example .env.local
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

Frontend environment variable (`frontend/.env.local`):

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Returns service status, `ai_configured`, and max upload size |
| `POST` | `/api/analyze` | `multipart/form-data` with one required `file`; additional image fields are rejected |
| `POST` | `/api/recalculate` | Accepts a corrected `NutritionLabel` JSON and recalculates deterministically (0 AI calls) |

Example `curl`:

```bash
curl -X POST http://localhost:8000/api/analyze \
  -F "file=@complete_food_label.jpg"
```

The frontend accepts one image per analysis. If the ingredients panel is separate, include both panels in one photo or analyze a single panel. A separate `ingredients_file` upload is not supported.

---

## Nutritional Scoring Methodology

- **Method:** LabelLens uses a simplified, application-specific point estimate inspired by Nutri-Score concepts. It has **not** been validated against the official Nutri-Score algorithm and must not be interpreted as an official grade or medical advice.
- **Supported categories:** Only explicitly recognized general solid-food and beverage labels are handled. Unknown and specialized categories receive no estimate; separate category-specific rules are not implemented.
- **Required data:** Energy, total sugars, saturated fat, sodium (or salt), dietary fibre, and protein must all be readable and not marked uncertain. Added sugars do not substitute for total sugars. Missing values are not treated as zero.
- **Basis:** Values must be expressed per 100 g for supported solid-food categories or per 100 ml for beverages, either directly or derivable from a serving/package quantity with a known compatible unit. An unknown or incompatible basis makes the estimate unavailable.
- **0–100 display view:** An application-specific visualization of this estimate, not an official Nutri-Score value.
- **Limitations:** The simplified model omits fruit/vegetable/legume/nut composition and does not implement specialized category rules. Its output is an educational approximation, not a validated health rating.

---

## Running Tests

```bash
# Backend tests (all Anthropic API calls are mocked)
uv run pytest -v

# Frontend production build & lint
cd frontend
npm run build
npm run lint
```

---

## Known Limitations

- The simplified estimate is not validated against the official Nutri-Score algorithm, omits fruit/vegetable/legume/nut composition, and does not implement specialized product-category rules.
- Ingredient analysis relies on a curated local reference table; unfamiliar ingredients are labeled `Insufficient information` rather than inventing claims.
- Rate limiting is currently in-memory per server process (use Redis or an API gateway for multi-instance deployments).
- Live Claude Vision extraction requires a valid `ANTHROPIC_API_KEY` and `CLAUDE_MODEL` in `.env`.
