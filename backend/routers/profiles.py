from fastapi import APIRouter, HTTPException
from data.profiles import get_all_profiles_summary, get_profile as get_profile_data

router = APIRouter(prefix="/api", tags=["profiles"])

@router.get("/profiles")
def list_profiles():
    """Return summary list of all MSME profiles"""
    return get_all_profiles_summary()

@router.get("/profiles/{profile_id}")
def get_profile(profile_id: int):
    """Return full profile data"""
    profile = get_profile_data(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile
