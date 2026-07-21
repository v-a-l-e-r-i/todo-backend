import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.exceptions import ConflictException, UnauthorizedException
from app.models.user import User
from app.repositories.user_repository import RefreshTokenRepository, UserRepository
from app.schemas.auth import TokenResponse


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.users = UserRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)

    async def register(self, *, username: str, email: str, password: str) -> User:
        if await self.users.get_by_email(email):
            raise ConflictException("An account with this email already exists")
        if await self.users.get_by_username(username):
            raise ConflictException("This username is already taken")

        user = await self.users.create(
            username=username, email=email, password_hash=hash_password(password)
        )
        await self.db.commit()
        return user

    async def authenticate(self, *, email: str, password: str) -> User:
        user = await self.users.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")
        return user

    async def issue_tokens(self, user: User) -> TokenResponse:
        access_token = create_access_token(str(user.id))
        refresh_token = create_refresh_token(str(user.id))

        payload = decode_token(refresh_token)
        assert payload is not None
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        await self.refresh_tokens.create(user_id=user.id, jti=payload["jti"], expires_at=expires_at)
        await self.db.commit()

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    async def login(self, *, email: str, password: str) -> tuple[User, TokenResponse]:
        user = await self.authenticate(email=email, password=password)
        tokens = await self.issue_tokens(user)
        return user, tokens

    async def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token)
        if payload is None or payload.get("type") != "refresh":
            raise UnauthorizedException("Invalid or expired refresh token")

        stored = await self.refresh_tokens.get_by_jti(payload["jti"])
        if not RefreshTokenRepository.is_valid(stored):
            raise UnauthorizedException("Refresh token has been revoked or expired")

        user = await self.users.get_by_id(uuid.UUID(payload["sub"]))
        if user is None:
            raise UnauthorizedException("User no longer exists")

        # Rotate: revoke the used refresh token and issue a new pair.
        await self.refresh_tokens.revoke(stored)
        tokens = await self.issue_tokens(user)
        return tokens

    async def logout(self, refresh_token: str) -> None:
        payload = decode_token(refresh_token)
        if payload is None or payload.get("type") != "refresh":
            # Nothing to revoke -- treat as already logged out.
            return
        stored = await self.refresh_tokens.get_by_jti(payload["jti"])
        if stored is not None:
            await self.refresh_tokens.revoke(stored)
            await self.db.commit()
