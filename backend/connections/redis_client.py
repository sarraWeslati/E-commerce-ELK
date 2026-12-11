import os
import redis

from dotenv import load_dotenv

load_dotenv()

# Configuration Redis
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

CACHE_TTL = int(os.getenv("CACHE_TTL", 60))

# Connexion Redis
redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    decode_responses=True,
    socket_connect_timeout=5
)


def check_redis_connection():
    """Vérifier la connexion Redis."""

    try:
        redis_client.ping()

        return {
            "connected": True,
            "host": REDIS_HOST,
            "port": REDIS_PORT,
            "database": REDIS_DB
        }

    except redis.RedisError as error:
        return {
            "connected": False,
            "error": str(error)
        }
