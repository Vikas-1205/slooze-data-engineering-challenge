# Slooze Data Engineering Challenge

This repository contains the solution for the Slooze Data Engineering Challenge. It includes a web scraper for IndiaMART and an Exploratory Data Analysis (EDA) module.

## Project Structure
- `scraper/`: Contains the scraping logic using Playwright.
    - `main.py`: Main executable script.
    - `utils.py`: Helper functions (logging, delays).
- `data/`: Stores the collected data.
    - `raw_products.json`: Raw output from the scraper.
    - `cleaned_products.csv`: Processed data used for analysis.
- `eda/`: Contains analysis scripts.
    - `process_data.py`: Script to clean data and generate visualizations.
- `requirements.txt`: Python dependencies.

## Setup & Usage

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Run Scraper (Part A)**
   ```bash
   cd scraper
   python main.py
   ```
   *Output*: Saves data to `data/raw_products.json`.

3. **Run EDA (Part B)**
   ```bash
   cd eda
   python process_data.py
   ```
   *Output*: Generates `cleaned_products.csv` and visualization images (`top_locations.png`, `price_distribution.png`).

## Results
Please refer to `walkthrough.md` (if available) or the generated images in the `eda/` folder for insights.
