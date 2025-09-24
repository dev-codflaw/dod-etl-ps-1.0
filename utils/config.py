import os
from dotenv import load_dotenv

load_dotenv()

# MongoDB
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION")

# Spaces
SPACES_KEY = os.getenv("SPACES_KEY")
SPACES_SECRET = os.getenv("SPACES_SECRET")
SPACES_REGION = os.getenv("SPACES_REGION")
SPACES_BUCKET = os.getenv("SPACES_BUCKET")
SPACES_ENDPOINT = os.getenv("SPACES_ENDPOINT")
FILE_VISIBILITY = os.getenv("FILE_VISIBILITY", "private")
FETCH_DELAY_MIN = int(os.getenv("FETCH_DELAY_MIN", 10))
FETCH_DELAY_MAX = int(os.getenv("FETCH_DELAY_MAX", 20))

# ✅ Toggle headless from .env
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"