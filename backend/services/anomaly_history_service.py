from datetime import datetime, timezone

from backend.connections.mongodb_client import db


# Collection dédiée à l'historique des analyses ML
anomaly_history_collection = db["anomaly_history"]


def save_anomaly_analysis(analysis):
    """
    Enregistrer une analyse Isolation Forest dans MongoDB.
    """

    history = {
        "total_transactions": analysis["total_transactions"],
        "anomalies_count": analysis["anomalies_count"],
        "normal_count": analysis["normal_count"],
        "anomaly_rate": analysis["anomaly_rate"],
        "anomalies": analysis["anomalies"],
        "analysis_date": datetime.now(timezone.utc)
    }

    result = anomaly_history_collection.insert_one(history)

    return str(result.inserted_id)


def get_anomaly_history(limit=20):
    """
    Récupérer les dernières analyses.
    """

    history = anomaly_history_collection.find().sort(
        "analysis_date", -1
    ).limit(limit)

    results = []

    for item in history:
        item["_id"] = str(item["_id"])
        item["analysis_date"] = item["analysis_date"].isoformat()
        results.append(item)

    return results


def get_latest_anomaly_analysis():
    """
    Récupérer la dernière analyse enregistrée.
    """

    item = anomaly_history_collection.find_one(
        sort=[("analysis_date", -1)]
    )

    if item is None:
        return None

    item["_id"] = str(item["_id"])
    item["analysis_date"] = item["analysis_date"].isoformat()

    return item
