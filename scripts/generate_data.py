import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from faker import Faker

fake = Faker("fr_FR")

# Reproductibilité des données générées
Faker.seed(42)
random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_DIR = BASE_DIR / "data" / "csv"
JSON_DIR = BASE_DIR / "data" / "json"

CSV_DIR.mkdir(parents=True, exist_ok=True)
JSON_DIR.mkdir(parents=True, exist_ok=True)

# Nombre d'événements à générer
NB_TRANSACTIONS = 100
NB_LOGS = 100

# Services et niveaux de logs
SERVICES = [
    "payment-api",
    "order-api",
    "product-api",
    "auth-api",
    "cart-api"
]

LEVELS = ["INFO", "WARN", "ERROR"]

# Dates de génération : 1 à 7 jours avant aujourd'hui
def random_datetime():
    date = datetime.now() - timedelta(
        days=random.randint(0, 7),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59)
    )
    return date.replace(microsecond=0)


# --------------------------------------------------
# 1. Génération des transactions CSV
# --------------------------------------------------

transactions_file = CSV_DIR / "transactions_faker.csv"

transaction_columns = [
    "transaction_id",
    "user_id",
    "product_id",
    "amount",
    "payment_status",
    "payment_method",
    "transaction_date",
    "ip_address"
]

with open(transactions_file, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=transaction_columns)
    writer.writeheader()

    for i in range(1, NB_TRANSACTIONS + 1):
        transaction = {
            "transaction_id": f"TRXF{i:04d}",
            "user_id": f"U{random.randint(1, 30):03d}",
            "product_id": f"P{random.randint(1, 20):03d}",
            "amount": round(random.uniform(10, 5000), 2),
            "payment_status": random.choices(
                ["success", "failed"],
                weights=[80, 20]
            )[0],
            "payment_method": random.choice(
                ["card", "paypal", "cash"]
            ),
            "transaction_date": random_datetime().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "ip_address": fake.ipv4()
        }

        writer.writerow(transaction)


# --------------------------------------------------
# 2. Génération des logs applicatifs JSON
# --------------------------------------------------

logs_file = JSON_DIR / "application_logs_faker.json"

with open(logs_file, "w", encoding="utf-8") as file:
    for i in range(1, NB_LOGS + 1):
        level = random.choices(
            LEVELS,
            weights=[70, 15, 15]
        )[0]

        if level == "INFO":
            http_status = random.choice([200, 201])
            response_time = random.randint(50, 800)
            message = "Request processed successfully"

        elif level == "WARN":
            http_status = random.choice([401, 403, 429])
            response_time = random.randint(500, 2000)
            message = "Request processed with warning"

        else:
            http_status = random.choice([500, 502, 504])
            response_time = random.randint(2000, 6000)
            message = "Application processing error"

        log = {
            "log_id": f"LOGF{i:04d}",
            "timestamp": random_datetime().isoformat(),
            "service": random.choice(SERVICES),
            "level": level,
            "http_status": http_status,
            "response_time": response_time,
            "ip_address": fake.ipv4(),
            "message": message
        }

        file.write(json.dumps(log, ensure_ascii=False) + "\n")


# --------------------------------------------------
# 3. Résultat
# --------------------------------------------------

print("======================================")
print(" GENERATION DES DONNEES TERMINEE")
print("======================================")
print(f"Transactions CSV : {NB_TRANSACTIONS}")
print(f"Logs JSON        : {NB_LOGS}")
print(f"Fichier CSV      : {transactions_file}")
print(f"Fichier JSON     : {logs_file}")
print("======================================")
