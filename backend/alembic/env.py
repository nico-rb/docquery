from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config import settings

# Importar el paquete de modelos registra las 6 tablas en Base.metadata, que es
# lo que autogenerate compara contra la base de datos.
from app.database.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    # Conexión directa/de sesión (no el pooler) + driver psycopg v3. El .env trae
    # el esquema `postgresql://`, que SQLAlchemy mapearía a psycopg2 (no instalado);
    # lo normalizamos a `postgresql+psycopg://`.
    url = settings.database_url
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def include_object(obj, name, type_, reflected, compare_to) -> bool:
    # No gestionar objetos de esquemas que pertenecen a Supabase (auth, storage…).
    # Nuestra tabla `users` referencia `auth.users` por FK, pero ese esquema no es
    # nuestro: autogenerate no debe intentar crearlo ni borrarlo.
    if type_ == "table" and getattr(obj, "schema", None) not in (None, "public"):
        return False
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = _database_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
