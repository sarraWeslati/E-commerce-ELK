from datetime import datetime, timezone

from bson import ObjectId

from backend.connections.mongodb_client import (
    import_history_collection
)


def save_import_history(
    filename,
    file_type,
    index_name,
    imported_count,
    status,
    errors=None
):
    """
    Enregistrer une importation dans MongoDB.
    """

    history = {
        "filename": filename,
        "file_type": file_type,
        "index_name": index_name,
        "imported_count": imported_count,
        "status": status,
        "errors": errors or [],
        "import_date": datetime.now(timezone.utc)
    }

    result = import_history_collection.insert_one(history)

    return str(result.inserted_id)


def get_import_history():
    """
    Récupérer toutes les importations.
    """

    history = import_history_collection.find().sort(
        "import_date",
        -1
    )

    results = []

    for item in history:
        item["_id"] = str(item["_id"])
        item["import_date"] = item["import_date"].isoformat()

        results.append(item)

    return results


def get_import_by_id(history_id):
    """
    Récupérer une importation par son identifiant.
    """

    if not ObjectId.is_valid(history_id):
        return None

    item = import_history_collection.find_one({
        "_id": ObjectId(history_id)
    })

    if item is None:
        return None

    item["_id"] = str(item["_id"])
    item["import_date"] = item["import_date"].isoformat()

    return item
