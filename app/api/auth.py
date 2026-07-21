from fastapi import APIRouter, status

from app.core.dependencies import AuthServiceDep, CurrentUser
from app.schemas.auth import AuthResponse, LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.schemas.common import SuccessResponse
from app.schemas.user import UserRead

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=SuccessResponse[UserRead],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(payload: RegisterRequest, auth_service: AuthServiceDep):
    user = await auth_service.register(
        username=payload.username, email=payload.email, password=payload.password
    )
    return SuccessResponse(message="User registered successfully", data=UserRead.model_validate(user))


@router.post(
    "/login",
    response_model=SuccessResponse[AuthResponse],
    summary="Login and receive an access/refresh token pair",
)
async def login(payload: LoginRequest, auth_service: AuthServiceDep):
    user, tokens = await auth_service.login(email=payload.email, password=payload.password)
    return SuccessResponse(
        message="Login successful",
        data=AuthResponse(user=UserRead.model_validate(user), tokens=tokens),
    )


@router.post(
    "/refresh",
    response_model=SuccessResponse[TokenResponse],
    summary="Exchange a refresh token for a new token pair",
)
async def refresh(payload: RefreshRequest, auth_service: AuthServiceDep):
    tokens = await auth_service.refresh(payload.refresh_token)
    return SuccessResponse(message="Token refreshed", data=tokens)


@router.post(
    "/logout",
    response_model=SuccessResponse[None],
    summary="Revoke a refresh token (logout)",
)
async def logout(payload: RefreshRequest, auth_service: AuthServiceDep, current_user: CurrentUser):
    await auth_service.logout(payload.refresh_token)
    return SuccessResponse(message="Logged out successfully", data=None)


@router.get(
    "/me",
    response_model=SuccessResponse[UserRead],
    summary="Get the currently authenticated user",
)
async def get_me(current_user: CurrentUser):
    return SuccessResponse(data=UserRead.model_validate(current_user))
