from fastapi import APIRouter, Depends, HTTPException
from pymongo.collection import Collection
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user_id
from ..models import User
from ..mongo_client import get_profiles
from ..schemas import MessageOut, ProfileIn, ProfileOut, ProfileResponse, UserOut

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("", response_model=ProfileResponse)
def read_profile(
    user_id: int = Depends(current_user_id),
    db: Session = Depends(get_db),
    profiles: Collection = Depends(get_profiles),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    doc = profiles.find_one({"user_id": user_id}) or {}
    return ProfileResponse(
        user=UserOut(username=user.username, email=user.email, created_at=user.created_at),
        profile=ProfileOut(
            name=doc.get("name", ""),
            age=doc.get("age"),
            dob=doc.get("dob", ""),
            contact=doc.get("contact", ""),
            bio=doc.get("bio", ""),
            interests=list(doc.get("interests", [])),
        ),
    )


@router.put("", response_model=MessageOut)
def save_profile(
    data: ProfileIn,
    user_id: int = Depends(current_user_id),
    profiles: Collection = Depends(get_profiles),
):
    # PUT = the client sends the whole profile. upsert=True creates it if it is missing.
    profiles.update_one({"user_id": user_id}, {"$set": data.model_dump()}, upsert=True)
    return {"message": "Profile updated."}
