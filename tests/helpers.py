import itertools
from datetime import date, timedelta

from httpx import AsyncClient

from app.core.domain.user.entities import UserRole
from app.persistence.sqlalchemy.dependencies import get_db
from app.persistence.sqlalchemy.repository_imp.user_repository import UserRepositoryImp

_seq = itertools.count(1)

API = "/api/v1"


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def register(client: AsyncClient, **overrides) -> dict:
    n = next(_seq)
    body = {
        "first_name": "Abel",
        "last_name": f"Tester{n}",
        "email": f"user{n}@example.com",
        "phone": f"0911{n:06d}",
        "password": "secret123",
    } | overrides
    r = await client.post(f"{API}/users/register", json=body)
    assert r.status_code == 201, r.text
    return r.json()


async def make_admin(client: AsyncClient) -> str:
    data = await register(client)
    async with get_db() as session:
        users = UserRepositoryImp(session)
        user = await users.find_by_email(data["user"]["email"])
        user.role = UserRole.ADMIN
        await users.update(user)
        await session.commit()
    return data["access_token"]


async def category(client: AsyncClient, admin_token: str, name: str | None = None) -> dict:
    r = await client.post(
        f"{API}/categories",
        json={"name": name or f"Tours {next(_seq)}", "sub_categories": ["Walking tour", "Night tour"]},
        headers=auth(admin_token),
    )
    assert r.status_code == 201, r.text
    return r.json()


async def host_with_experience(client: AsyncClient, admin_token: str, **experience) -> tuple[str, dict, dict]:
    host = await register(client, first_name="Selam")
    token = host["access_token"]
    r = await client.post(f"{API}/providers", json={"name": "Selam Tours", "about": "Local guides"}, headers=auth(token))
    assert r.status_code == 201, r.text
    provider = r.json()
    cat = await category(client, admin_token)
    body = {
        "category_id": cat["id"],
        "sub_category": "Walking tour",
        "name": "Historic Addis Walking Tour",
        "price": 1500,
        "discount_percent": 10,
        "time_slots": ["09:00 AM", "02:00 PM"],
        "images": ["https://example.com/a.jpg"],
    } | experience
    r = await client.post(f"{API}/experiences", json=body, headers=auth(token))
    assert r.status_code == 201, r.text
    return token, provider, r.json()


def tomorrow() -> str:
    return (date.today() + timedelta(days=1)).isoformat()
