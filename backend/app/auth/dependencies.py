"""Verificación del usuario autenticado en el borde HTTP.

`get_current_user` es la dependencia que protege las rutas: rechaza con 401 antes
de que el handler haga nada si no llega un Bearer JWT válido. El token se valida
contra **Supabase Auth** (`auth.get_user`), que comprueba firma y expiración; no
validamos el JWT localmente.

El `access_token` se devuelve junto a la identidad porque las rutas lo necesitan
para construir un cliente user-scoped (`user_client`) cuyas escrituras respeten RLS.
"""

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import AuthError

from app.database.supabase import service_client

# auto_error=False: si falta el header devolvemos None y respondemos 401 nosotros
# (FastAPI, por defecto, devolvería 403, que no es lo que pide el contrato).
_bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str | None
    access_token: str


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> CurrentUser:
    if credentials is None:
        raise _UNAUTHORIZED

    token = credentials.credentials
    try:
        response = await service_client().auth.get_user(token)
    except AuthError:
        raise _UNAUTHORIZED from None

    if response is None or response.user is None:
        raise _UNAUTHORIZED

    return CurrentUser(
        id=UUID(response.user.id),
        email=response.user.email,
        access_token=token,
    )
