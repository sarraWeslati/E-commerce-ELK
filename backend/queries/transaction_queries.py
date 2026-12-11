import os
from dotenv import load_dotenv

from backend.connections.elasticsearch_client import es

load_dotenv()

INDEX = os.getenv(
    "TRANSACTIONS_INDEX",
    "ecommerce-transactions-faker"
)


def get_all_transactions(size=100):
    response = es.search(
        index=INDEX,
        query={"match_all": {}},
        size=size
    )
    return {
        "total": response["hits"]["total"]["value"],
        "results": [hit["_source"] for hit in response["hits"]["hits"]]
    }


def get_failed_transactions():
    response = es.search(
        index=INDEX,
        query={"term": {"payment_status.keyword": "failed"}},
        size=100
    )
    return {
        "total": response["hits"]["total"]["value"],
        "results": [hit["_source"] for hit in response["hits"]["hits"]]
    }


def get_high_value_transactions(min_amount=2000):
    response = es.search(
        index=INDEX,
        query={"range": {"amount": {"gt": min_amount}}},
        size=100
    )
    return {
        "total": response["hits"]["total"]["value"],
        "results": [hit["_source"] for hit in response["hits"]["hits"]]
    }


def get_successful_revenue():
    response = es.search(
        index=INDEX,
        size=0,
        query={"term": {"payment_status.keyword": "success"}},
        aggs={
            "total_revenue": {
                "sum": {"field": "amount"}
            }
        }
    )
    return {
        "total_revenue": response["aggregations"]["total_revenue"]["value"],
        "currency": "TND"
    }


def get_payment_distribution():
    response = es.search(
        index=INDEX,
        size=0,
        aggs={
            "payment_status_distribution": {
                "terms": {"field": "payment_status.keyword"}
            }
        }
    )
    buckets = response["aggregations"]["payment_status_distribution"]["buckets"]

    return {
        bucket["key"]: bucket["doc_count"]
        for bucket in buckets
    }

def search_transactions(
    page=1,
    limit=10,
    status=None,
    payment_method=None,
    min_amount=None,
    max_amount=None
):
    """
    Recherche des transactions avec pagination et filtres.
    """

    filters = []

    # Filtre par statut
    if status:
        filters.append({
            "term": {
                "payment_status.keyword": status
            }
        })

    # Filtre par méthode de paiement
    if payment_method:
        filters.append({
            "term": {
                "payment_method.keyword": payment_method
            }
        })

    # Filtre par montant minimum
    if min_amount is not None:
        filters.append({
            "range": {
                "amount": {
                    "gte": min_amount
                }
            }
        })

    # Filtre par montant maximum
    if max_amount is not None:
        filters.append({
            "range": {
                "amount": {
                    "lte": max_amount
                }
            }
        })

    # Construction de la requête
    if filters:
        query = {
            "bool": {
                "filter": filters
            }
        }
    else:
        query = {
            "match_all": {}
        }

    # Calcul de la position de départ
    from_value = (page - 1) * limit

    response = es.search(
        index=INDEX,
        query=query,
        from_=from_value,
        size=limit,
        sort=[
            {"transaction_date.keyword": {"order": "desc"}}
        ]
    )

    total = response["hits"]["total"]["value"]

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit,
        "results": [
            hit["_source"]
            for hit in response["hits"]["hits"]
        ]
    }
