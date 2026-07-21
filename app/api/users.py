from fastapi import APIRouter

from app.core.dependencies import CurrentUser, DbSession
from app.exceptions import ConflictException
from app.repositories.user_repository import UserRepository
from app.schemas.common import SuccessResponse
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=SuccessResponse[UserRead], summary="Get own profile")
async def get_profile(current_user: CurrentUser):
    return SuccessResponse(data=UserRead.model_validate(current_user))


@router.patch("/me", response_model=SuccessResponse[UserRead], summary="Update own profile")
async def update_profile(payload: UserUpdate, current_user: CurrentUser, db: DbSession):
    repo = UserRepository(db)

    if payload.email and payload.email != current_user.email:
        if await repo.get_by_email(payload.email):
            raise ConflictException("An account with this email already exists")
    if payload.username and payload.username != current_user.username:
        if await repo.get_by_username(payload.username):
            raise ConflictException("This username is already taken")

    user = await repo.update(current_user, **payload.model_dump(exclude_unset=True))
    await db.commit()
    await db.refresh(user)
    return SuccessResponse(message="Profile updated", data=UserRead.model_validate(user))
