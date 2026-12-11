import os

from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

# Configuration MongoDB
MONGODB_URI = os.getenv(
    "MONGODB_URI",
    "mongodb://localhost:27017"
)

MONGODB_DATABASE = os.getenv(
    "MONGODB_DATABASE",
    "ecommerce_monitoring"
)

# Connexion au serveur MongoDB
mongo_client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=5000
)

# Base de données
db = mongo_client[MONGODB_DATABASE]

# Collection des historiques d'importation
import_history_collection = db["import_history"]


def check_mongodb_connection():
    """Vérifier la connexion MongoDB."""

    try:
        mongo_client.admin.command("ping")

        return {
            "connected": True,
            "database": MONGODB_DATABASE
        }

    except Exception as error:
        return {
            "connected": False,
            "error": str(error)
        }
