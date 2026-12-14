from sqlalchemy import create_engine, text # conexao com o banco de dados e escrever comando sql
from urllib.parse import quote_plus 
import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv # Carregar as variaveis de ambiente
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

env_path = Path(__file__).resolve().parent.parent / "config" / ".env"
load_dotenv(env_path)

user = os.getenv("user")
password = os.getenv("password")
database = os.getenv("database")
host = "host.docker.internal"  # Use "host.docker.internal" para acessar o host a partir do contêiner Docker

def get_engine():
    if password is None:
        raise ValueError("A variável de ambiente 'password' não foi definida.")
    logging.info("Conectando ao banco de dados PostgreSQL...")
    return create_engine(
        f"postgresql+psycopg2://{user}:{quote_plus(password)}@{host}:5432/{database}"
    )

engine = get_engine()

def load_weather_data(table_name: str, df: pd.DataFrame):
    logging.info(f"Carregando dados na tabela '{table_name}'...")
    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="append",
        index=False
    )
    logging.info(f"Dados carregados com sucesso na tabela '{table_name}'...")

    df_check = pd.read_sql(f"SELECT * FROM {table_name}", con=engine)
    logging.info(f"Total de registros na tabela '{table_name}': {len(df_check)}")
