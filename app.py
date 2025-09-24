import time
import datetime
from datetime import UTC
import random
import pymongo
from playwright.sync_api import sync_playwright
from concurrent.futures import ThreadPoolExecutor, as_completed
import boto3
from utils import config

# MongoDB setup
client = pymongo.MongoClient(config.MONGO_URI)
db = client[config.MONGO_DB]
collection = db[config.MONGO_COLLECTION]

# Spaces client
s3 = boto3.client(
    "s3",
    region_name=config.SPACES_REGION,
    endpoint_url=config.SPACES_ENDPOINT,
    aws_access_key_id=config.SPACES_KEY,
    aws_secret_access_key=config.SPACES_SECRET,
)

def process_facebook_url(document):
    input_url = document['input_url']
    url_id = document['url_id']

    # Mark as processing and increment attempts
    collection.update_one(
        {"url_id": url_id},
        {
            "$set": {
                "status": "processing",
                "last_attempt": datetime.datetime.now(UTC)
            },
            "$inc": {"attempts": 1}
        }
    )

    try:
        # Random or fixed delay based on env config
        delay = random.randint(config.FETCH_DELAY_MIN, config.FETCH_DELAY_MAX)
        print(f"⏳ Waiting {delay}s before fetching URL ID: {url_id}")
        time.sleep(delay)

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=config.HEADLESS,  # ✅ now controlled by .env
                timeout=40000,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-infobars",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                ]
            )
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.5845.140 Safari/537.36",
                locale="en-US",
                timezone_id="Europe/London",
            )
            page = context.new_page()
            page.goto(input_url, timeout=60000)

            # Close popup if exists
            try:
                close_button = page.locator("div[aria-label='Close'][role='button']")
                close_button.click(timeout=5000)
                print(f"Popup closed for URL ID: {url_id}")
            except:
                print(f"No popup found for URL ID: {url_id}")

            page.wait_for_load_state("networkidle", timeout=60000)
            html = page.content()

            if 'profile_tile_section_type' in html or 'full_address' in html:
                filename = f"{config.MONGO_DB}/{config.MONGO_COLLECTION}/{url_id}.html"
                try:
                    s3.put_object(
                        Bucket=config.SPACES_BUCKET,
                        Key=filename,
                        Body=html.encode("utf-8"),
                        ContentType="text/html",
                        ACL="public-read" if config.FILE_VISIBILITY == "public" else "private"
                    )
                    # Build a public URL (use CDN endpoint if provided; else bucket subdomain)
                    try:
                        cdn = getattr(config, "SPACES_CDN_ENDPOINT", None)  # optional
                        if cdn:
                            base = cdn.rstrip("/")
                            public_url = f"{base}/{filename}"
                        else:
                            ep = config.SPACES_ENDPOINT.rstrip("/")
                            if ep.startswith("http"):
                                ep = ep.split("://", 1)[1]
                            public_url = f"https://{config.SPACES_BUCKET}.{ep}/{filename}"
                    except Exception as e_build:
                        public_url = None
                        print(f"⚠️ Could not build public URL for {url_id}: {e_build}")

                    print(f"✅ Uploaded {filename} to Spaces")
                    if public_url:
                        print(f"🔗 URL: {public_url}")

                    # Save status + URL back to the same Mongo object
                    collection.update_one(
                        {"url_id": url_id},
                        {"$set": {
                            "status": "page_saved",
                            "error_msg": None,
                            "file_url": public_url  # saved only on success
                        }}
                    )
                except Exception as e:
                    print(f"❌ S3 Upload Failed for {url_id}: {e}")
                    collection.update_one(
                        {"url_id": url_id},
                        {"$set": {"status": "s3_error", "error_msg": str(e)}}
                    )

            elif "When this happens" in html:
                print(f"⚠️ Private/deleted page for {url_id}")
                collection.update_one(
                    {"url_id": url_id},
                    {"$set": {"status": "page_not_saved", "error_msg": "Page inaccessible"}}
                )

            elif "You must log in to continue." in html:
                print(f"⚠️ Login required for {url_id}")
                collection.update_one(
                    {"url_id": url_id},
                    {"$set": {"status": "page_not_saved", "error_msg": "Login required"}}
                )

            else:
                print(f"⚠️ Unknown page type for {url_id}")
                collection.update_one(
                    {"url_id": url_id},
                    {"$set": {"status": "page_not_saved", "error_msg": "Unknown page type"}}
                )

            browser.close()

    except Exception as e:
        print(f"❌ Error processing {url_id}: {e}")
        collection.update_one(
            {"url_id": url_id},
            {"$set": {"status": "error", "error_msg": str(e)}}
        )

# Fetch all URLs with status 'pending'
all_data = list(collection.find({'status': 'pending'}))

MAX_THREADS = 1  # increase carefully if server has enough resources
with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
    futures = [executor.submit(process_facebook_url, doc) for doc in all_data]
    for future in as_completed(futures):
        future.result()
