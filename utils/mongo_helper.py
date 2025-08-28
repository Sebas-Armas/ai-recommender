from __future__ import annotations

import logging
from typing import Any, Dict, Iterable, List, Optional

from pymongo import MongoClient, ReturnDocument
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from config import MONGO_URI, MONGO_DB

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class MongoHelper:
    """
    Simple MongoDB helper encapsulating common operations.

    Usage:
        helper = MongoClient(collection_name)
        helper.insert_one({...})
        helper.find({"province": "Madrid"})
    """

    def __init__(self, collection_name: str, **client_kwargs: Any):
        """
        Initialize the helper and client.

        :param collection_name: Collection name.
        :param client_kwargs: Additional kwargs forwarded to MongoClient.
        """
        print(MONGO_URI, MONGO_DB)
        self._client = MongoClient(MONGO_URI, **client_kwargs)
        self._db = self._client[MONGO_DB]
        self.collection: Collection = self._db[collection_name]

    def insert_one(self, document: Dict[str, Any], upsert: bool = False) -> Optional[Any]:
        """
        Insert a single document. If upsert and a conflict on unique key occurs, replace or update.

        :param document: Document to insert.
        :param upsert: If True, perform upsert based on place_id.
        :return: Inserted ID or updated document.
        """
        try:
            if upsert and "place_id" in document:
                result = self.collection.find_one_and_replace(
                    {"place_id": document["place_id"]},
                    document,
                    upsert=True,
                    return_document=ReturnDocument.AFTER,
                )
                return result
            res = self.collection.insert_one(document)
            return res.inserted_id
        except PyMongoError:
            logger.exception(f'insert_one failed for document with place_id={document.get("place_id")}')
            return None

    def insert_many(self, documents: Iterable[Dict[str, Any]], ordered: bool = False) -> Dict[str, Any]:
        """
        Insert multiple documents in bulk.

        :param documents: Iterable of documents.
        :param ordered: If False, continues on errors (best for dedup tolerant).
        :return: Insert result summary.
        """
        try:
            result = self.collection.insert_many(list(documents), ordered=ordered)
            return {"inserted_count": len(result.inserted_ids), "inserted_ids": result.inserted_ids}
        except PyMongoError:
            logger.exception("insert_many failed")
            return {"inserted_count": 0, "inserted_ids": []}

    def find(
        self,
        filter: Dict[str, Any] = {},
        projection: Optional[Dict[str, Any]] = None,
        limit: int = 0,
        sort: Optional[List[tuple]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Find documents matching filter.

        :param filter: MongoDB filter dict.
        :param projection: Fields to include/exclude.
        :param limit: Maximum number of documents (0 = no limit).
        :param sort: List of (field, direction) tuples for sorting.
        :return: List of documents.
        """
        cursor = self.collection.find(filter, projection)
        if sort:
            cursor = cursor.sort(sort)
        if limit > 0:
            cursor = cursor.limit(limit)
        return list(cursor)

    def get_field_values(
        self,
        field_name: str,
        filter: Optional[Dict[str, Any]] = {},
        sort: Optional[List[tuple]] = None,
        limit: int = 0
    ) -> List[Any]:
        """
        Get all values of a given field from documents matching a filter.

        :param field_name: The name of the field to extract.
        :param filter: Query filter (default: all documents).
        :param sort: Sort order (e.g., [("name", 1)]).
        :param limit: Max number of results (0 = no limit).
        :return: List of field values.
        """
        projection = {field_name: 1}
        results = self.find(filter=filter, projection=projection, sort=sort, limit=limit)
        return [doc[field_name] for doc in results if field_name in doc]

    def find_one(self, filter: Dict[str, Any], projection: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Find a single document.

        :param filter: Query filter.
        :param projection: Fields to return.
        :return: Single document or None.
        """
        return self.collection.find_one(filter, projection)

    def update_one(
        self,
        filter: Dict[str, Any],
        update: Dict[str, Any],
        upsert: bool = False,
    ) -> bool:
        """
        Update a single document.

        :param filter: Query filter.
        :param update: Update spec (e.g., {"$set": {...}}).
        :param upsert: Whether to insert if missing.
        :return: True if modified or upserted.
        """
        try:
            result = self.collection.update_one(filter, update, upsert=upsert)
            return result.modified_count > 0 or (upsert and result.upserted_id is not None)
        except PyMongoError:
            logger.exception("update_one failed for filter=%s", filter)
            return False

    def update_many(self, filter: Dict[str, Any], update: Dict[str, Any]) -> int:
        """
        Update multiple documents.

        :param filter: Query filter.
        :param update: Update spec.
        :return: Number of documents modified.
        """
        try:
            result = self.collection.update_many(filter, update)
            return result.modified_count
        except PyMongoError:
            logger.exception("update_many failed for filter=%s", filter)
            return 0

    def mark_reviews_processed(self, place_filter: Dict[str, Any]) -> int:
        """
        Example helper: mark all nested review documents as processed for matching places.

        :param place_filter: Filter to select place documents.
        :return: Count of modified place documents.
        """
        update = {"$set": {"reviews.$[rev].processed": True}}
        array_filters = [{"rev.processed": False}]
        try:
            result = self.collection.update_many(
                place_filter, update, array_filters=array_filters
            )
            return result.modified_count
        except PyMongoError:
            logger.exception("mark_reviews_processed failed for filter=%s", place_filter)
            return 0

    def find_unprocessed_reviews(
        self, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Retrieve place documents that contain at least one review with processed=False.

        :param limit: Maximum number of place docs to fetch.
        :return: List of place documents.
        """
        filter_query = {"reviews.processed": False}
        projection = {"reviews": 1, "place_id": 1, "name": 1, "category": 1, "province": 1}
        return self.find(filter_query, projection=projection, limit=limit)

    def exists_by_id(self, place_id: str) -> bool:
        """
        Check if a place exists in the collection by its _id.

        :param place_id: Google Place ID (also Mongo _id).
        :return: True if document exists, False otherwise.
        """
        return self.collection.count_documents({"_id": place_id}, limit=1) > 0

    def find_id_by_province(self, province: str) -> str:
        """Return the IDs of documents matching a province."""
        result = self.find_one({"province_name": province}, {"_id": 1})
        return result["_id"]

    def find_places_by_province_id(self, province_id: str) -> List[Dict[str, Any]]:
        """Return all places for a given province."""
        return self.find({"province_id": province_id})

    def delete(self, filter: Dict[str, Any]) -> int:
        """
        Delete documents matching filter.

        :param filter: Filter dict.
        :return: Number of documents deleted.
        """
        try:
            result = self.collection.delete_many(filter)
            return result.deleted_count
        except PyMongoError:
            logger.exception("delete failed for filter=%s", filter)
            return 0
    
    def close(self):
        self._client.close()
