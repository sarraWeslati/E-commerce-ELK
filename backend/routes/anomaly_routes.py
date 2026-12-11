from flask import Blueprint, jsonify

from backend.ml.anomaly_service import AnomalyDetectionService
from backend.services.anomaly_history_service import (
    save_anomaly_analysis,
    get_latest_anomaly_analysis,
    get_anomaly_history
)

anomaly_bp = Blueprint("anomaly", __name__)


@anomaly_bp.route("/analyze", methods=["GET"])
def analyze_anomalies():
    """Lance une analyse et sauvegarde les résultats dans MongoDB."""

    try:
        service = AnomalyDetectionService(contamination=0.05)

        analysis = service.analyze_transactions()

        # Sauvegarder l'analyse dans MongoDB
        history_id = save_anomaly_analysis(analysis)

        # Ajouter l'identifiant de l'historique à la réponse
        analysis["history_id"] = history_id

        return jsonify(analysis), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


@anomaly_bp.route("", methods=["GET"])
def get_anomalies():
    """Retourne la dernière analyse enregistrée dans MongoDB."""

    try:
        latest_analysis = get_latest_anomaly_analysis()

        if latest_analysis is None:
            return jsonify({
                "success": False,
                "message": "Aucune analyse disponible. Lancez /analyze."
            }), 404

        return jsonify({
            "success": True,
            "total_transactions": latest_analysis["total_transactions"],
            "anomalies_count": latest_analysis["anomalies_count"],
            "normal_count": latest_analysis["normal_count"],
            "anomaly_rate": latest_analysis["anomaly_rate"],
            "anomalies": latest_analysis["anomalies"],
            "history_id": latest_analysis["_id"],
            "analysis_date": latest_analysis["analysis_date"]
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


@anomaly_bp.route("/stats", methods=["GET"])
def get_anomaly_stats():
    """Retourne les statistiques de la dernière analyse MongoDB."""

    try:
        latest_analysis = get_latest_anomaly_analysis()

        if latest_analysis is None:
            return jsonify({
                "success": False,
                "message": "Aucune analyse disponible. Lancez /analyze."
            }), 404

        return jsonify({
            "success": True,
            "total_transactions": latest_analysis["total_transactions"],
            "anomalies_count": latest_analysis["anomalies_count"],
            "normal_count": latest_analysis["normal_count"],
            "anomaly_rate": latest_analysis["anomaly_rate"]
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500

@anomaly_bp.route("/history", methods=["GET"])
def get_anomalies_history():
    """Retourne l'historique des analyses enregistrées dans MongoDB."""

    try:
        history = get_anomaly_history(limit=20)

        return jsonify({
            "success": True,
            "count": len(history),
            "history": history
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500
