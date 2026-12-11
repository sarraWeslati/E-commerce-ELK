from flask import Blueprint, jsonify, request

from backend.queries.log_queries import (
    get_all_logs,
    get_error_logs,
    get_server_errors,
    get_slow_logs,
    get_log_statistics
)

from backend.services.cache_service import get_cache, set_cache

log_bp = Blueprint("logs", __name__)


# Fonction générale pour gérer le cache Redis
def cached_response(cache_key, query_function):
    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return cached_data, "HIT"

    data = query_function()
    set_cache(cache_key, data)

    return data, "MISS"


# 1. Tous les logs
@log_bp.route("", methods=["GET"])
def all_logs():
    size = request.args.get("size", default=100, type=int)

    if size < 1 or size > 1000:
        return jsonify({
            "success": False,
            "error": "size doit être compris entre 1 et 1000"
        }), 400

    cache_key = f"ecommerce:cache:logs:all:{size}"

    data, cache_status = cached_response(
        cache_key,
        lambda: get_all_logs(size)
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })


# 2. Logs de niveau ERROR
@log_bp.route("/errors", methods=["GET"])
def error_logs():
    cache_key = "ecommerce:cache:logs:errors"

    data, cache_status = cached_response(
        cache_key,
        get_error_logs
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })


# 3. Erreurs serveur HTTP (500 et plus)
@log_bp.route("/server-errors", methods=["GET"])
def server_errors():
    cache_key = "ecommerce:cache:logs:server-errors"

    data, cache_status = cached_response(
        cache_key,
        get_server_errors
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })


# 4. Logs avec un temps de réponse élevé
@log_bp.route("/slow", methods=["GET"])
def slow_logs():
    threshold = request.args.get(
        "max_response_time",
        default=3000,
        type=int
    )

    if threshold < 0:
        return jsonify({
            "success": False,
            "error": "Le seuil doit être positif"
        }), 400

    cache_key = f"ecommerce:cache:logs:slow:{threshold}"

    data, cache_status = cached_response(
        cache_key,
        lambda: get_slow_logs(threshold)
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })

# 5. Statistiques globales des logs
@log_bp.route("/statistics", methods=["GET"])
def log_statistics():

    cache_key = "ecommerce:cache:logs:statistics"

    data, cache_status = cached_response(
        cache_key,
        get_log_statistics
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })
