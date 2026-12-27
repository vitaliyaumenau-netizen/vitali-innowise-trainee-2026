import json

from pymongo import MongoClient

uri = "mongodb+srv://vitaliyaumenau_db_user:HtHho1T9vO68viyo@tiktok.teexljy.mongodb.net/"
client = MongoClient(uri)

try:
    database = client.get_database("tiktok")
    movies = database.get_collection("google_play_reviews")

    # Queries for a movie that has the title 'Back to the Future'
    query = { "title": "Back to the Future" }
    movie = movies.find_one(query)

    print(json.dumps(movie, indent=4, default=str))

    client.close()

except Exception as e:  # noqa: BLE001
    raise Exception("Unable to find the document due to the following error: ", e)  # noqa: TRY002


