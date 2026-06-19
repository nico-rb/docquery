"""El contrato de headers de estos clientes es una propiedad de seguridad: si el
user-scoped no llevara el JWT del usuario, o el service-role no usara su key, RLS
se rompería en silencio. Lo fijamos aquí sin tocar la red."""

from app.config import settings
from app.database.supabase import service_client, user_client


def test_user_client_sends_user_jwt_with_anon_key():
    headers = user_client("user-jwt-abc").postgrest.session.headers
    assert headers["authorization"] == "Bearer user-jwt-abc"
    assert headers["apikey"] == settings.supabase_anon_key


def test_service_client_uses_service_role_and_bypasses_user_jwt():
    headers = service_client().postgrest.session.headers
    assert headers["authorization"] == f"Bearer {settings.supabase_service_role_key}"
    assert headers["apikey"] == settings.supabase_service_role_key


def test_service_client_is_cached():
    assert service_client() is service_client()
