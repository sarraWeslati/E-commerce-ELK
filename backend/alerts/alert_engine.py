from backend.ml.data_loader import load_transactions
from backend.alerts.transaction_rules import (
    detect_payment_failures,
    detect_high_amounts,
    detect_rapid_transactions
)
from backend.alerts.log_rules import (
    detect_server_errors,
    detect_high_response_time
)

from elasticsearch.helpers import scan
from backend.connections.elasticsearch_client import es


LOG_INDICES = [
    "ecommerce-application-logs",
    "ecommerce-application-logs-faker"
]


def load_application_logs():
    """Récupérer les logs applicatifs depuis Elasticsearch."""

    if not es.ping():
        raise ConnectionError("Impossible de contacter Elasticsearch.")

    logs = []

    for index in LOG_INDICES:
        if not es.indices.exists(index=index):
            continue

        documents = scan(
            client=es,
            index=index,
            query={"query": {"match_all": {}}},
            size=500
        )

        for document in documents:
            logs.append(document.get("_source", {}).copy())

    import pandas as pd

    return pd.DataFrame(logs)


class AlertEngine:

    def run(self):
        """Exécuter toutes les règles d'alertes disponibles."""

        transactions = load_transactions()
        logs = load_application_logs()

        alerts = []

        # Règles relatives aux transactions
        alerts.extend(detect_payment_failures(transactions))
        alerts.extend(detect_high_amounts(transactions))
        alerts.extend(detect_rapid_transactions(transactions))

        # Règles relatives aux logs
        alerts.extend(detect_server_errors(logs))
        alerts.extend(detect_high_response_time(logs))

        # Ajouter une information sur le moteur
        return {
            "success": True,
            "total_alerts": len(alerts),
            "alerts": alerts,
            "implemented_rules": ["A01", "A02", "A03", "A04", "A05"],
            "pending_rules": ["A06"]
        }
