from fastapi import APIRouter
from typing import Dict

router = APIRouter(
    prefix="/health",
    tags=["health"]
)


@router.get("")
async def health_check() -> Dict[str, str]:
    """Basic health check endpoint"""
    return {"status": "healthy", "service": "Radiology Report Analyzer"}


@router.get("/ready")
async def readiness_check() -> Dict[str, bool]:
    """Readiness check for dependencies"""
    # In the future, can check database, external services, etc.
    return {
        "ready": True,
        "database": True,  # Placeholder for future DB check
        "storage": True    # Placeholder for storage check
    }