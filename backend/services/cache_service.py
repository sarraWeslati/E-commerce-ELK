import json
import logging

from redis.exceptions import RedisError

from backend.connections.redis_client import (
    redis_client,
    CACHE_TTL
)

logger = logging.getLogger(__name__)


def get_cache(key):
    """
    Récupérer une donnée depuis Redis.
    Retourne None si la clé n'existe pas.
    """

    try:
        data = redis_client.get(key)

        if data is None:
            return None

        return json.loads(data)

    except (RedisError, json.JSONDecodeError) as error:
        logger.warning("Erreur lecture cache Redis : %s", error)
        return None


def set_cache(key, data, ttl=CACHE_TTL):
    """
    Enregistrer une donnée dans Redis avec expiration.
    """

    try:
        serialized_data = json.dumps(data, default=str)

        redis_client.setex(
            key,
            ttl,
            serialized_data
        )

        return True

    except (RedisError, TypeError, ValueError) as error:
        logger.warning("Erreur écriture cache Redis : %s", error)
        return False


def delete_cache(key):
    """Supprimer une clé du cache."""

    try:
        redis_client.delete(key)
        return True

    except RedisError as error:
        logger.warning("Erreur suppression cache Redis : %s", error)
        return False


def clear_cache():
    """
    Supprimer uniquement les clés appartenant
    au cache de l'application E-Commerce.
    """

    try:
        keys = redis_client.scan_iter(
            match="ecommerce:cache:*"
        )

        deleted_count = 0

        for key in keys:
            deleted_count += redis_client.delete(key)

        return deleted_count

    except RedisError as error:
        logger.warning("Erreur vidage cache Redis : %s", error)
        return 0
