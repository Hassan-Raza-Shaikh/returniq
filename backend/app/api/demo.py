"""Demo utilities: one-click reset of the synthetic dataset between practice runs."""

from fastapi import APIRouter, Depends

from app.models.entities import User
from app.services.auth_service import get_current_user
from data.seed_demo_data import seed_database

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/reset")
def reset_demo_data(current_user: User = Depends(get_current_user)):
    """Drop and re-seed the synthetic demo database.

    Clears every case created during practice runs so the live demo starts
    clean (no duplicate-case warnings, case numbers back to the seed state).
    Seeded user ids are stable, so the caller's session stays valid.
    """
    seed_database(reset=True)
    return {"status": "reset", "message": "Demo data restored to its starting state."}
