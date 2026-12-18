from flask import current_app
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.uri_parser import parse_uri

jwt = JWTManager()
cors = CORS()


def init_mongo(app) -> Database:
    """Attach the configured MongoDB database handle to Flask extensions."""
    client = app.config.get("MONGO_CLIENT")
    uri = app.config.get("MONGO_URI", "mongodb://localhost:27017/vvitu_eventhub")
    db_name = app.config.get("MONGO_DB_NAME", "vvitu_eventhub")

    if client is None:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True)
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
    return mdb


def get_db() -> Database:
    """Return the active MongoDB database instance from the current Flask app."""
    return current_app.extensions["mongo_db"]
