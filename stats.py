import pymongo
from utils import config

# MongoDB setup
client = pymongo.MongoClient(config.MONGO_URI)
db = client[config.MONGO_DB]
collection = db[config.MONGO_COLLECTION]

def print_stats():
    total = collection.count_documents({})
    pending = collection.count_documents({"status": "pending"})
    saved = collection.count_documents({"status": "page_saved"})
    not_saved = collection.count_documents({"status": "page_not_saved"})
    errors = collection.count_documents({"status": {"$in": ["error", "s3_error"]}})
    processing = collection.count_documents({"status": "processing"})

    recent_error = collection.find_one(
        {"status": {"$in": ["error", "s3_error", "page_not_saved"]}},
        sort=[("last_attempt", -1)]
    )

    print("\n=== URL Stats ===")
    print(f"📂 Database:    {config.MONGO_DB}")
    print(f"📑 Collection:  {config.MONGO_COLLECTION}")
    print(f"📊 Total:       {total}")
    print(f"⏳ Pending:     {pending}")
    print(f"⚙️ Processing:  {processing}")
    print(f"✅ Saved:       {saved}")
    print(f"⚠️ Not Saved:   {not_saved}")
    print(f"❌ Errors:      {errors}")
    if recent_error:
        print(f"Last Error (url_id={recent_error['url_id']}): {recent_error.get('error_msg')}")
    print("================\n")

if __name__ == "__main__":
    print_stats()
