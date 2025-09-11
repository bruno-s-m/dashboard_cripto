import requests
import mysql.connector
from datetime import datetime, timedelta

# --- Configurações do Banco de Dados ---
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = " "
DB_NAME = "criptomoedas_bi"

# --- IDs das Moedas para a API ---
COIN_IDS = "bitcoin,ethereum,tether,binancecoin,solana"


def get_db_connection(database_name=None):
    """Cria e retorna uma conexão com o banco de dados."""
    try:
        if database_name:
            return mysql.connector.connect(
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD,
                database=database_name
            )
        else:
            return mysql.connector.connect(
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD
            )
    except mysql.connector.Error as err:
        print(f"Erro de conexão com o MySQL: {err}")
        return None


def create_database_and_tables():
    """Cria o banco de dados e as tabelas se não existirem."""
    db = get_db_connection()
    if not db:
        return False

    cursor = db.cursor()

    try:
        # Cria o banco de dados
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        print(f"Banco de dados '{DB_NAME}' verificado/criado.")

        # Conecta ao banco de dados recém-criado/existente
        db.database = DB_NAME

        # Cria a tabela de dados atuais
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS cotacoes_atuais
                       (
                           nome_ativo
                           VARCHAR
                       (
                           50
                       ) PRIMARY KEY,
                           preco_usd DECIMAL
                       (
                           15,
                           2
                       ),
                           variacao_24h_valor DECIMAL
                       (
                           15,
                           2
                       ),
                           variacao_24h_percentual DECIMAL
                       (
                           5,
                           2
                       ),
                           volume_negociacao BIGINT,
                           data_hora DATETIME
                           )
                       """)
        print("Tabela 'cotacoes_atuais' verificada/criada.")

        # Cria a tabela de histórico de preços
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS cotacoes_historico
                       (
                           id
                           INT
                           AUTO_INCREMENT
                           PRIMARY
                           KEY,
                           nome_ativo
                           VARCHAR
                       (
                           50
                       ),
                           preco_usd DECIMAL
                       (
                           15,
                           2
                       ),
                           data_hora DATETIME
                           )
                       """)
        print("Tabela 'cotacoes_historico' verificada/criada.")

        return True
    except mysql.connector.Error as err:
        print(f"Erro ao criar tabelas: {err}")
        return False
    finally:
        if db and db.is_connected():
            cursor.close()
            db.close()


def get_current_market_data():
    """Busca dados de mercado atuais (preço, volume, variacao 24h) de múltiplas moedas."""
    try:
        url = f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids={COIN_IDS}"
        response = requests.get(url)
        response.raise_for_status()  # Lança um erro para requisições HTTP inválidas
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Erro ao buscar dados atuais da API: {e}")
        return None


def get_historical_data(coin_id, days):
    """Busca o histórico de preços para uma moeda específica."""
    try:
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart?vs_currency=usd&days={days}"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Erro ao buscar dados históricos da API para {coin_id}: {e}")
        return None


def update_current_data(crypto_data):
    """Atualiza a tabela 'cotacoes_atuais' com os dados mais recentes."""
    db = get_db_connection(DB_NAME)
    if not db: return
    cursor = db.cursor()

    sql = """
          INSERT INTO cotacoes_atuais (nome_ativo, preco_usd, variacao_24h_valor, variacao_24h_percentual, \
                                       volume_negociacao, data_hora)
          VALUES (%s, %s, %s, %s, %s, %s) ON DUPLICATE KEY \
          UPDATE \
              preco_usd = \
          VALUES (preco_usd), variacao_24h_valor = \
          VALUES (variacao_24h_valor), variacao_24h_percentual = \
          VALUES (variacao_24h_percentual), volume_negociacao = \
          VALUES (volume_negociacao), data_hora = \
          VALUES (data_hora) \
          """

    try:
        current_time = datetime.now()
        for coin in crypto_data:
            val = (
                coin['id'].capitalize(),
                coin['current_price'],
                coin['price_change_24h'],
                coin['price_change_percentage_24h'],
                coin['total_volume'],
                current_time
            )
            cursor.execute(sql, val)
        db.commit()
        print("Dados atuais atualizados com sucesso!")
    except mysql.connector.Error as err:
        print(f"Erro ao atualizar dados atuais: {err}")
        db.rollback()
    finally:
        cursor.close()
        db.close()


def insert_historical_data(coin_id, historical_data):
    """Insere dados históricos na tabela 'cotacoes_historico'."""
    db = get_db_connection(DB_NAME)
    if not db: return
    cursor = db.cursor()

    sql = """
          INSERT INTO cotacoes_historico (nome_ativo, preco_usd, data_hora)
          VALUES (%s, %s, %s) \
          """

    try:
        # Pega a parte de preços do dicionário de histórico
        prices = historical_data.get('prices', [])

        for timestamp, price in prices:
            # Converte o timestamp para datetime
            dt_object = datetime.fromtimestamp(timestamp / 1000)
            val = (coin_id.capitalize(), price, dt_object)
            cursor.execute(sql, val)

        db.commit()
        print(f"Histórico de preços de {coin_id.capitalize()} inserido com sucesso!")
    except mysql.connector.Error as err:
        print(f"Erro ao inserir dados históricos de {coin_id}: {err}")
        db.rollback()
    finally:
        cursor.close()
        db.close()


if __name__ == "__main__":
    # Passo 1: Configurar o banco de dados e tabelas
    if not create_database_and_tables():
        print("Não foi possível continuar devido a um erro de banco de dados.")
    else:
        # Passo 2: Coletar e atualizar dados atuais
        current_data = get_current_market_data()
        if current_data:
            update_current_data(current_data)
        else:
            print("Não foi possível coletar os dados atuais da API.")

        # Passo 3: Coletar e inserir dados históricos
        print("\n--- Coletando dados históricos (30 dias) ---")
        for coin_id in COIN_IDS.split(','):
            historical_data = get_historical_data(coin_id, 30)  # 30 dias de histórico
            if historical_data:
                insert_historical_data(coin_id, historical_data)
            else:
                print(f"Não foi possível coletar dados históricos de {coin_id}.")

        print("\nProcesso de coleta e inserção de dados finalizado.")
