from flask import Blueprint, jsonify, request

from backend.alerts.alert_engine import AlertEngine
from backend.services.alert_history_service import (
    save_alert_analysis,
    get_latest_alert_analysis,
    get_alert_history
)

alert_bp = Blueprint("alerts", __name__)


@alert_bp.route("/run", methods=["POST"])
def run_alerts():
    """Exécute le moteur d'alertes et sauvegarde les résultats."""

    try:
        engine = AlertEngine()
        analysis = engine.run()

        history_id = save_alert_analysis(analysis)
        analysis["history_id"] = history_id

        return jsonify(analysis), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


@alert_bp.route("", methods=["GET"])
def get_alerts():
    """Retourne les alertes de la dernière exécution."""

    try:
        latest_analysis = get_latest_alert_analysis()

        if latest_analysis is None:
            return jsonify({
                "success": False,
                "message": "Aucune alerte disponible. Lancez /run."
            }), 404

        return jsonify({
            "success": True,
            "total_alerts": latest_analysis["total_alerts"],
            "alerts": latest_analysis["alerts"],
            "history_id": latest_analysis["_id"],
            "analysis_date": latest_analysis["analysis_date"]
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


@alert_bp.route("/stats", methods=["GET"])
def get_alert_stats():
    """Retourne les statistiques de la dernière exécution."""

    try:
        latest_analysis = get_latest_alert_analysis()

        if latest_analysis is None:
            return jsonify({
                "success": False,
                "message": "Aucune analyse disponible."
            }), 404

        return jsonify({
            "success": True,
            "total_alerts": latest_analysis["total_alerts"],
            "rules_count": latest_analysis["rules_count"],
            "severity_count": latest_analysis["severity_count"],
            "implemented_rules": latest_analysis["implemented_rules"],
            "pending_rules": latest_analysis["pending_rules"],
            "analysis_date": latest_analysis["analysis_date"]
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


@alert_bp.route("/history", methods=["GET"])
def get_alerts_history():
    """Retourne l'historique des exécutions."""

    try:
        limit = request.args.get("limit", default=20, type=int)
        limit = max(1, min(limit, 100))

        history = get_alert_history(limit=limit)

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
