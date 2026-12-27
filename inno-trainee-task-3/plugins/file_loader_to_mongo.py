from urllib.parse import quote_plus
from pymongo import MongoClient, ReplaceOne

from airflow.hooks.base import BaseHook
from airflow.models import Variable
from plugins.parcer_csv import ParcerCsv


from urllib.parse import quote_plus, urlencode


def build_mongo_uri(conn_id: str = "mongo") -> str:
    conn = BaseHook.get_connection(conn_id)

    extra = conn.extra_dejson or {}
    if extra.get("uri"):
        return extra["uri"]

    host = conn.host or "localhost"
    is_srv = bool(extra.get("srv")) or host.endswith(".mongodb.net")
    scheme = "mongodb+srv" if is_srv else "mongodb"

    port_part = "" if is_srv or not conn.port else f":{conn.port}"

    auth_part = ""
    if conn.login:
        user = quote_plus(conn.login)
        password = quote_plus(conn.password or "")
        auth_part = f"{user}:{password}@"

    query_params: dict[str, str] = {}
    if extra.get("authSource"):
        query_params["authSource"] = str(extra["authSource"])
    if not is_srv and extra.get("ssl"):
        query_params["tls"] = "true"
    if extra.get("allow_insecure"):
        query_params["tlsAllowInvalidCertificates"] = "true"

    query = f"?{urlencode(query_params)}" if query_params else ""

    return f"{scheme}://{auth_part}{host}{port_part}/{query}"


class FileLoaderToMongo:
    def __init__(self, mongo_uri: str, db_name: str, collection_name: str):
        self.mongo_uri = mongo_uri
        self.db_name = db_name
        self.collection_name = collection_name

    @classmethod
    def from_airflow(
        cls,
        conn_id: str = "mongo",
        db_var: str = "mongo_db_name",
        collection_var: str = "mongo_collection_name",
    ) -> "FileLoaderToMongo":
        mongo_uri = build_mongo_uri(conn_id=conn_id)
        db_name = Variable.get(db_var)
        collection_name = Variable.get(collection_var)

        if not db_name or not collection_name:
            raise ValueError("Variables mongo_db_name and mongo_collection_name must be non-empty")

        return cls(
            mongo_uri=mongo_uri,
            db_name=db_name,
            collection_name=collection_name,
        )

    def load_file_to_mongo(self, file_path: str):
        client = MongoClient(self.mongo_uri)
        try:
            db = client[self.db_name]
            collection = db[self.collection_name]

            parser = ParcerCsv(file_path)
            records = parser.read_csv()

            if records:
                
                if any(not record.get("reviewId") for record in records):
                    raise ValueError("Every record must have a reviewId")
                
                collection.create_index("reviewId", unique=True)
                collection.bulk_write(
                    [
                        ReplaceOne(
                            {"reviewId": record["reviewId"]},
                            record,
                            upsert=True,
                        )
                        for record in records
                    ],
                    ordered=False,
                )
                print(f"Successfully inserted {len(records)} records into {self.collection_name}")
            else:
                print(f"No records to insert into {self.collection_name}")
        finally:
            client.close()