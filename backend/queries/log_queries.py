import os
from dotenv import load_dotenv

from backend.connections.elasticsearch_client import es

load_dotenv()

INDEX = os.getenv(
    "LOGS_INDEX",
    "ecommerce-application-logs-faker"
)


def get_all_logs(size=100):
    """Récupérer les logs applicatifs."""
    response = es.search(
        index=INDEX,
        query={"match_all": {}},
        size=size
    )

    return {
        "total": response["hits"]["total"]["value"],
        "results": [
            hit["_source"] for hit in response["hits"]["hits"]
        ]
    }


def get_error_logs():
    """Rechercher les logs de niveau ERROR."""
    response = es.search(
        index=INDEX,
        query={
            "term": {
                "level.keyword": "ERROR"
            }
        },
        size=100
    )

    return {
        "total": response["hits"]["total"]["value"],
        "results": [
            hit["_source"] for hit in response["hits"]["hits"]
        ]
    }


def get_server_errors():
    """Rechercher les erreurs HTTP >= 500."""
    response = es.search(
        index=INDEX,
        query={
            "range": {
                "http_status": {
                    "gte": 500
                }
            }
        },
        size=100
    )

    return {
        "total": response["hits"]["total"]["value"],
        "results": [
            hit["_source"] for hit in response["hits"]["hits"]
        ]
    }


def get_slow_logs(max_response_time=3000):
    """Rechercher les requêtes dont le temps de réponse dépasse le seuil."""
    response = es.search(
        index=INDEX,
        query={
            "range": {
                "response_time": {
                    "gt": max_response_time
                }
            }
        },
        size=100
    )

    return {
        "total": response["hits"]["total"]["value"],
        "results": [
            hit["_source"] for hit in response["hits"]["hits"]
        ]
    }

def get_log_statistics():
    """Récupérer le nombre total de logs et leur répartition par niveau."""

    response = es.search(
        index=INDEX,
        size=0,
        aggs={
            "logs_by_level": {
                "terms": {
                    "field": "level.keyword",
                    "size": 10
                }
            }
        }
    )

    total = response["hits"]["total"]["value"]

    statistics = {
        "total": total,
        "INFO": 0,
        "WARNING": 0,
        "ERROR": 0,
        "CRITICAL": 0
    }

    for bucket in response["aggregations"]["logs_by_level"]["buckets"]:
        level = bucket["key"]

        if level in statistics:
            statistics[level] = bucket["doc_count"]

    return statistics
