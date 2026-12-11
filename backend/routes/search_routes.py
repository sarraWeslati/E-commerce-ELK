from flask import Blueprint, jsonify, request
from bson import ObjectId
from datetime import datetime
import re

from backend.connections.elasticsearch_client import es
from backend.connections.mongodb_client import import_history_collection

search_bp = Blueprint("search", __name__)

TRANSACTIONS_INDEX = "ecommerce-transactions-faker"
LOGS_INDEX = "ecommerce-application-logs-faker"


@search_bp.route("", methods=["GET"])
def global_search():

    query = request.args.get("q", "").strip()

    if not query:
        return jsonify({
            "success": False,
            "error": "Veuillez saisir un terme de recherche."
        }), 400

    if len(query) > 100:
        return jsonify({
            "success": False,
            "error": "La recherche ne doit pas dépasser 100 caractères."
        }), 400

    results = {
        "transactions": [],
        "logs": [],
        "history": []
    }

    # =====================================
    # 1. RECHERCHE DANS LES TRANSACTIONS
    # =====================================

    try:
        transaction_query = {
            "bool": {
                "should": [
                    {
                        "multi_match": {
                            "query": query,
                            "fields": [
                                "transaction_id",
                                "user_id",
                                "product_id",
                                "payment_status",
                                "payment_method"
                            ],
                            "type": "best_fields"
                        }
                    },
                    {
                        "wildcard": {
                            "transaction_id.keyword": {
                                "value": f"*{query}*",
                                "case_insensitive": True
                            }
                        }
                    },
                    {
                        "wildcard": {
                            "user_id.keyword": {
                                "value": f"*{query}*",
                                "case_insensitive": True
                            }
                        }
                    },
                    {
                        "wildcard": {
                            "product_id.keyword": {
                                "value": f"*{query}*",
                                "case_insensitive": True
                            }
                        }
                    }
                ],
                "minimum_should_match": 1
            }
        }

        response = es.search(
            index=TRANSACTIONS_INDEX,
            query=transaction_query,
            size=20
        )

        results["transactions"] = [
            hit["_source"]
            for hit in response["hits"]["hits"]
        ]

    except Exception as error:
        print("Erreur recherche transactions :", error)

    # =====================================
    # 2. RECHERCHE DANS LES LOGS
    # =====================================

    try:
        log_query = {
            "multi_match": {
                "query": query,
                "fields": [
                    "message",
                    "level",
                    "service",
                    "http_status"
                ],
                "type": "best_fields"
            }
        }

        response = es.search(
            index=LOGS_INDEX,
            query=log_query,
            size=20
        )

        results["logs"] = [
            hit["_source"]
            for hit in response["hits"]["hits"]
        ]

    except Exception as error:
        print("Erreur recherche logs :", error)

    # =====================================
    # 3. RECHERCHE DANS MONGODB
    # =====================================

    try:
        safe_query = re.escape(query)

        history_query = {
            "$or": [
                {"filename": {"$regex": safe_query, "$options": "i"}},
                {"file_type": {"$regex": safe_query, "$options": "i"}},
                {"index_name": {"$regex": safe_query, "$options": "i"}},
                {"status": {"$regex": safe_query, "$options": "i"}}
            ]
        }

        history = import_history_collection.find(
            history_query
        ).sort(
            "import_date", -1
        ).limit(20)

        for item in history:
            item["_id"] = str(item["_id"])

            if isinstance(item.get("import_date"), datetime):
                item["import_date"] = item["import_date"].isoformat()

            results["history"].append(item)

    except Exception as error:
        print("Erreur recherche historique :", error)

    # =====================================
    # 4. RESULTAT GLOBAL
    # =====================================

    total = (
        len(results["transactions"])
        + len(results["logs"])
        + len(results["history"])
    )

    return jsonify({
        "success": True,
        "query": query,
        "total": total,
        "results": results
    })
