import os

import mongomock
from flask import current_app
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.uri_parser import parse_uri

jwt = JWTManager()
cors = CORS()


# Initialize MongoDB client connection (or in-memory Render fallback if MONGO_URI is unset) on the Flask app.
def init_mongo(app) -> Database:
    """Attach the configured MongoDB database handle to Flask extensions."""
    client = app.config.get("MONGO_CLIENT")
    uri = app.config.get("MONGO_URI", "mongodb://localhost:27017/vvitu_eventhub")
    db_name = app.config.get("MONGO_DB_NAME", "vvitu_eventhub")
    explicit_uri = app.config.get("MONGO_URI_EXPLICIT", False)
    mode = "mongodb"

    if client is None:
        if os.getenv("RENDER") and not explicit_uri and uri == "mongodb://localhost:27017/vvitu_eventhub":
            app.logger.warning(
                "MONGO_URI is not configured on Render; using in-memory mongomock fallback. "
                "Set MONGO_URI to a MongoDB Atlas URI in Render Environment Variables for persistent storage."
            )
            client = mongomock.MongoClient(tz_aware=True)
            mode = "mongomock-memory"
        else:
            client = MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True)
    elif isinstance(client, mongomock.MongoClient):
        mode = "mongomock-memory"

    if uri:
        try:
            parsed_db = parse_uri(uri).get("database")
            if parsed_db and not app.config.get("MONGO_DB_NAME_OVERRIDE"):
                db_name = parsed_db
        except Exception:
            pass

    mdb = client[db_name]
    app.extensions["mongo_client"] = client
    app.extensions["mongo_db"] = mdb
    app.extensions["mongo_mode"] = mode
    return mdb


# Return the active PyMongo database instance attached to the current Flask application.
def get_db() -> Database:
    """Return the active MongoDB database instance from the current Flask app."""
    return current_app.extensions["mongo_db"]
