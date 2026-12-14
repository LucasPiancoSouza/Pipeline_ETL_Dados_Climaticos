from pathlib import Path

import psycopg2
from psycopg2 import sql
from dotenv import dotenv_values


config = dotenv_values(Path("/opt/airflow/config/.env"))
etl_user = config.get("user") or ""
etl_password = config.get("password") or ""
etl_database = config.get("database") or ""

if not etl_user or not etl_password or not etl_database:
    raise ValueError("user, password, and database must be set in config/.env.")

if etl_user == "airflow" or etl_database == "airflow":
    raise ValueError("The ETL role and database must be separate from Airflow metadata.")

connection = psycopg2.connect(
    host="postgres",
    dbname="airflow",
    user="airflow",
    password="airflow",
)
connection.autocommit = True
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (etl_user,))
        if cursor.fetchone():
            cursor.execute(
                sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(
                    sql.Identifier(etl_user),
                    sql.Literal(etl_password),
                )
            )
        else:
            cursor.execute(
                sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD {}").format(
                    sql.Identifier(etl_user),
                    sql.Literal(etl_password),
                )
            )

        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (etl_database,))
        if not cursor.fetchone():
            cursor.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(etl_database),
                    sql.Identifier(etl_user),
                )
            )
        else:
            cursor.execute(
                sql.SQL("GRANT CONNECT, CREATE, TEMPORARY ON DATABASE {} TO {}").format(
                    sql.Identifier(etl_database),
                    sql.Identifier(etl_user),
                )
            )
finally:
    connection.close()

with psycopg2.connect(
    host="postgres",
    dbname=etl_database,
    user="airflow",
    password="airflow",
) as connection:
    with connection.cursor() as cursor:
        cursor.execute(
            "ALTER TABLE IF EXISTS public.sp_weather "
            "ADD COLUMN IF NOT EXISTS wind_gust DOUBLE PRECISION"
        )
        cursor.execute(
            sql.SQL("GRANT USAGE, CREATE ON SCHEMA public TO {}").format(
                sql.Identifier(etl_user)
            )
        )
        cursor.execute(
            sql.SQL("GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO {}").format(
                sql.Identifier(etl_user)
            )
        )
        cursor.execute(
            sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}").format(
                sql.Identifier(etl_user)
            )
        )

print("ETL PostgreSQL role, database, and weather schema are ready.")
