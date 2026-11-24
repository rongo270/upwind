"""GET /api/health — answers "ok" when the server is running.

Used by dev/open-app.sh to know the server is ready, and later by the AWS load balancer
to check that each server is healthy.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/api/health")
def health():
    return {"status": "ok"}
