import pandas as pd

from elasticsearch.helpers import scan
from backend.connections.elasticsearch_client import es


TRANSACTION_INDICES = [
    "ecommerce-transactions",
    "ecommerce-transactions-faker"
]


def load_transactions(indices=None):
    """
    Récupère les transactions depuis Elasticsearch
    et les retourne sous forme de DataFrame Pandas.
    """

    indices = indices or TRANSACTION_INDICES

    if not es.ping():
        raise ConnectionError("Impossible de contacter Elasticsearch.")

    transactions = []

    for index in indices:
        if not es.indices.exists(index=index):
            print(f"[WARNING] Index introuvable : {index}")
            continue

        query = {
            "query": {
                "match_all": {}
            }
        }

        try:
            documents = scan(
                client=es,
                index=index,
                query=query,
                size=500,
                preserve_order=False
            )

            for document in documents:
                source = document.get("_source", {}).copy()

                source["_id"] = document.get("_id")
                source["_index"] = document.get("_index")

                transactions.append(source)

            print(f"[INFO] Index traité : {index}")

        except Exception as error:
            raise RuntimeError(
                f"Erreur pendant la lecture de {index} : {error}"
            ) from error

    if not transactions:
        return pd.DataFrame()

    dataframe = pd.DataFrame(transactions)

    print(f"[INFO] Total des transactions récupérées : {len(dataframe)}")

    return dataframe
