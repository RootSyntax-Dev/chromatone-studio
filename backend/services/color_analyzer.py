"""Gemini Vision AI personal color and style analysis service."""

from __future__ import annotations

import asyncio
import logging
import time

from backend.config import get_gemini_api_key, get_gemini_model
from backend.schemas import AnalysisResult

logger = logging.getLogger(__name__)

# Starter swatches used solely by GET /api/palettes before a user runs /api/analyze.
SEASONAL_PALETTES: dict[str, list[dict[str, str]]] = {
    "Deep Winter": [
        {"name": "Obsidian Navy", "hex": "#121E36"},
        {"name": "Royal Cobalt", "hex": "#1D4ED8"},
        {"name": "Pine Emerald", "hex": "#065F46"},
        {"name": "Oxblood", "hex": "#6B1229"},
        {"name": "Icy Silver", "hex": "#DCE3EC"},
    ],
    "Soft Autumn": [
        {"name": "Terracotta", "hex": "#C86D51"},
        {"name": "Olive Moss", "hex": "#6B7F5E"},
        {"name": "Warm Taupe", "hex": "#A89483"},
        {"name": "Dusty Teal", "hex": "#4E7A7B"},
        {"name": "Muted Mustard", "hex": "#C99E4C"},
    ],
    "Light Spring": [
        {"name": "Warm Coral", "hex": "#F47C6A"},
        {"name": "Mint Leaf", "hex": "#6EE7B7"},
        {"name": "Buttercream", "hex": "#FDE68A"},
        {"name": "Periwinkle", "hex": "#818CF8"},
        {"name": "Camel", "hex": "#C29B61"},
    ],
    "Cool Summer": [
        {"name": "Dusty Rose", "hex": "#C08497"},
        {"name": "Slate Blue", "hex": "#5B7C99"},
        {"name": "Plum Berry", "hex": "#7E3B63"},
        {"name": "Seafoam", "hex": "#7FB3A8"},
        {"name": "Soft Navy", "hex": "#2B3A67"},
    ],
}

SYSTEM_INSTRUCTION = """You are a master 12-season personal color analyst, facial geometry specialist, and wardrobe stylist.
Before performing any color analysis, act as a strict visual gatekeeper: verify that the image shows a clear, unobstructed, well-lit, front-facing (or near front-facing) real human face. If not, reject it with is_valid_face=false and a clear rejection_reason—never invent or guess a color analysis for landscapes, objects, documents, pets, blank screens, covered faces, or overly dark/blurry photos.
When is_valid_face is true, never default to any preset season (never default to Deep Winter or any template); derive every field exclusively from the visual evidence in the uploaded front-facing selfie."""

ANALYSIS_PROMPT = """Inspect the uploaded image with clinical computer-vision precision, then return STRICT JSON matching the response schema.

0. **STRICT FACE & IMAGE QUALITY GATEKEEPER (CHECK FIRST)**:
   - Set `is_valid_face` to `true` ONLY IF:
     - A real human face is clearly visible and front-facing (or near front-facing).
     - The face and skin are unobstructed (no face masks, hands, sunglasses, or heavy shadows covering the skin).
     - Lighting and sharpness are sufficient to accurately read skin undertone, natural hair color, and eye color (no extreme color filters, black-and-white images, severe motion blur, or near-black darkness).
   - Set `is_valid_face` to `false` if the image contains NO human face (e.g., landscapes, objects, food, documents, screenshots, pets/animals, blank/black frames), a heavily blurred/pixelated face, extreme tint filters, a face turned completely away, or a covered face.
   - If `is_valid_face` is `false`:
     - Set `rejection_reason` to a specific, helpful message explaining what went wrong, such as:
       - "No clear human face detected. Please upload or capture a well-lit, front-facing selfie."
       - "The photo is too dark or blurry to detect skin undertone accurately."
       - "Your face is partially covered—please upload an unobstructed photo without masks, hands, or sunglasses."
       - "Heavy color filters or black-and-white grading prevent accurate undertone reading—please use an unedited photo."
     - Leave the color analysis lists empty (`[]`) and stop there.
   - If `is_valid_face` is `true`:
     - Set `rejection_reason` to `null` and complete steps 1–6 below.

Required visual inspection steps:
1. **Skin Undertone (Ignore Background & Clothing Color Cast)**:
   - Sample and compare the exposed skin pixels along the **neck, jawline, and forehead** (avoiding shadows, specular highlights, and color bounce from background walls or the shirt currently worn).
   - Determine whether the underlying skin tone leans **Warm** (golden, peach, apricot, warm yellow-olive), **Cool** (pink, rosy, blue-red, cool olive), or **Neutral** (Neutral-Warm / Neutral-Cool).

2. **Natural Hair & Eye Color**:
   - Inspect natural hair root/strand color and iris color, noting both **exact shade** and **depth** (e.g., "Warm honey-blonde hair with clear turquoise-blue eyes", "Ash dark-brown hair with cool slate-grey eyes", "Jet-black hair with deep espresso eyes", "Copper-auburn hair with warm moss-hazel eyes").

3. **Value & Contrast Level**:
   - Measure the luminance difference between **skin luminance** and **hair / eyebrow / iris luminance** (High Contrast, Medium-High Contrast, Medium Contrast, Medium-Low Contrast, or Low Contrast) plus overall depth (Light, Medium, Deep) and chroma (Bright/Clear vs. Soft/Muted).

4. **Facial Geometry**:
   - Inspect facial landmarks (forehead width, cheekbone prominence, jawline angle/taper, and face length-to-width ratio) to classify the exact `face_shape` (e.g., Oval, Round, Square, Heart, Diamond, Oblong, Pear).

5. **Dynamic 12-Season Classification**:
   - Classify strictly into the exact 12-season system based on Undertone + Value + Chroma + Contrast:
     - **Spring**: Light Spring, Warm Spring (True Spring), Bright Spring
     - **Summer**: Light Summer, Cool Summer (True Summer), Soft Summer
     - **Autumn**: Soft Autumn, Warm Autumn (True Autumn), Deep Autumn
     - **Winter**: Deep Winter, Cool Winter (True Winter), Bright Winter
   - Assess `build_estimate` from the visible neck length, shoulder line, and collarbone proportions in the selfie to guide neckline, collar, and upper-body silhouette styling.

Output rules (ONLY when `is_valid_face` is `true` — exact counts & valid #RRGGBB hex codes):
- `is_valid_face`: `true`
- `rejection_reason`: `null`
- `season`: exact 12-season name
- `tags`: exactly 3 short trait tags matching the season (e.g. ["Warm", "Muted", "Low Contrast"])
- `features`: `{ undertone, contrast, face_shape, hair_eye_summary, build_estimate }`
- `what_this_means`: exactly 3 short, specific bullet points referencing their observed features
- `best_palette_hex`: exactly 12 distinct #RRGGBB hex codes tailored to this season
- `dark_colors`: exactly 5 `{ name, hex, note }` Dark & Rich anchor shades (each `note` is a crisp 1-line benefit like "Sharpens jawline & brightens skin")
- `light_colors`: exactly 5 `{ name, hex, note }` Light & Soft highlight shades (each `note` is a crisp 1-line styling benefit)
- `versatile_colors`: exactly 5 `{ name, hex, note }` Versatile Neutrals & everyday core shades (each `note` is a crisp 1-line pairing tip)
- `colors_to_avoid`: exactly 5 `{ name, hex, note }` unflattering shades (each `note` explains specifically why it clashes with the user's undertone/contrast)
- `clothing_types`: exactly 4 flattering garment/neckline/silhouette recommendations
- `best_fabrics`: exactly 5 `{ name, hex }` fabric recommendations with matching swatch hex codes
- `accessories`: exactly 5 metal/eyewear/bag/watch recommendations tailored to undertone & contrast
- `fashion_tips`: exactly 4 actionable styling rules specific to their features and build
- `final_verdict`: 1 punchy summary sentence tailored to this person

6. **Color Name-to-Hex Sanity Check (CRITICAL — Verify Every Swatch Before Output)**:
   - Double-check that EVERY color object's `hex` strictly and accurately matches its `name` in RGB/HSL color space:
     - Warm tans / browns / earth tones (`Warm Camel` ≈ `#C19A6B`, `Terracotta` ≈ `#C86D51`, `Mustard` ≈ `#CA8A04`, `Espresso` ≈ `#4B362A`) MUST have warm red-dominant RGB (`R > B`, never purple, blue, or green).
     - Blues (`Icy Blue` ≈ `#D6EAF8`, `Midnight Navy` ≈ `#1B365D`, `Royal Cobalt` ≈ `#1D4ED8`) MUST have blue as the highest RGB channel (`B >= G > R`; e.g., `Icy Blue` must be pale sky blue `#D6EAF8` and NEVER mint green `#98FF98` / `#D1FAE5`).
     - Greens (`Emerald` ≈ `#065F46`, `Olive` ≈ `#6B7F5E`, `Mint` ≈ `#A7F3D0`) MUST have green dominant (`G >= B` and `G >= R - 10`).
     - Reds / burgundies / roses (`Oxblood` ≈ `#6B1229`, `Crimson` ≈ `#BE123C`, `Dusty Rose` ≈ `#C08497`) MUST have red dominant (`R > G`).
     - Purples / lavenders (`Aubergine` ≈ `#3B0764`, `Frost Lavender` ≈ `#EDE9FE`) MUST have `R` and `B` higher than `G`.
     - Light/icy names (`Icy`, `Ivory`, `Cream`, `Optic White`) MUST have high lightness; dark names (`Midnight`, `Jet`, `Obsidian`) MUST have low lightness.
"""


class VisionConfigError(RuntimeError):
    """Raised when Gemini Vision credentials or SDK dependencies are unavailable."""


class VisionServiceError(RuntimeError):
    """Raised when the Gemini Vision API request or schema parsing fails."""


def get_seasonal_palettes() -> dict[str, list[dict[str, str]]]:
    """Return preset starter swatches for initial virtual draping UI."""
    return SEASONAL_PALETTES


def _call_gemini_vision(
    selfie_bytes: bytes,
    selfie_mime: str,
) -> AnalysisResult:
    """Send actual uploaded selfie bytes to Gemini Vision API and validate structured JSON."""
    api_key = get_gemini_api_key()
    if not api_key:
        raise VisionConfigError(
            "GEMINI_API_KEY is not configured. Add a valid Gemini API key to your .env file to analyze photos."
        )

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise VisionConfigError(
            "The 'google-genai' package is not installed. Run: pip install -r requirements.txt"
        ) from exc

    model_name = get_gemini_model()
    client = genai.Client(api_key=api_key)

    contents: list[object] = [
        ANALYSIS_PROMPT,
        "Front-facing selfie image for skin undertone, hair/eye depth, contrast, face shape, and collar/shoulder proportions:",
        types.Part.from_bytes(data=selfie_bytes, mime_type=selfie_mime),
    ]

    candidate_models = list(
        dict.fromkeys(
            [
                model_name,
                "gemini-3.5-flash-lite",
                "gemini-3.5-flash",
                "gemini-2.5-pro",
            ]
        )
    )
    max_transient_retries = 2
    retry_delay_seconds = 1.5

    def _is_not_found_error(exc: Exception) -> bool:
        msg = str(exc).upper()
        status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
        return status == 404 or "404" in msg or "NOT_FOUND" in msg

    def _is_transient_error(exc: Exception) -> bool:
        msg = str(exc).upper()
        status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
        return status in {429, 503} or any(
            token in msg
            for token in (
                "503",
                "UNAVAILABLE",
                "429",
                "RESOURCE_EXHAUSTED",
                "OVERLOADED",
                "HIGH DEMAND",
                "TRY AGAIN",
            )
        )

    def _request_and_validate(active_model: str, request_contents: list[object]) -> AnalysisResult:
        response = client.models.generate_content(
            model=active_model,
            contents=request_contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=AnalysisResult,
                temperature=0.2,
            ),
        )

        parsed = getattr(response, "parsed", None)
        if parsed is not None:
            try:
                return AnalysisResult.model_validate(parsed)
            except Exception as exc:
                logger.warning("Gemini parsed object failed validation, checking raw text: %s", exc)

        raw_text = getattr(response, "text", None)
        if not raw_text:
            raise VisionServiceError("Vision AI returned an empty response.")

        return AnalysisResult.model_validate_json(raw_text)

    last_exc: Exception | None = None

    for candidate in candidate_models:
        for attempt in range(max_transient_retries + 1):
            try:
                return _request_and_validate(candidate, contents)
            except Exception as exc:
                last_exc = exc

                if _is_not_found_error(exc):
                    logger.warning("Model %s not found (%s); falling back to next model.", candidate, exc)
                    break

                if _is_transient_error(exc):
                    if attempt < max_transient_retries:
                        logger.warning(
                            "Model %s returned transient 503/429 error (attempt %d/%d); retrying in %.1fs: %s",
                            candidate,
                            attempt + 1,
                            max_transient_retries + 1,
                            retry_delay_seconds,
                            exc,
                        )
                        time.sleep(retry_delay_seconds)
                        continue
                    logger.warning(
                        "Model %s exhausted %d retries on 503/429 (%s); falling back to next model.",
                        candidate,
                        max_transient_retries + 1,
                        exc,
                    )
                    break

                # If Pydantic caught a schema error, give the model 1 corrective pass.
                from pydantic import ValidationError

                if isinstance(exc, ValidationError):
                    logger.warning("Vision AI output failed schema check; requesting 1 correction: %s", exc)
                    correction_contents = [
                        *contents,
                        (
                            "Your previous JSON failed schema validation:\n"
                            f"{exc}\n"
                            "Regenerate the complete valid JSON fixing ONLY the invalid fields."
                        ),
                    ]
                    try:
                        return _request_and_validate(candidate, correction_contents)
                    except Exception as retry_exc:
                        logger.exception("Vision AI correction attempt failed")
                        raise VisionServiceError(
                            f"Vision AI output failed schema validation: {retry_exc}"
                        ) from retry_exc

                if isinstance(exc, VisionServiceError):
                    raise
                logger.exception("Gemini Vision API request failed")
                raise VisionServiceError(f"Vision AI request failed: {exc}") from exc

    logger.exception("Gemini Vision API request failed across all fallback models")
    raise VisionServiceError(f"Vision AI request failed after retries and fallbacks: {last_exc}") from last_exc


async def analyze_user_image(
    selfie_bytes: bytes,
    selfie_mime: str,
) -> tuple[AnalysisResult, str]:
    """Analyze uploaded front-facing selfie via Gemini Vision AI."""
    result = await asyncio.to_thread(
        _call_gemini_vision,
        selfie_bytes,
        selfie_mime,
    )
    return result, "gemini-vision"
