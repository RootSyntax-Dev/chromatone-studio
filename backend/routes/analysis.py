"""API endpoints for health checks and Vision AI color/style analysis."""

from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from fastapi.responses import JSONResponse

from backend.config import ALLOWED_IMAGE_TYPES, MAX_UPLOAD_SIZE_MB
from backend.schemas import AnalysisResult
from backend.services.color_analyzer import (
    VisionConfigError,
    VisionServiceError,
    analyze_user_image,
    get_seasonal_palettes,
)

router = APIRouter(prefix="/api", tags=["analysis"])


async def _read_validated_image(upload: UploadFile) -> tuple[bytes, str]:
    """Validate uploaded front-facing selfie MIME type and byte size."""
    content_type = (upload.content_type or "").lower()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported selfie file type. Please upload a JPEG, PNG, or WebP image.",
        )
    if content_type == "image/jpg":
        content_type = "image/jpeg"

    data = await upload.read()
    if not data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded selfie file is empty.",
        )

    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Selfie file exceeds the {MAX_UPLOAD_SIZE_MB} MB limit.",
        )

    return data, content_type


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}


@router.get("/palettes")
async def list_palettes() -> dict[str, list[dict[str, str]]]:
    """Return preset seasonal color palettes."""
    return get_seasonal_palettes()


@router.post(
    "/analyze",
    response_model=AnalysisResult,
    responses={400: {"description": "Image failed face-presence or clarity validation"}},
)
async def analyze_portrait(
    response: Response,
    file: UploadFile = File(...),
) -> AnalysisResult | JSONResponse:
    """Analyze uploaded front-facing selfie into a seasonal color & style report."""
    selfie_bytes, selfie_mime = await _read_validated_image(file)

    try:
        result, mode = await analyze_user_image(
            selfie_bytes=selfie_bytes,
            selfie_mime=selfie_mime,
        )
    except VisionConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except VisionServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if not result.is_valid_face:
        reason = (
            (result.rejection_reason or "").strip()
            or "No clear human face detected. Please upload or capture a well-lit, front-facing selfie."
        )
        return JSONResponse(
            status_code=400,
            content={"error": reason},
            headers={"Cache-Control": "no-store", "X-Analysis-Mode": mode},
        )

    response.headers["X-Analysis-Mode"] = mode
    response.headers["Cache-Control"] = "no-store"
    return result
