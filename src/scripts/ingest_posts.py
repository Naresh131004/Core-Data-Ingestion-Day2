import requests
import json
import time
import sys
import logging
import os

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s-%(levelname)s-%(message)s',
    handlers=[
        logging.FileHandler("data/pipeline.log"),
        logging.StreamHandler()
    ]
)
def fetch_paginated_posts(base_url, limit=10):
    all_records = []
    current_page = 1

    logging.info(f"Initialized API Ingestion Engine from: {base_url}")

    while True:
        params = {
            '_page': current_page,
            '_limit': limit
        }
        try:
            logging.info(f"Fetching page {current_page}...")
            response = requests.get(base_url, params=params, timeout=10)
            
            # Catch HTTP status errors instantly (4xx, 5xx codes)
            response.raise_for_status()

            if response.status_code == 429:
                logging.info("⚠️ Rate limit hit (429). Implementing backoff delay...")
                time.sleep(5)
                continue
                
            page_data = response.json()
            if not page_data or len(page_data) == 0:
                logging.info("🏁 No more records returned from server. Breaking ingestion loop.")
                break
                
            logging.info(f"Successfully ingested {len(page_data)} rows from page {current_page}")

            for record in page_data:
                cleaned_record = {
                    "post_id": record.get("id"),
                    "user_id": record.get("userId"),
                    "title_cleaned": record.get("title", "").strip().upper(),
                    "body_excerpt": record.get("body", "")[:50].replace("\n", " ")
                }
                all_records.append(cleaned_record)
            
            current_page+=1

            time.sleep(0.5)
        
        except requests.exceptions.HTTPError as httperr:
            logging.error(f"HTTP Error: {httperr}")
            sys.exit(1)
        
        except requests.exceptions.RequestException as req_err:
            logging.error(f"Error Detected: {req_err}")
            sys.exit(1)
    return all_records

if __name__ == "__main__":
    TARGET_URL = "https://jsonplaceholder.typicode.com/posts"
    extracted_dataset = fetch_paginated_posts(TARGET_URL, limit=15)

    logging.info(f"Total Master Dataset Extracted: {len(extracted_dataset)}")
 
    OUTPUT_FILE = "raw_posts_dataset.json"
    
    try:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(extracted_dataset, f, indent=2, ensure_ascii=False)
        
        if os.path.exists(OUTPUT_FILE):
            file_size_bytes = os.path.getsize(OUTPUT_FILE)
            logging.info(f" Success! Local storage staging complete.")
            logging.info(f" Target File Path: {os.path.abspath(OUTPUT_FILE)}")
            logging.info(f" Final Staged File Size: {file_size_bytes / 1024:.2f} KB")
        else:
            raise FileNotFoundError("Storage verification failed. File missing on disk.")
            
    except (IOError, OSError) as disk_err:
        logging.error(f"❌ Disk Writing Error encountered: {disk_err}")
        sys.exit(1)