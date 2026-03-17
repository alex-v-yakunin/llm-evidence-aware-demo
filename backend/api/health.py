from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """Simple liveness check. Returns current phase for demo tracking."""
    return {
        "status": "ok",
        "phase": "0",
        "service": "llm-evidence-aware-demo-backend",
    }
