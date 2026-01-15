import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import re

DB_FILE = "../data/products.db"

def get_data():
    conn = sqlite3.connect(DB_FILE)
    
    # query to join products, suppliers, and specs
    query = """
    SELECT 
        p.name as product_name, p.price_raw, p.unit, p.description,
        s.name as supplier_name, s.rating, s.year_established, s.location,
        sp.key as spec_key, sp.value as spec_value
    FROM products p
    JOIN suppliers s ON p.supplier_id = s.id
    LEFT JOIN specifications sp ON p.id = sp.product_id
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def clean_price(price_str):
    if not isinstance(price_str, str) or price_str in ["N/A", ""]:
        return None
    clean = re.sub(r"[^\d.]", "", price_str.split('/')[0])
    try:
        return float(clean)
    except ValueError:
        return None

def extract_wattage(row):
    # Try to find wattage in specs first
    if row['spec_key'] == 'Power': # Example key, might vary
         clean = re.sub(r"[^\d]", "", row['spec_value'])
         if clean: return float(clean)
    
    # Fallback to name/description regex
    text = f"{row['product_name']} {row['description']}"
    match = re.search(r"(\d+)\s*[Ww]att", text, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return None

def analyze():
    df = get_data()
    print(f"Total Rows (Joined): {len(df)}")
    
    # 1. Pivot specs to columns (if needed) or just analyze raw
    # Let's focus on Price Efficiency Analysis
    unique_products = df.drop_duplicates(subset=['product_name', 'supplier_name'])
    unique_products['cleaned_price'] = unique_products['price_raw'].apply(clean_price)
    
    # Extract Wattage for efficiency calculation
    # Since specs are joined, we might have duplicate rows per product.
    # We will try to extract wattage from the 'Power' spec if available for that product
    
    # Simplified approach: Regex on Product Name for now as spec keys vary wildly
    unique_products['wattage'] = unique_products['product_name'].apply(
        lambda x: float(re.search(r"(\d+)\s*[Ww]", x).group(1)) if re.search(r"(\d+)\s*[Ww]", x) else None
    )
    
    # Calculate Price per Watt (only for per-piece or per-watt prices that make sense)
    # Filter for 'Piece' unit to calculate Price/Watt = Price / Wattage
    df_eff = unique_products[unique_products['unit'].str.contains('Piece', case=False, na=False)].copy()
    df_eff['price_per_watt'] = df_eff['cleaned_price'] / df_eff['wattage']
    
    # Filter reasonable values (e.g., < 100 INR/Watt)
    df_eff = df_eff[df_eff['price_per_watt'] < 100]
    
    print("\n--- Price Efficiency (INR/Watt) ---")
    print(df_eff['price_per_watt'].describe())

    # 2. Supplier Reliability Analysis
    # Clean Year Established
    def clean_year(y):
        try:
            return int(y)
        except:
            return None
    unique_products['est_year'] = unique_products['year_established'].apply(clean_year)
    unique_products['age'] = 2024 - unique_products['est_year']
    
    print("\n--- Supplier Age vs Rating ---")
    print(unique_products[['supplier_name', 'age', 'rating']].head(10))

    # Visualization: Price Efficiency vs Supplier Age
    plt.figure(figsize=(10, 6))
    sns.scatterplot(data=df_eff, x='wattage', y='cleaned_price', hue='location')
    plt.title("Price vs Wattage by Location")
    plt.xlabel("Wattage (W)")
    plt.ylabel("Price (INR)")
    plt.savefig("advanced_price_wattage.png")
    print("Saved advanced_price_wattage.png")

    # Keyword extraction (Simple)
    text_corpus = " ".join(unique_products['description'].fillna(""))
    print("\n--- Top Keywords in Descriptions ---")
    from collections import Counter
    words = re.findall(r"\w+", text_corpus.lower())
    common = Counter(words).most_common(10)
    print(common)

if __name__ == "__main__":
    analyze()
