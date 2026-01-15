import pandas as pd
import json
import matplotlib.pyplot as plt
import seaborn as sns
import re

# Load Data
INPUT_FILE = "../data/raw_products.json"
OUTPUT_FILE = "../data/cleaned_products.csv"

def clean_price(price_str):
    if not isinstance(price_str, str) or price_str in ["N/A", ""]:
        return None
    # Remove currency symbol and extra text
    clean = re.sub(r"[^\d.]", "", price_str.split('/')[0])
    try:
        return float(clean)
    except ValueError:
        return None

def extract_unit(price_str):
    if not isinstance(price_str, str) or "/" not in price_str:
        return "Unknown"
    return price_str.split('/')[-1].strip()

def process_data():
    with open(INPUT_FILE, "r") as f:
        data = json.load(f)
    
    df = pd.DataFrame(data)
    
    # Cleaning
    df['cleaned_price'] = df['price_raw'].apply(clean_price)
    df['unit'] = df['price_raw'].apply(extract_unit)
    
    # Extract proper location (City)
    # Format appears to be "City - Area" or just "City"
    df['city'] = df['location'].apply(lambda x: x.split('-')[0].strip() if isinstance(x, str) else "Unknown")
    
    # Save cleaned data
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"Cleaned data saved to {OUTPUT_FILE}")
    
    return df

def analyze_data(df):
    print("\n--- Summary Statistics ---")
    print(df.describe())
    
    print("\n--- Top Suppliers ---")
    print(df['supplier_name'].value_counts().head(5))
    
    print("\n--- Price Distribution by Unit ---")
    valid_prices = df.dropna(subset=['cleaned_price'])
    print(valid_prices.groupby('unit')['cleaned_price'].describe())
    
    # Visualizations
    plt.figure(figsize=(10, 6))
    sns.countplot(y=df['city'], order=df['city'].value_counts().iloc[:10].index)
    plt.title("Top 10 Locations for Solar Panels")
    plt.savefig("top_locations.png")
    print("Saved top_locations.png")

    # Price boxplot for common units
    common_units = valid_prices['unit'].value_counts().head(3).index
    filtered_df = valid_prices[valid_prices['unit'].isin(common_units)]
    
    plt.figure(figsize=(10, 6))
    sns.boxplot(x='unit', y='cleaned_price', data=filtered_df)
    plt.title("Price Distribution by Unit")
    plt.savefig("price_distribution.png")
    print("Saved price_distribution.png")

if __name__ == "__main__":
    df = process_data()
    analyze_data(df)
