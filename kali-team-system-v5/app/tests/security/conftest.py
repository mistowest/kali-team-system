import pytest
from httpx import AsyncClient
from app.main import app
from app.db.session import get_db_session


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as c:
        yield c


@pytest.fixture
async def free_user_client(client, db_session):
    # registrar usuário free, fazer login, retornar client com cookies setados
    # TODO: Implement free user registration and login
    from app.models.user_model import Usuario
    from app.models.role_model import Role
    from app.security.password_handler import get_password_hash

    # Get free_user role
    result = await db_session.execute(
        "SELECT id FROM app_internal.roles WHERE name = 'free_user'"
    )
    free_user_role = result.scalar_one_or_none()

    if not free_user_role:
        # Create role if it doesn't exist
        free_user_role = Role(name="free_user", description="Free user role")
        db_session.add(free_user_role)
        await db_session.commit()
        await db_session.refresh(free_user_role)

    # Create test user
    test_user = Usuario(
        email_hash="freedummy@test.com",  # In real implementation, this would be hashed
        senha_hash=get_password_hash("TestPassword123"),
        role_id=free_user_role.id,
        tipo_plano="free"
    )
    db_session.add(test_user)
    await db_session.commit()
    await db_session.refresh(test_user)

    # Login to get cookies
    login_data = {
        "username": "freedummy@test.com",
        "password": "TestPassword123"
    }
    response = await client.post("/api/v1/auth/login", data=login_data)
    if response.status_code == 200:
        # Set cookies from the login response
        client.cookies = response.cookies
    yield client

    # Cleanup
    await db_session.delete(test_user)
    await db_session.commit()


@pytest.fixture
async def premium_user_client(client, db_session):
    # promover usuário para premium, retornar client autenticado
    # TODO: Implement premium user registration and login
    from app.models.user_model import Usuario
    from app.models.role_model import Role
    from app.security.password_handler import get_password_hash

    # Get premium_user role
    result = await db_session.execute(
        "SELECT id FROM app_internal.roles WHERE name = 'premium_user'"
    )
    premium_user_role = result.scalar_one_or_none()

    if not premium_user_role:
        # Create role if it doesn't exist
        premium_user_role = Role(name="premium_user", description="Premium user role")
        db_session.add(premium_user_role)
        await db_session.commit()
        await db_session.refresh(premium_user_role)

    # Create test user
    test_user = Usuario(
        email_hash="premiumdummy@test.com",
        senha_hash=get_password_hash("TestPassword123"),
        role_id=premium_user_role.id,
        tipo_plano="premium"
    )
    db_session.add(test_user)
    await db_session.commit()
    await db_session.refresh(test_user)

    # Login to get cookies
    login_data = {
        "username": "premiumdummy@test.com",
        "password": "TestPassword123"
    }
    response = await client.post("/api/v1/auth/login", data=login_data)
    if response.status_code == 200:
        # Set cookies from the login response
        client.cookies = response.cookies
    yield client

    # Cleanup
    await db_session.delete(test_user)
    await db_session.commit()


@pytest.fixture
async def super_admin_client(client, db_session):
    # criar super_admin via fixture direta no banco (não via API)
    from app.models.user_model import Usuario
    from app.models.role_model import Role
    from app.security.password_handler import get_password_hash

    # Get super_admin role
    result = await db_session.execute(
        "SELECT id FROM app_internal.roles WHERE name = 'super_admin'"
    )
    super_admin_role = result.scalar_one_or_none()

    if not super_admin_role:
        # Create role if it doesn't exist
        super_admin_role = Role(name="super_admin", description="Super admin role")
        db_session.add(super_admin_role)
        await db_session.commit()
        await db_session.refresh(super_admin_role)

    # Create test user
    test_user = Usuario(
        email_hash="superadmindummy@test.com",
        senha_hash=get_password_hash("TestPassword123"),
        role_id=super_admin_role.id,
        tipo_plano="premium"  # super admins typically have premium access
    )
    db_session.add(test_user)
    await db_session.commit()
    await db_session.refresh(test_user)

    # Login to get cookies
    login_data = {
        "username": "superadmindummy@test.com",
        "password": "TestPassword123"
    }
    response = await client.post("/api/v1/auth/login", data=login_data)
    if response.status_code == 200:
        # Set cookies from the login response
        client.cookies = response.cookies
    yield client

    # Cleanup
    await db_session.delete(test_user)
    await db_session.commit()