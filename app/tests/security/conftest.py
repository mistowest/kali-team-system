"""Security test fixtures with explicit authenticated personas."""
from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.main import app
from app.security.cookies import csrf_cookie_name


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test", headers={"Origin": "http://test"}) as c:
        yield c


async def _ensure_role(db_session, name: str, description: str):
    from app.models.role_model import Role

    result = await db_session.execute(text("SELECT id FROM roles WHERE name = :name"), {"name": name})
    role_id = result.scalar_one_or_none()
    if role_id:
        return role_id

    role = Role(name=name, description=description)
    db_session.add(role)
    await db_session.commit()
    await db_session.refresh(role)
    return role.id


async def _authenticated_user_client(client, db_session, *, email: str, role_name: str, plan: str):
    from app.models.user_model import User
    from app.security.password_handler import get_password_hash

    role_id = await _ensure_role(db_session, role_name, f"{role_name} security test role")
    test_user = User(
        email_normalized=email.lower(),
        senha_hash=get_password_hash("TestPassword123"),
        role_id=role_id,
        tipo_plano=plan,
        account_status="active",
        failed_login_count=0,
        session_version=1,
    )
    db_session.add(test_user)
    await db_session.commit()
    await db_session.refresh(test_user)

    response = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "TestPassword123"},
        headers={"Origin": "http://test"},
    )
    if response.status_code == 200:
        client.cookies = response.cookies
        csrf_value = client.cookies.get(csrf_cookie_name()) or client.cookies.get("csrf_token")
        if csrf_value:
            client.headers.update({"X-CSRF-Token": csrf_value})

    try:
        yield client
    finally:
        await db_session.delete(test_user)
        await db_session.commit()


@pytest.fixture
async def free_user_client(client, db_session):
    async for authenticated in _authenticated_user_client(
        client,
        db_session,
        email="free-user-security-test@example.test",
        role_name="free_user",
        plan="free",
    ):
        yield authenticated


@pytest.fixture
async def premium_user_client(client, db_session):
    async for authenticated in _authenticated_user_client(
        client,
        db_session,
        email="premium-user-security-test@example.test",
        role_name="premium_user",
        plan="premium",
    ):
        yield authenticated


@pytest.fixture
async def super_admin_client(client, db_session):
    async for authenticated in _authenticated_user_client(
        client,
        db_session,
        email="super-admin-security-test@example.test",
        role_name="super_admin",
        plan="premium",
    ):
        yield authenticated
