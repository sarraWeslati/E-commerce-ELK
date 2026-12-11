from flask import Blueprint, jsonify, request

from backend.queries.transaction_queries import (
    get_all_transactions,
    get_failed_transactions,
    get_high_value_transactions,
    get_successful_revenue,
    get_payment_distribution,
    search_transactions
)

from backend.services.cache_service import (
    get_cache,
    set_cache
)

transaction_bp = Blueprint("transactions", __name__)


def cached_response(cache_key, query_function):
    """
    Récupérer les données depuis Redis.
    Si elles n'existent pas, interroger Elasticsearch
    puis enregistrer le résultat dans Redis.
    """

    cached_data = get_cache(cache_key)

    if cached_data is not None:
        return cached_data, "HIT"

    data = query_function()
    set_cache(cache_key, data)

    return data, "MISS"


@transaction_bp.route("", methods=["GET"])
def all_transactions():
    size = request.args.get("size", default=100, type=int)

    if size < 1 or size > 1000:
        return jsonify({
            "success": False,
            "error": "size doit être compris entre 1 et 1000"
        }), 400

    data, cache_status = cached_response(
        f"ecommerce:cache:transactions:all:{size}",
        lambda: get_all_transactions(size)
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })


@transaction_bp.route("/failed", methods=["GET"])
def failed_transactions():

    data, cache_status = cached_response(
        "ecommerce:cache:transactions:failed",
        get_failed_transactions
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })


@transaction_bp.route("/high-value", methods=["GET"])
def high_value_transactions():
    amount = request.args.get(
        "min_amount",
        default=2000.0,
        type=float
    )

    if amount < 0:
        return jsonify({
            "success": False,
            "error": "Le montant doit être positif"
        }), 400

    data, cache_status = cached_response(
        f"ecommerce:cache:transactions:high-value:{amount}",
        lambda: get_high_value_transactions(amount)
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })


@transaction_bp.route("/revenue", methods=["GET"])
def revenue():

    data, cache_status = cached_response(
        "ecommerce:cache:transactions:revenue",
        get_successful_revenue
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })


@transaction_bp.route("/distribution", methods=["GET"])
def distribution():

    data, cache_status = cached_response(
        "ecommerce:cache:transactions:distribution",
        get_payment_distribution
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        "distribution": data
    })


@transaction_bp.route("/search", methods=["GET"])
def search_transactions_route():

    page = request.args.get("page", default=1, type=int)
    limit = request.args.get("limit", default=10, type=int)

    status = request.args.get("status")
    payment_method = request.args.get("payment_method")

    min_amount = request.args.get("min_amount", type=float)
    max_amount = request.args.get("max_amount", type=float)

    # Validation de la pagination
    if page < 1 or limit < 1 or limit > 100:
        return jsonify({
            "success": False,
            "error": "page doit être >= 1 et limit compris entre 1 et 100"
        }), 400

    # Validation du statut
    if status and status not in ["success", "failed"]:
        return jsonify({
            "success": False,
            "error": "Statut invalide. Valeurs acceptées : success, failed"
        }), 400

    # Validation des montants
    if min_amount is not None and min_amount < 0:
        return jsonify({
            "success": False,
            "error": "min_amount doit être positif"
        }), 400

    if max_amount is not None and max_amount < 0:
        return jsonify({
            "success": False,
            "error": "max_amount doit être positif"
        }), 400

    if (
        min_amount is not None
        and max_amount is not None
        and min_amount > max_amount
    ):
        return jsonify({
            "success": False,
            "error": "min_amount ne peut pas dépasser max_amount"
        }), 400

    # Construction de la clé Redis
    cache_key = (
        f"ecommerce:cache:transactions:search:"
        f"{page}:{limit}:{status}:{payment_method}:"
        f"{min_amount}:{max_amount}"
    )

    data, cache_status = cached_response(
        cache_key,
        lambda: search_transactions(
            page=page,
            limit=limit,
            status=status,
            payment_method=payment_method,
            min_amount=min_amount,
            max_amount=max_amount
        )
    )

    return jsonify({
        "success": True,
        "cache": cache_status,
        **data
    })
