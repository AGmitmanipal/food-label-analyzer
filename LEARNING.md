# LabelLens — Engineering & Learning Guide

This guide explains how data moves through LabelLens, why each module is structured the way it is, and links to official documentation for every core technology.

---

## 1. Complete Request Lifecycle

1. **User selects one image in the browser** (`frontend/components/UploadZone.tsx`): performs quick client-side type/size checks and creates a local preview URL. Both label panels must be visible in that image to extract both.
2. **Multipart HTTP request** (`frontend/lib/api.ts`): sends `FormData` with the single `file` field to `POST /api/analyze`; the API rejects extra image fields.
3. **FastAPI route handler** (`routes/analyze.py`): applies per-IP sliding-window rate limiting and delegates all work to `pipeline.pipeline.run_pipeline()`.
4. **Image validation & sanitization** (`pipeline/image_validator.py`): Pillow verifies actual binary contents, guards against decompression bombs, applies EXIF orientation, re-encodes to strip GPS/XMP metadata, and resets the file pointer (`seek(0)`).
5. **Anthropic Files API upload** (`pipeline/file_upload.py`): uploads sanitized image bytes via `client.files.upload(...)` (no manual Base64 conversion) with bounded retries and timeouts, returning a `file_id`.
6. **Structured Vision extraction** (`pipeline/label_extractor.py`): calls `client.beta.messages.parse(..., betas=["files-api-2025-04-14"], output_format=NutritionLabel)` referencing the uploaded `file_id`.
7. **Guaranteed file cleanup** (`finally:` block in `pipeline/pipeline.py`): deletes every uploaded file via `client.files.delete(file_id)` whether extraction succeeded or failed.
8. **Deterministic nutrition engine** (`pipeline/nutrition_analyzer.py`): loads WHO/FSSAI/ICMR-NIN benchmarks from `data/nutrition_references.json`, converts compatible units, derives per-100g/per-serving/per-packet maps only when the mass/volume basis is known, computes `% daily reference`, runs consistency checks, and attaches expandable explanations.
9. **Ingredient analysis** (`pipeline/ingredient_analyzer.py`): matches extracted ingredients and INS/E-numbers against balanced, non-alarmist reference rules, flags allergens, and notes uncertainty when quantities are not declared.
10. **Approximate nutrition estimate** (`pipeline/score_calculator.py`): applies a simplified per-100 g/ml point model only for explicitly supported categories and when all required inputs are present, known, and not uncertain. This is not an official Nutri-Score implementation.
11. **Consumption guidance & response** (`pipeline/pipeline.py`): assembles plain-language, non-medical guidance and returns the validated `AnalysisResponse` JSON to Next.js.
12. **Client-side interactivity**: changing portion size runs purely in React state (`PortionCalculator.tsx`). Saving reports stores JSON in `localStorage` without images. Editing extracted values calls `POST /api/recalculate`, skipping Claude completely.

---

## 2. Key Engineering Concepts Explained

### Why `APIRouter` is used
`APIRouter(prefix="/api")` in `routes/analyze.py` keeps endpoint definitions separate from app setup (`main.py`). This makes it easy to mount versioned routers, group middleware, and test cleanly.

### Why `__init__.py` exists
`__init__.py` marks `models/`, `pipeline/`, and `routes/` as standard Python packages so imports like `from pipeline.image_validator import validate_image` resolve reliably across Python tooling and Pytest.

### How `UploadFile` and file pointers (`seek()`) work
FastAPI's `UploadFile` wraps a spooled temporary file (`upload_file.file`). Reading consumes the stream cursor forward to EOF. Calling `file.file.seek(0)` rewinds the cursor back to byte 0 so subsequent readers always see the full image.

### How Pillow validates images
Never trust `.jpg` extensions or browser MIME headers alone. Pillow's `Image.open()` reads magic bytes and headers; `verify()` validates structural integrity without decoding all pixels; then reopening and calling `ImageOps.exif_transpose()` + `load()` decodes safely under `Image.MAX_IMAGE_PIXELS` and re-encodes without EXIF/GPS metadata.

### How Anthropic Files API & Messages API work together
Instead of embedding large Base64 payloads inside every Messages request, `client.files.upload()` stores the validated binary once and returns a `file_id`. The Messages API references it with:
```python
{"type": "image", "source": {"type": "file", "file_id": file_id}}
```
Using `try/finally` ensures `client.files.delete(file_id)` runs even on errors or refusals.

### How Structured Outputs + Pydantic work
`client.beta.messages.parse(..., output_format=NutritionLabel)` constrains Claude's output to the JSON schema generated from Pydantic's `NutritionLabel` model and automatically parses it into a typed Python instance. Custom `@field_validator` and `@model_validator` hooks catch negative values, invalid units, and physically impossible numbers (e.g., >100 g protein per 100 g).

### Why nutrition math is kept deterministic
LLMs are used for visual extraction, but deterministic Python code handles unit conversions and daily percentages. The nutrition estimate is an application-specific approximation, not a validated health rating or a claim of adherence to the official Nutri-Score rules. Missing or uncertain required inputs result in no estimate.

---

## 3. Official Documentation Links

- **FastAPI:** [https://fastapi.tiangolo.com/](https://fastapi.tiangolo.com/)
- **Pydantic v2:** [https://docs.pydantic.dev/latest/](https://docs.pydantic.dev/latest/)
- **Pillow (PIL Fork):** [https://pillow.readthedocs.io/en/stable/](https://pillow.readthedocs.io/en/stable/)
- **Anthropic Messages & Vision API:** [https://docs.anthropic.com/en/docs/build-with-claude/vision](https://docs.anthropic.com/en/docs/build-with-claude/vision)
- **Anthropic Files API:** [https://docs.anthropic.com/en/docs/build-with-claude/files](https://docs.anthropic.com/en/docs/build-with-claude/files)
- **Anthropic Structured Outputs:** [https://docs.anthropic.com/en/docs/build-with-claude/structured-outputs](https://docs.anthropic.com/en/docs/build-with-claude/structured-outputs)
- **uv (Python package manager):** [https://docs.astral.sh/uv/](https://docs.astral.sh/uv/)
- **Next.js App Router:** [https://nextjs.org/docs/app](https://nextjs.org/docs/app)
- **Tailwind CSS:** [https://tailwindcss.com/docs](https://tailwindcss.com/docs)
- **Recharts:** [https://recharts.org/en-US/api](https://recharts.org/en-US/api)
- **Framer Motion:** [https://motion.dev/docs/react](https://motion.dev/docs/react)
- **Nutri-Score (Santé publique France):** [https://www.santepubliquefrance.fr/en/nutri-score](https://www.santepubliquefrance.fr/en/nutri-score)
- **WHO Healthy Diet:** [https://www.who.int/news-room/fact-sheets/detail/healthy-diet](https://www.who.int/news-room/fact-sheets/detail/healthy-diet)
- **FSSAI Regulations:** [https://fssai.gov.in/cms/food-safety-and-standards-regulations.php](https://fssai.gov.in/cms/food-safety-and-standards-regulations.php)
- **ICMR-NIN RDA Report (2020):** [https://www.nin.res.in/RDA_Full_Report_2020.html](https://www.nin.res.in/RDA_Full_Report_2020.html)
