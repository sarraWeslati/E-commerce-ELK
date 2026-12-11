from datetime import datetime, timezone

from backend.connections.mongodb_client import db


# Collection dédiée à l'historique des alertes
alert_history_collection = db["alert_history"]


def save_alert_analysis(analysis):
    """
    Enregistrer une exécution du moteur d'alertes dans MongoDB.
    """

    alerts = analysis.get("alerts", [])

    rules_count = {}
    severity_count = {}

    for alert in alerts:
        rule_id = alert.get("rule_id", "UNKNOWN")
        severity = alert.get("severity", "UNKNOWN")

        rules_count[rule_id] = rules_count.get(rule_id, 0) + 1
        severity_count[severity] = severity_count.get(severity, 0) + 1

    history = {
        "total_alerts": len(alerts),
        "rules_count": rules_count,
        "severity_count": severity_count,
        "alerts": alerts,
        "implemented_rules": analysis.get("implemented_rules", []),
        "pending_rules": analysis.get("pending_rules", []),
        "analysis_date": datetime.now(timezone.utc)
    }

    result = alert_history_collection.insert_one(history)

    return str(result.inserted_id)


def get_alert_history(limit=20):
    """
    Récupérer les dernières exécutions du moteur d'alertes.
    """

    history = alert_history_collection.find().sort(
        "analysis_date", -1
    ).limit(limit)

    results = []

    for item in history:
        item["_id"] = str(item["_id"])
        item["analysis_date"] = item["analysis_date"].isoformat()
        results.append(item)

    return results


def get_latest_alert_analysis():
    """
    Récupérer la dernière exécution enregistrée.
    """

    item = alert_history_collection.find_one(
        sort=[("analysis_date", -1)]
    )

    if item is None:
        return None

    item["_id"] = str(item["_id"])
    item["analysis_date"] = item["analysis_date"].isoformat()

    return item
