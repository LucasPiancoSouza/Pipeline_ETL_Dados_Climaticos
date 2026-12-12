# Pipeline de clima de São Paulo

Pipeline de ETL em Python que consulta a API OpenWeather, transforma a resposta e carrega os dados em PostgreSQL. O Apache Airflow agenda e coordena as etapas, e o Docker Compose executa os serviços.

> A consulta atual busca as condições meteorológicas da cidade de São Paulo, Brasil. Ela não coleta dados de todo o estado.

## Fluxo do pipeline

A DAG weather_pipeline, definida em dags/weather_dag.py, executa estas tarefas em sequência:

1. **Extract:** consulta a API OpenWeather com a chave configurada em config/.env e salva a resposta original em JSON.
2. **Transform:** achata os campos aninhados em um DataFrame, organiza os nomes das colunas, trata as condições do tempo e converte os horários para o fuso de São Paulo.
3. **Load:** lê o resultado transformado e acrescenta uma linha à tabela sp_weather do PostgreSQL.

A DAG está agendada para executar uma vez por hora e tenta novamente uma tarefa que falhar até duas vezes, com intervalo de cinco minutos.

## Tecnologias

- Python para extração, transformação e carga
- Apache Airflow para agendamento e orquestração
- Docker Compose para executar os contêineres
- PostgreSQL para persistir os dados
- pandas e SQLAlchemy para tratar e carregar os dados
- OpenWeather API como fonte meteorológica

## Estrutura

~~~text
.
├── .env.example
├── dags/
│   └── weather_dag.py          # DAG e dependências entre as tarefas
├── src/
│   ├── extract_data.py         # Consulta a API e salva o JSON bruto
│   ├── transform_data.py      # Transforma o JSON em DataFrame
│   ├── load_data.py           # Carrega os dados no PostgreSQL
│   └── init_etl_database.py   # Cria o usuário e o banco do ETL
├── data/
│   ├── weather_data.json      # Amostra usada pelo notebook
│   └── runtime/               # JSON e Parquet gerados pelas execuções
├── logs/                      # Logs gerados pelo Airflow
├── notebooks/
│   └── analysis_data.ipynb    # Exploração da amostra JSON
├── config/
│   ├── .env.example           # Modelo local de credenciais do ETL
│   └── airflow.cfg            # Configuração local gerada pelo Airflow
├── docker-compose.yaml
├── Dockerfile
├── pyproject.toml
├── requirements-airflow.txt
└── uv.lock
~~~

Os arquivos de execução em data/runtime/, os logs, os arquivos .env e a configuração local do Airflow são ignorados pelo Git.

## Requisitos

- Docker Desktop com Docker Compose v2
- Uma chave de API da OpenWeather

O contêiner do Airflow usa a versão 3.1.7 com Python 3.12. As dependências necessárias ao ETL são instaladas durante a construção da imagem, usando as restrições de dependências do Airflow.

O Docker Compose deste repositório está preparado para desenvolvimento local.

## Configuração

Na raiz do projeto, copie os arquivos de exemplo:

~~~powershell
Copy-Item .env.example .env
Copy-Item config/.env.example config/.env
~~~

Edite config/.env e substitua os valores de exemplo:

~~~env
API_key=sua-chave-da-openweather
database=weather_data
user=etl_user
password=escolha-uma-senha
~~~

O banco e o usuário do ETL devem ser diferentes de airflow, que é usado pelo Airflow para seus próprios metadados. O serviço airflow-db-init cria o usuário, o banco e as permissões necessárias.

O arquivo raiz .env define o identificador do usuário dos contêineres e as credenciais do usuário da interface web. No Linux, ajuste AIRFLOW_UID para o resultado de id -u. Os valores padrão de acesso à interface são airflow / airflow e servem apenas para desenvolvimento local.


## Iniciar o projeto

Na raiz do projeto, execute:

~~~sh
docker compose up --build -d
~~~

Na primeira inicialização, o Compose constrói a imagem do Airflow, inicia o PostgreSQL, prepara o banco do Airflow e cria o banco do ETL.

Abra http://localhost:8080 e entre com o usuário e a senha definidos no arquivo raiz .env. A DAG é criada pausada; ative weather_pipeline na interface do Airflow para permitir as execuções agendadas. Também é possível disparar uma execução manual pela interface.

Para acompanhar o estado dos contêineres:

~~~sh
docker compose ps
~~~

Para parar os serviços sem remover os dados persistidos no volume do PostgreSQL:

~~~sh
docker compose down
~~~

## Dados e logs

- JSON bruto: data/runtime/weather_data.json
- Parquet intermediário: data/runtime/temp_data.parquet
- Tabela final: sp_weather no banco ETL definido em config/.env
- Logs do Airflow: pasta logs/

O PostgreSQL também mantém um banco chamado airflow para os metadados do Airflow. O banco do ETL é separado e usa os valores database, user e password de config/.env. Os dados do PostgreSQL ficam em um volume Docker e são preservados ao parar os contêineres com docker compose down.

