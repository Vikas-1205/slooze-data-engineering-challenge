import json
import random
import time
from playwright.sync_api import sync_playwright
from utils import setup_logger, get_random_delay, get_random_user_agent

# Initialize Logger
logger = setup_logger()

# Constants
BASE_URL = "https://dir.indiamart.com/search.mp?ss=solar+panels"
OUTPUT_FILE = "../data/raw_products.json"
TARGET_COUNT = 60  # Aim for a bit more than 50 to allow for duplicates/errors

def scrape_indiamart():
    logger.info("Starting IndiaMART Scraper...")
    
    with sync_playwright() as p:
        # Launch Browser (Headless=False is safer for detection, but usually servers run headless)
        # We will try headless=True first, but maybe with some args to avoid detection
        browser = p.chromium.launch(headless=False, args=["--start-maximized"])
        context = browser.new_context(
            user_agent=get_random_user_agent(),
            viewport={"width": 1366, "height": 768}
        )
        page = context.new_page()

        # Navigate
        logger.info(f"Navigating to {BASE_URL}")
        page.goto(BASE_URL, timeout=60000)
        page.wait_for_timeout(3000) # Initial load wait

        products = []
        page_num = 1
        
        while len(products) < TARGET_COUNT:
            logger.info(f"Scraping Page {page_num}...")
            
            # Scroll to load lazy content
            for _ in range(5):
                page.mouse.wheel(0, 500)
                page.wait_for_timeout(500)
            
            # Get all product cards
            # Selectors identified: .cardPadding or .m-item
            cards = page.locator(".cardPadding, li.m-item").all()
            logger.info(f"Found {len(cards)} cards on this page.")

            for card in cards:
                if len(products) >= TARGET_COUNT:
                    break
                
                try:
                    product_data = {}
                    
                    # 1. Product Name
                    title_el = card.locator("a.cardlinks").first
                    if title_el.count() > 0:
                        product_data["name"] = title_el.inner_text().strip()
                        product_data["url"] = title_el.get_attribute("href")
                    else:
                        continue # Skip if no title
                    
                    # 2. Price
                    price_el = card.locator(".price, span.price").first
                    product_data["price_raw"] = price_el.inner_text().strip() if price_el.count() > 0 else "N/A"
                    
                    # 3. Supplier Name
                    # Usually found in a.cardlinks.elps OR just checking the second cardlink if detailed selectors fail
                    supplier_el = card.locator("a.cardlinks.elps").first
                    if supplier_el.count() == 0:
                         # Fallback: Sometimes supplier is just another link below content
                         supplier_el = card.locator(".lcname, .fnt_1").first
                    
                    product_data["supplier_name"] = supplier_el.inner_text().strip() if supplier_el.count() > 0 else "N/A"

                    # 4. Location
                    # Selector: .to-txt-gn
                    loc_el = card.locator(".to-txt-gn, .loc").first
                    product_data["location"] = loc_el.inner_text().strip() if loc_el.count() > 0 else "N/A"
                    
                    products.append(product_data)
                    # print(f"Scraped: {product_data['name'][:30]}...")

                except Exception as e:
                    logger.error(f"Error extracting card: {e}")
                    continue
            
            logger.info(f"Total products collected: {len(products)}")
            
            if len(products) >= TARGET_COUNT:
                break
                
            # Pagination
            # Look for 'Next' button or 'Show More'
            try:
                # Common next button selectors
                # Using .or_() to combine different selector strategies
                next_btn = page.locator(".showMoreBtn").or_(page.locator("a.nxt")).or_(page.get_by_text("Next Page")).first
                if next_btn.is_visible():
                    logger.info("Clicking Next/Show More...")
                    next_btn.click()
                    page.wait_for_timeout(get_random_delay(3, 6))
                    page_num += 1
                else:
                    logger.warning("No Next button found. Initializing infinite scroll or stopping.")
                    # Try pure scroll if it's infinite scroll
                    prev_height = page.evaluate("document.body.scrollHeight")
                    page.mouse.wheel(0, 3000)
                    page.wait_for_timeout(3000)
                    new_height = page.evaluate("document.body.scrollHeight")
                    if new_height == prev_height:
                         logger.info("Reached end of results.")
                         break
            except Exception as e:
                logger.error(f"Pagination error: {e}")
                break

        # Save Data
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(products, f, indent=4, ensure_ascii=False)
        
        logger.info(f"Scraping completed. {len(products)} items saved to {OUTPUT_FILE}")
        browser.close()

if __name__ == "__main__":
    scrape_indiamart()
