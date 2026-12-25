from fastapi import APIRouter, HTTPException, UploadFile
from pipeline.pipeline import run_pipeline

router = APIRouter()


@router.post("/analyze")
async def analyze_image(file: UploadFile):
    try:
        return run_pipeline(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image analysis failed") from exc