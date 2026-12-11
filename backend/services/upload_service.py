import csv
import json
import os
from datetime import datetime
from io import TextIOWrapper

from elasticsearch.helpers import bulk
from werkzeug.utils import secure_filename

from backend.connections.elasticsearch_client import es
from backend.services.history_service import save_import_history
from backend.services.cache_service import clear_cache

# Chargement des index depuis .env
TRANSACTIONS_INDEX = os.getenv(
    "TRANSACTIONS_INDEX",
    "ecommerce-transactions-faker"
)

LOGS_INDEX = os.getenv(
    "LOGS_INDEX",
    "ecommerce-application-logs-faker"
)


# Colonnes obligatoires du CSV
TRANSACTION_FIELDS = {
    "transaction_id",
    "user_id",
    "product_id",
    "amount",
    "payment_status",
    "payment_method",
    "transaction_date",
    "ip_address"
}


# Champs obligatoires du JSON
LOG_FIELDS = {
    "log_id",
    "timestamp",
    "service",
    "level",
    "http_status",
    "response_time",
    "ip_address",
    "message"
}
def invalidate_cache(cache_type):
    """
    Supprime les caches Redis liés aux données importées.
    """

    from backend.connections.redis_client import redis_client

    if cache_type == "transactions":
        patterns = [
            "ecommerce:cache:transactions:*"
        ]

    elif cache_type == "logs":
        patterns = [
            "ecommerce:cache:logs:*"
        ]

    else:
        return 0

    deleted_count = 0

    for pattern in patterns:
        keys = redis_client.scan_iter(match=pattern)

        for key in keys:
            deleted_count += redis_client.delete(key)

    return deleted_count


def validate_transaction(row):
    """Valide et convertit une transaction CSV."""

    missing = TRANSACTION_FIELDS - set(row.keys())

    if missing:
        raise ValueError(
            f"Colonnes manquantes : {', '.join(sorted(missing))}"
        )

    if not row["transaction_id"]:
        raise ValueError("transaction_id est obligatoire")

    if row["payment_status"] not in ["success", "failed"]:
        raise ValueError("payment_status invalide")

    amount = float(row["amount"])

    if amount < 0:
        raise ValueError("Le montant ne peut pas être négatif")

    datetime.strptime(
        row["transaction_date"],
        "%Y-%m-%d %H:%M:%S"
    )

    row["amount"] = amount

    return row


def validate_log(log):
    """Valide et convertit un log JSON."""

    missing = LOG_FIELDS - set(log.keys())

    if missing:
        raise ValueError(
            f"Champs manquants : {', '.join(sorted(missing))}"
        )

    if not log["log_id"]:
        raise ValueError("log_id est obligatoire")

    log["http_status"] = int(log["http_status"])
    log["response_time"] = int(log["response_time"])

    if not 100 <= log["http_status"] <= 599:
        raise ValueError("http_status invalide")

    if log["response_time"] < 0:
        raise ValueError("response_time invalide")

    datetime.fromisoformat(
        log["timestamp"].replace("Z", "+00:00")
    )

    return log


def import_csv(file):
    """Importe les transactions CSV dans Elasticsearch."""

    filename = secure_filename(file.filename)

    if not filename.lower().endswith(".csv"):
        raise ValueError("Le fichier doit être au format CSV")

    text_file = TextIOWrapper(
        file.stream,
        encoding="utf-8-sig",
        newline=""
    )

    reader = csv.DictReader(text_file)

    if not reader.fieldnames:
        raise ValueError("Le fichier CSV est vide")

    missing = TRANSACTION_FIELDS - set(reader.fieldnames)

    if missing:
        raise ValueError(
            f"Colonnes manquantes : {', '.join(sorted(missing))}"
        )

    actions = []
    errors = []

    for line_number, row in enumerate(reader, start=2):
        try:
            transaction = validate_transaction(row)

            actions.append({
                "_index": TRANSACTIONS_INDEX,
                "_id": transaction["transaction_id"],
                "_source": transaction
            })

        except (ValueError, TypeError) as error:
            errors.append({
                "line": line_number,
                "error": str(error)
            })

    if not actions:
        save_import_history(
                filename,
                "CSV",
                TRANSACTIONS_INDEX,
                0,
                "failed",
                errors
         )
        return {
            "success": False,
            "filename": filename,
            "imported": 0,
            "errors": errors,
            "message": "Aucune transaction valide à importer"
        }

    success_count, failed_items = bulk(
        es,
        actions,
        raise_on_error=False,
        raise_on_exception=False
    )
    status = (
        "success"
        if len(failed_items) == 0 and len(errors) == 0
        else "partial" if success_count > 0
        else "failed"
    )

    history_errors = errors + [
        {"error": str(item)}
        for item in failed_items
    ]

    save_import_history(
        filename,
        "CSV",
        TRANSACTIONS_INDEX,
        success_count,
        status,
        history_errors
    )
    if success_count > 0:
        deleted_cache = invalidate_cache("transactions")
    else:
        deleted_cache = 0

    return {
        "success": len(failed_items) == 0 and len(errors) == 0,
        "filename": filename,
        "index": TRANSACTIONS_INDEX,
        "imported": success_count,
        "validation_errors": errors,
        "elasticsearch_errors": failed_items,
        "message": "Importation CSV terminée"
    }


def import_json(file):
    """Importe les logs JSON dans Elasticsearch."""

    filename = secure_filename(file.filename)

    if not filename.lower().endswith(".json"):
        raise ValueError("Le fichier doit être au format JSON")

    text_file = TextIOWrapper(
        file.stream,
        encoding="utf-8-sig"
    )

    content = text_file.read()

    if not content.strip():
        raise ValueError("Le fichier JSON est vide")

    # Support JSON Lines (un objet JSON par ligne)
    # et JSON classique (tableau ou objet).
    try:
        parsed = json.loads(content)

        if isinstance(parsed, list):
            records = parsed
        elif isinstance(parsed, dict):
            records = [parsed]
        else:
            raise ValueError(
                "Le JSON doit contenir un objet ou un tableau"
            )

    except json.JSONDecodeError:
        records = []

        for line_number, line in enumerate(
            content.splitlines(),
            start=1
        ):
            if not line.strip():
                continue

            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"JSON invalide à la ligne {line_number} : {error}"
                )

    actions = []
    errors = []

    for position, log in enumerate(records, start=1):
        try:
            if not isinstance(log, dict):
                raise ValueError("Chaque log doit être un objet JSON")

            validated_log = validate_log(log)

            actions.append({
                "_index": LOGS_INDEX,
                "_id": validated_log["log_id"],
                "_source": validated_log
            })

        except (ValueError, TypeError, AttributeError) as error:
            errors.append({
                "record": position,
                "error": str(error)
            })

    if not actions:
        save_import_history(
                filename,
                "JSON",
                LOGS_INDEX,
                0,
                "failed",
                errors
        )

        return {
            "success": False,
            "filename": filename,
            "imported": 0,
            "errors": errors,
            "message": "Aucun log valide à importer"
        }

    success_count, failed_items = bulk(
        es,
        actions,
        raise_on_error=False,
        raise_on_exception=False
    )
    status = (
        "success"
        if len(failed_items) == 0 and len(errors) == 0
        else "partial" if success_count > 0
        else "failed"
    )

    history_errors = errors + [
        {"error": str(item)}
        for item in failed_items
    ]

    save_import_history(
        filename,
        "JSON",
        LOGS_INDEX,
        success_count,
        status,
        history_errors
    )

    if success_count > 0:
        deleted_cache = invalidate_cache("logs")
    else:
        deleted_cache = 0

    return {
        "success": len(failed_items) == 0 and len(errors) == 0,
        "filename": filename,
        "index": LOGS_INDEX,
        "imported": success_count,
        "validation_errors": errors,
        "elasticsearch_errors": failed_items,
        "message": "Importation JSON terminée"
    }
def import_txt(file):
    """Importe les logs TXT dans Elasticsearch."""

    filename = secure_filename(file.filename)

    if not filename.lower().endswith(".txt"):
        raise ValueError("Le fichier doit être au format TXT")

    text_file = TextIOWrapper(
        file.stream,
        encoding="utf-8-sig"
    )

    actions = []
    errors = []

    for line_number, line in enumerate(text_file, start=1):

        if not line.strip():
            continue

        try:
            parts = [part.strip() for part in line.split("|", 6)]

            if len(parts) != 7:
                raise ValueError(
                    "Format invalide : 7 champs séparés par | sont attendus"
                )

            timestamp, level, service, http_status, response_time, ip_address, message = parts

            log = {
                "log_id": f"LOG_TXT_{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{line_number}",
                "timestamp": timestamp,
                "level": level,
                "service": service,
                "http_status": http_status,
                "response_time": response_time,
                "ip_address": ip_address,
                "message": message
            }

            validated_log = validate_log(log)

            actions.append({
                "_index": LOGS_INDEX,
                "_id": validated_log["log_id"],
                "_source": validated_log
            })

        except (ValueError, TypeError, AttributeError) as error:
            errors.append({
                "line": line_number,
                "error": str(error)
            })

    if not actions:
        save_import_history(
            filename,
            "TXT",
            LOGS_INDEX,
            0,
            "failed",
            errors
        )

        return {
            "success": False,
            "filename": filename,
            "imported": 0,
            "validation_errors": errors,
            "message": "Aucun log TXT valide à importer"
        }

    success_count, failed_items = bulk(
        es,
        actions,
        raise_on_error=False,
        raise_on_exception=False
    )

    status = (
        "success"
        if len(failed_items) == 0 and len(errors) == 0
        else "partial" if success_count > 0
        else "failed"
    )

    history_errors = errors + [
        {"error": str(item)}
        for item in failed_items
    ]

    save_import_history(
        filename,
        "TXT",
        LOGS_INDEX,
        success_count,
        status,
        history_errors
    )

    if success_count > 0:
        deleted_cache = invalidate_cache("logs")
    else:
        deleted_cache = 0

    return {
        "success": len(failed_items) == 0 and len(errors) == 0,
        "filename": filename,
        "index": LOGS_INDEX,
        "imported": success_count,
        "validation_errors": errors,
        "elasticsearch_errors": failed_items,
        "message": "Importation TXT terminée"
    }
