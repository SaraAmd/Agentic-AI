# Argon2 hasher
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from backend.database import User


class Authenticator():

    def __init__(self, db):
        self.db = db
        self.hasher = PasswordHasher()

    async def register(self, user_id, password):
        try:
            async with self.db.async_session() as session, session.begin():
                password_hash = self.hasher.hash(password)
                new_user = User(
                    id=user_id,
                    password_hash=password_hash,
                )
                session.add(new_user)
                return new_user
        except:
            raise DuplicateUserError(user_id)

    async def register_multiple(self, accounts):
        try:
            async with self.db.async_session() as session, session.begin():
                for user_id, password in accounts.items():
                    password_hash = self.hasher.hash(password)
                    new_user = User(
                        id=user_id,
                        password_hash=password_hash,
                    )
                    session.add(new_user)
        except:
            raise DuplicateUserError("")

    async def authenticate(self, user_id, password):
        async with self.db.async_session() as session:
            try:
                user = await self.db.get_user(session, user_id)
                self.hasher.verify(user.password_hash, password)
            except:
                raise AuthError("Invalid credentials")
            # Update password hash if needed
            if self.hasher.check_needs_rehash(user.password_hash):
                async with session.begin():
                    new_hash = self.hasher.hash(password)
                    await self.db.update_user(session, user.id, password_hash=new_hash)
            return user


class AuthError(Exception):

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)


class DuplicateUserError(Exception):

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
