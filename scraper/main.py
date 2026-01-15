import asyncio
import json
import logging
import re
import sqlite3
from playwright.async_api import async_playwright
from utils import setup_logger, get_random_user_agent

# Initialize Logger
logger = setup_logger()

# Constants
BASE_URL = "https://dir.indiamart.com/search.mp?ss=solar+panels"
DB_FILE = "../data/products.db"
TARGET_COUNT = 40  # Keep it manageable for deep scraping

async def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # Schema is already applied via schema.sql, but we can ensure it here if needed
    return conn

async def save_to_db(conn, product_data, specs, company_data):
    cursor = conn.cursor()
    
    # 1. Insert/Get Supplier
    cursor.execute("SELECT id FROM suppliers WHERE name = ?", (product_data.get('supplier_name'),))
    res = cursor.fetchone()
    if res:
        supplier_id = res[0]
    else:
        cursor.execute("""
            INSERT INTO suppliers (name, location, year_established, nature_of_business, legal_status)
            VALUES (?, ?, ?, ?, ?)
        """, (
            product_data.get('supplier_name'),
            product_data.get('location'),
            company_data.get('Year of Establishment'),
            company_data.get('Nature of Business'),
            company_data.get('Legal Status of Firm')
        ))
        supplier_id = cursor.lastrowid

    # 2. Insert Product
    cursor.execute("""
        INSERT INTO products (name, url, price_raw, unit, supplier_id, description)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        product_data.get('name'),
        product_data.get('url'),
        product_data.get('price_raw'),
        product_data.get('unit'),
        supplier_id,
        product_data.get('description')
    ))
    product_id = cursor.lastrowid
    
    # 3. Insert Specs
    for key, value in specs.items():
        try:
            cursor.execute("INSERT OR IGNORE INTO specifications (product_id, key, value) VALUES (?, ?, ?)", 
                           (product_id, key, value))
        except Exception:
            pass
            
    conn.commit()

async def scrape_details(context, url):
    if not url:
        return {}, {}
    
    page = await context.new_page()
    specs = {}
    company_data = {}
    description = ""
    
    try:
        # Block resources to speed up
        await page.route("**/*", lambda route: route.abort() 
                         if route.request.resource_type in ["image", "media", "font"] 
                         else route.continue_())
        
        await page.goto(url, timeout=30000)
        
        # 1. Specs Table
        rows = await page.locator(".tabel-Details table tr").all()
        for row in rows:
            key_el = row.locator("td.tdwdt1")
            val_el = row.locator("td.tdwdt2")
            if await key_el.count() > 0 and await val_el.count() > 0:
                key = (await key_el.inner_text()).strip()
                val = (await val_el.inner_text()).strip()
                specs[key] = val
        
        # 2. Description
        desc_el = page.locator("#spec-box, .pro-descN").first
        if await desc_el.is_visible():
            description = (await desc_el.inner_text()).strip()

        # 3. Company Info (Need to click tab usually, but sometimes present in side/bottom)
        # For efficiency, we might skip the click if basic info is available, 
        # but let's try the click if the tab exists
        # tab = page.locator("#cmpDtl")
        # if await tab.is_visible():
        #    await tab.click()
        #    await page.wait_for_timeout(1000)
        #    # simple extraction of visible text in company grid
        #    # implementing robust key-value extraction for company is complex dynamically
        #    pass 

    except Exception as e:
        logger.error(f"Error scraping details {url}: {e}")
    finally:
        await page.close()
        
    return specs, company_data, description

async def main():
    logger.info("Starting Async Deep Scraper...")
    conn = await init_db()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True) # Headless for speed
        context = await browser.new_context(user_agent=get_random_user_agent())
        
        # Phase 1: Search Listing
        page = await context.new_page()
        await page.goto(BASE_URL)
        
        products_scraped = 0
        page_num = 1
        
        while products_scraped < TARGET_COUNT:
            cards = await page.locator(".cardPadding, li.m-item").all()
            logger.info(f"Processing {len(cards)} cards on page {page_num}...")
            
            for card in cards:
                if products_scraped >= TARGET_COUNT:
                    break
                
                try:
                    # Basic extraction
                    title_el = card.locator("a.cardlinks").first
                    if await title_el.count() == 0: continue
                    name = (await title_el.inner_text()).strip()
                    url = await title_el.get_attribute("href")
                    
                    price_el = card.locator(".price, span.price").first
                    price_raw = (await price_el.inner_text()).strip() if await price_el.count() > 0 else "N/A"
                    unit = price_raw.split('/')[-1] if '/' in price_raw else "Unknown"
                    
                    supplier_el = card.locator("a.cardlinks.elps").first
                    supplier_name = (await supplier_el.inner_text()).strip() if await supplier_el.count() > 0 else "N/A"
                    
                    loc_el = card.locator(".to-txt-gn, .loc").first
                    location = (await loc_el.inner_text()).strip() if await loc_el.count() > 0 else "N/A"
                    
                    product_data = {
                        "name": name, "url": url, "price_raw": price_raw,
                        "unit": unit, "supplier_name": supplier_name, "location": location
                    }
                    
                    # Phase 2: Deep Dive
                    logger.info(f"Deep scraping: {name[:20]}...")
                    specs, company_data, desc = await scrape_details(context, url)
                    product_data["description"] = desc
                    
                    # Save to DB
                    await save_to_db(conn, product_data, specs, company_data)
                    products_scraped += 1
                    
                except Exception as e:
                    logger.error(f"Item error: {e}")
                    
            # Next Page
            next_btn = page.locator(".showMoreBtn").or_(page.locator("a.nxt")).or_(page.get_by_text("Next Page")).first
            if await next_btn.is_visible():
                await next_btn.click()
                await page.wait_for_timeout(3000)
                page_num += 1
            else:
                break
                
        await browser.close()
    conn.close()
    logger.info("Done.")

if __name__ == "__main__":
    asyncio.run(main())
