"""Create an admin account, or promote an existing one.

    uv run python -m scripts.create_admin --email admin@example.com --first Admin --last User
The password is read from the ADMIN_PASSWORD environment variable or prompted for.
"""

import argparse
import asyncio
import getpass
import os

from app.core.domain.user.entities import UserEntity, UserRole
from app.core.security.password import hash_password
from app.persistence.sqlalchemy.dependencies import get_db
from app.persistence.sqlalchemy.map_registry import init_mapper
from app.persistence.sqlalchemy.repository_imp.user_repository import UserRepositoryImp


async def main(email: str, first: str, last: str) -> None:
    init_mapper()
    async with get_db() as session:
        users = UserRepositoryImp(session)
        user = await users.find_by_email(email.lower())
        if user:
            user.role = UserRole.ADMIN
            user.is_active = True
            await users.update(user)
            print(f"Promoted {email} to admin.")
        else:
            password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Admin password: ")
            if len(password) < 8:
                raise SystemExit("Use a password of at least 8 characters.")
            await users.create(
                UserEntity(
                    first_name=first,
                    last_name=last,
                    email=email.lower(),
                    password_hash=hash_password(password),
                    role=UserRole.ADMIN,
                )
            )
            print(f"Created admin {email}.")
        await session.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--first", default="Admin")
    parser.add_argument("--last", default="User")
    args = parser.parse_args()
    asyncio.run(main(args.email, args.first, args.last))
