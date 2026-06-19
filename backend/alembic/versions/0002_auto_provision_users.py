"""auto-provision public.users from auth.users

Crea cada fila de `public.users` automáticamente cuando Supabase Auth da de alta un
usuario en `auth.users`, vía trigger. Sin esto, un usuario autenticado existe en Auth
pero no en `public.users`, y cualquier escritura con FK a `users` (p. ej. crear un
thread) falla. Incluye backfill de los usuarios ya creados antes del trigger.

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-19

"""
from typing import Sequence, Union

from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # SECURITY DEFINER: el trigger se dispara en un INSERT sobre auth.users (esquema
    # de Supabase), pero debe poder escribir en public.users; corre con privilegios
    # del owner. search_path fijado para evitar secuestro de resolución de nombres.
    op.execute(
        """
        create or replace function public.handle_new_user()
        returns trigger
        language plpgsql
        security definer
        set search_path = public
        as $$
        begin
          insert into public.users (id, email)
          values (new.id, new.email)
          on conflict (id) do nothing;
          return new;
        end;
        $$;
        """
    )
    op.execute(
        """
        create trigger on_auth_user_created
        after insert on auth.users
        for each row execute function public.handle_new_user();
        """
    )
    # Backfill: usuarios que ya existían en Auth antes de este trigger.
    op.execute(
        """
        insert into public.users (id, email)
        select id, email from auth.users
        on conflict (id) do nothing;
        """
    )


def downgrade() -> None:
    op.execute("drop trigger if exists on_auth_user_created on auth.users")
    op.execute("drop function if exists public.handle_new_user()")
