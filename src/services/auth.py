from typing import Optional
import hashlib
import secrets

from ..repositories.user import UserRepository
from ..models.user import User


class AuthService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    async def register_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        phone: str
    ) -> User:
        existing_user = await self.user_repo.get_user_by_email(email)
        if existing_user:
            raise ValueError("User with this email already exists")

        hashed_password = self._hash_password(password)

        user = await self.user_repo.create_user(
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            hashed_password=hashed_password
        )

        return user

    async def authenticate_user(self, email: str, password: str) -> User:
        user = await self.user_repo.get_user_by_email(email)
        if not user or not self._verify_password(password, user.hashed_password):
            raise ValueError("Invalid email or password")
        return user

    def _hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        hashed = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return f"{salt}:{hashed.hex()}"

    def _verify_password(self, password: str, hashed_password: str) -> bool:
        try:
            salt, hash_hex = hashed_password.split(':')
            hashed = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
            return hashed.hex() == hash_hex
        except:
            return False
