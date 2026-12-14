# Pipeline de dados climáticos de São Paulo

Pipeline de ETL em Python que consulta a API OpenWeather, transforma os dados climáticos atuais de São Paulo e os persiste em PostgreSQL. O Apache Airflow agenda e coordena as etapas, enquanto o Docker Compose executa os serviços do ambiente local.

> A consulta considera apenas a cidade de São Paulo, Brasil, e não todo o estado.

## Arquitetura

```text
OpenWeather API
      |
      v
Extract -> JSON bruto -> Transform -> Parquet -> Load -> PostgreSQL
                                      |
                                      v
                            Apache Airflow Scheduler
```

O projeto possui:

- um banco PostgreSQL para os metadados do Airflow;
- um banco PostgreSQL separado para os dados do ETL;
- uma DAG chamada `weather_pipeline`;
- execução agendada a cada hora;
- inserção dos registros em `append`;
- inicialização automática do banco e usuário do ETL.

## Fluxo ETL

A DAG definida em [dags/weather_dag.py](dags/weather_dag.py) executa as etapas em sequência:

1. **Extract**
   - consulta `https://api.openweathermap.org/data/2.5/weather`;
   - utiliza a cidade `Sao Paulo,BR`;
   - solicita as unidades em graus Celsius;
   - salva a resposta original em JSON.

2. **Transform**
   - lê o JSON com pandas;
   - aplica `json_normalize` aos campos aninhados;
   - separa o primeiro item da lista de condições meteorológicas;
   - renomeia campos como `main.temp`, `coord.lat` e `wind.speed`;
   - normaliza `datetime`, `sunrise` e `sunset`;
   - converte os horários para o fuso `America/Sao_Paulo`;
   - salva o DataFrame intermediário em Parquet.

3. **Load**
   - lê o arquivo Parquet;
   - conecta ao PostgreSQL por SQLAlchemy;
   - adiciona os dados à tabela `sp_weather` com `if_exists="append"`.

## Tecnologias

- Python
- pandas
- requests
- SQLAlchemy
- psycopg2
- Apache Airflow 3.1.7
- PostgreSQL 16
- Docker Compose
- OpenWeather API
- uv

## Serviços Docker

O ambiente definido em [docker-compose.yaml](docker-compose.yaml) utiliza:

| Serviço | Função |
|---|---|
| `postgres` | Executa o PostgreSQL do ambiente |
| `airflow-db-init` | Cria ou atualiza o usuário e o banco do ETL |
| `airflow-init` | Inicializa o banco de metadados e o usuário administrativo do Airflow |
| `airflow-apiserver` | Disponibiliza a interface web na porta 8080 |
| `airflow-scheduler` | Agenda e inicia as execuções da DAG |
| `airflow-dag-processor` | Processa os arquivos de DAG |
| `airflow-triggerer` | Processa gatilhos assíncronos |

O PostgreSQL mantém separadamente:

- banco `airflow`: metadados internos do Airflow;
- banco configurado em `config/.env`: dados do ETL, normalmente `weather_data`.

## Estrutura do projeto

```text
.
├── dags/
│   └── weather_dag.py
├── src/
│   ├── extract_data.py
│   ├── transform_data.py
│   ├── load_data.py
│   └── init_etl_database.py
├── data/
│   └── weather_data.json
├── tests/
│   ├── weather_data.json
│   └── temp_data.parquet
├── notebooks/
│   └── analysis_data.ipynb
├── config/
│   ├── .env.example
│   └── airflow.cfg
├── docker-compose.yaml
├── pyproject.toml
├── uv.lock
└── README.md
```

Arquivos locais como `.env`, logs e configurações do Airflow não devem ser versionados.

## Pré-requisitos

- Docker Desktop com Docker Compose v2;
- chave da API OpenWeather;
- pelo menos 4 GB de memória disponível para o Docker.

## Configuração

Na raiz do projeto, crie os arquivos locais a partir dos exemplos:

```powershell
Copy-Item .env.example .env
Copy-Item config/.env.example config/.env
```

Preencha [config/.env](config/.env) com os dados do ETL:

```env
API_key=sua-chave-da-openweather
database=weather_data
user=etl_user
password=escolha-uma-senha
```

O usuário e o banco do ETL devem ser diferentes de `airflow`, reservado ao banco de metadados do Airflow.

O arquivo `.env` da raiz controla configurações dos contêineres, como `AIRFLOW_UID` e as credenciais do usuário administrativo da interface:

```env
AIRFLOW_UID=501
_AIRFLOW_WWW_USER_USERNAME=airflow
_AIRFLOW_WWW_USER_PASSWORD=airflow
```

Os valores padrão acima são destinados somente ao ambiente local de desenvolvimento.

## Inicialização do banco ETL

Antes da primeira execução da DAG, o serviço `airflow-db-init`:

1. lê `config/.env`;
2. conecta ao PostgreSQL;
3. cria ou atualiza o usuário do ETL;
4. cria o banco do ETL, caso ainda não exista;
5. concede permissões sobre o banco e o esquema público;
6. garante a existência da coluna `wind_gust` na tabela `sp_weather`.

Esse inicializador não consulta a API nem insere os registros climáticos. As linhas são inseridas pela tarefa `load` da DAG.

## Executar o projeto

Na raiz do projeto, execute:

```powershell
docker compose up -d
```

Na primeira inicialização:

1. o Docker inicia o PostgreSQL;
2. o Airflow cria o banco de metadados;
3. o inicializador cria o banco e o usuário do ETL;
4. a interface fica disponível em `http://localhost:8080`.

A DAG é criada pausada. Para ativar o pipeline:

1. faça login no Airflow;
2. localize `weather_pipeline`;
3. ative a DAG;
4. aguarde a próxima execução agendada ou use **Trigger DAG**.

A programação atual é uma execução por hora:

```text
0 */1 * * *
```

A tarefa que falhar pode tentar novamente até duas vezes, com intervalo de cinco minutos entre as tentativas.

Para acompanhar os contêineres:

```powershell
docker compose ps
```

Para ver os logs de um serviço:

```powershell
docker compose logs --tail=100 airflow-scheduler
docker compose logs --tail=100 airflow-apiserver
```

Para parar os serviços, preservando o volume PostgreSQL:

```powershell
docker compose down
```

## Dados persistidos

O volume Docker `postgres-db-volume` preserva os bancos PostgreSQL mesmo após `docker compose down`.

Dentro do banco de dados configurado:

- tabela: `sp_weather`;
- modo de carga: `append`;
- uma execução da DAG normalmente insere uma linha;
- linhas podem ter timestamps ou valores repetidos, dependendo da resposta da API.

Exemplos de consulta:

```sql
SELECT *
FROM sp_weather
ORDER BY datetime DESC;
```

```sql
SELECT count(*) AS total_registros
FROM sp_weather;
```

O PostgreSQL pode ser consultado por linha de comando:

```powershell
docker compose exec postgres psql -U airflow -d weather_data
```

## Arquivos intermediários

Neste ambiente Docker, o diretório `./tests` é montado em `/opt/airflow/data`. Consequentemente, os arquivos de execução são encontrados no projeto em:

- `tests/weather_data.json`: JSON bruto extraído;
- `tests/temp_data.parquet`: DataFrame transformado.

O notebook [notebooks/analysis_data.ipynb](notebooks/analysis_data.ipynb) contém uma análise exploratória inicial da resposta JSON.

## Consultar o resultado no Airflow

Cada execução da DAG deve apresentar três tarefas verdes:

```text
extract -> transform -> load
```

Em caso de falha, abra a execução no Airflow e consulte os logs da tarefa correspondente. Em especial:

- `extract`: problemas de chave da API, conexão ou resposta HTTP;
- `transform`: arquivo JSON ausente ou estrutura inesperada;
- `load`: configuração do banco, usuário, senha ou permissões.
