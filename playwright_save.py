# import os
# import time
# import pymongo
# from pymongo import MongoClient
# from playwright.sync_api import sync_playwright
#
# client = pymongo.MongoClient("mongodb://localhost:27017/")
# db = client["Facebook"]
# collection = db["Input_batch_bc"]
# pdp_data = db["pdp_test"]
#
# all_data = collection.find({'status':'page_not_saved'})
# for url in all_data:
#     input_url = url['input_url']
#     idd = url['url_id']
#
#
#     FB_URL = input_url
#
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#             headless=False,
#             timeout=40000,
#             args=[
#                 "--disable-blink-features=AutomationControlled",  # hides webdriver property
#                 "--disable-infobars",  # hides "Chrome is being controlled by automated test software"
#                 "--no-sandbox",
#                 "--disable-dev-shm-usage",
#             ]
#         )
#         context = browser.new_context()
#         page = context.new_page()
#
#         # Go to the Facebook page
#         page.goto(FB_URL, timeout=60000)
#
#         # ✅ Try to close the login popup if it appears
#         try:
#             close_button = page.locator("div[aria-label='Close'][role='button']")
#             close_button.click(timeout=5000)
#             print("Popup closed.")
#         except:
#             print("No popup found.")
#
#         # Wait until page network is idle
#         page.wait_for_load_state("networkidle", timeout=60000)
#
#         # ✅ Save page HTML
#         html = page.content()
#         with open("facebook_page.html", "w", encoding="utf-8") as f:
#             f.write(html)
#         print("Page HTML saved.")
#
#
#         browser.close()


import os
import time
import pymongo
from pymongo import MongoClient
from playwright.sync_api import sync_playwright
from concurrent.futures import ThreadPoolExecutor, as_completed

# MongoDB setup
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["FacebookETL_InputData"]
collection = db["batch_aa"]
pdp_data = db["pdp_test"]


# Function to process a single URL
# SAVE_FOLDER = r"C:\Facebook_pages\playwright_page"
SAVE_FOLDER = "/home/veronica/Desktop/dod_etl_tool/Facebook_pages/playwright_page"
os.makedirs(SAVE_FOLDER, exist_ok=True)  # ensure folder exists


def process_facebook_url(document):
    input_url = document['input_url']
    url_id = document['url_id']

    filename = os.path.join(SAVE_FOLDER, f"{url_id}.html")
    if os.path.exists(filename):
        print(f"File already exists for URL ID: {url_id}, skipping...")
        return

    FB_URL = input_url
    try:
        time.sleep(10)
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False,
                timeout=40000,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-infobars",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                ]
            )
            # time.sleep(5)
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.5845.140 Safari/537.36",
                locale="en-US",
                timezone_id="Europe/London",
            )
            time.sleep(5)
            page = context.new_page()
            page.goto(FB_URL, timeout=60000)

            # Close popup if exists
            try:
                time.sleep(2)
                close_button = page.locator("div[aria-label='Close'][role='button']")
                close_button.click(timeout=5000)
                print(f"Popup closed for URL ID: {url_id}")
            except:
                print(f"No popup found for URL ID: {url_id}")

            # Wait for network idle
            time.sleep(2)
            page.wait_for_load_state("networkidle", timeout=60000)

            # Save HTML to C:\Facebook_pages
            html = page.content()

            if 'profile_tile_section_type' in html or 'full_address' in html:
                filename = os.path.join(SAVE_FOLDER, f"{url_id}.html")
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"Page HTML saved for URL ID: {url_id} at {filename}")
                browser.close()

            elif " When this happens, it's usually because the owner only shared it with         a small group of people or changed who can see it, or it's been deleted." in html:
                print(f"Private/deleted page detected for URL ID: {url_id}, skipping...")
                browser.close()
                return

            elif "You must log in to continue." in html:
                print(f"Login page detected for URL ID: {url_id}, skipping...")
                browser.close()
                return

            else:
                print(f"Unknown page type for URL ID: {url_id}, skipping...")
                browser.close()
                return

            # if "You must log in to continue." in html:
            #     print(f"login page")
            # elif "When this happens, it's usually because the owner only shared it with         a small group of people or changed who can see it, or it's been deleted." in html:
            #     print(f"Private/deleted page detected for URL ID: {url_id}, skipping...")
            #     return

            # filename = os.path.join(SAVE_FOLDER, f"{url_id}.html")
            # with open(filename, "w", encoding="utf-8") as f:
            #     f.write(html)
            # print(f"Page HTML saved for URL ID: {url_id} at {filename}")
            #
            # browser.close()

            # Update MongoDB status
            # collection.update_one(
            #     {"url_id": url_id},
            #     {"$set": {"status": "page_saved"}}
            # )

    except Exception as e:
        print(f"Error processing URL ID {url_id}: {e}")
        # collection.update_one(
        #     {"url_id": url_id},
        #     {"$set": {"status": "error"}}
        # )

# Fetch all URLs with status 'page_not_saved'
all_data = list(collection.find({'status': 'pending'}))

# Run with ThreadPoolExecutor
MAX_THREADS = 1  # Adjust based on your machine resources

with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
    futures = [executor.submit(process_facebook_url, doc) for doc in all_data]
    for future in as_completed(futures):
        future.result()

