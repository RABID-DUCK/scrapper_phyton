import os
import sys
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# 1. Добавляем текущую директорию в путь, чтобы Python видел файлы database.py и models.py
sys.path.append(os.getcwd())

# 2. Импортируем твои данные
from database import Base
import models  # Это заставит SQLAlchemy "увидеть" таблицы Car и User

# Это объект конфигурации Alembic
config = context.config

# Настройка логов
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 3. Указываем метаданные твоих моделей
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Запуск миграций в offline режиме."""
    # Берем URL из переменной окружения Docker
    url = os.getenv("DATABASE_URL")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    """Запуск миграций в online режиме (подключение к живой БД)."""
    
    # Подменяем sqlalchemy.url значением из переменной окружения Docker
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = os.getenv("DATABASE_URL")

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()