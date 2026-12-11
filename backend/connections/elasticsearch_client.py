from elasticsearch import Elasticsearch
import os
from dotenv import load_dotenv

load_dotenv()

ELASTICSEARCH_URL = os.getenv(
    "ELASTICSEARCH_URL",
    "http://localhost:9200"
)

es = Elasticsearch(
    ELASTICSEARCH_URL,
    request_timeout=10
)


def check_elasticsearch_connection():
    try:
        if es.ping():
            info = es.info()
            return {
                "connected": True,
                "cluster": info["cluster_name"],
                "version": info["version"]["number"]
            }

        return {
            "connected": False,
            "error": "Elasticsearch ne répond pas."
        }

    except Exception as e:
        return {
            "connected": False,
            "error": str(e)
        }
