from flask import Blueprint, jsonify, request

from backend.services.upload_service import (
    import_csv,
    import_json,
    import_txt
)
from backend.services.history_service import (
    get_import_history,
    get_import_by_id
)

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/csv", methods=["POST"])
def upload_csv():
    """Endpoint pour importer un fichier CSV."""

    if "file" not in request.files:
        return jsonify({
            "success": False,
            "error": "Aucun fichier envoyé"
        }), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({
            "success": False,
            "error": "Aucun fichier sélectionné"
        }), 400

    try:
        result = import_csv(file)

        status_code = 200 if result["success"] else 400

        return jsonify(result), status_code

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception as error:
        return jsonify({
            "success": False,
            "error": "Erreur lors de l'importation CSV",
            "details": str(error)
        }), 500


@upload_bp.route("/json", methods=["POST"])
def upload_json():
    """Endpoint pour importer un fichier JSON."""

    if "file" not in request.files:
        return jsonify({
            "success": False,
            "error": "Aucun fichier envoyé"
        }), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({
            "success": False,
            "error": "Aucun fichier sélectionné"
        }), 400

    try:
        result = import_json(file)

        status_code = 200 if result["success"] else 400

        return jsonify(result), status_code

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception as error:
        return jsonify({
            "success": False,
            "error": "Erreur lors de l'importation JSON",
            "details": str(error)
        }), 500

@upload_bp.route("/txt", methods=["POST"])
def upload_txt():
    if "file" not in request.files:
        return jsonify({
            "success": False,
            "message": "Aucun fichier envoyé"
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "success": False,
            "message": "Aucun fichier sélectionné"
        }), 400

    try:
        result = import_txt(file)

        return jsonify(result), 200 if result["success"] else 400

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception as error:
        return jsonify({
            "success": False,
            "message": "Erreur lors de l'importation TXT",
            "details": str(error)
        }), 500

@upload_bp.route("/history", methods=["GET"])
def upload_history():
    """Consulter l'historique des importations."""

    try:
        history = get_import_history()

        return jsonify({
            "success": True,
            "total": len(history),
            "history": history
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": "Impossible de récupérer l'historique",
            "details": str(error)
        }), 500


@upload_bp.route("/history/<history_id>", methods=["GET"])
def upload_history_by_id(history_id):
    """Consulter une importation par son identifiant."""

    try:
        history = get_import_by_id(history_id)

        if history is None:
            return jsonify({
                "success": False,
                "error": "Importation introuvable"
            }), 404

        return jsonify({
            "success": True,
            "history": history
        }), 200

    except Exception as error:
        return jsonify({
            "success": False,
            "error": "Impossible de récupérer l'importation",
            "details": str(error)
        }), 500
