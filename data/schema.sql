CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE,
    location TEXT,
    year_established TEXT,
    nature_of_business TEXT,
    legal_status TEXT,
    gst_number TEXT,
    rating REAL,
    review_count INTEGER
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    url TEXT UNIQUE,
    price_raw TEXT,
    unit TEXT,
    supplier_id INTEGER,
    description TEXT,
    FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
);

CREATE TABLE IF NOT EXISTS specifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER,
    key TEXT,
    value TEXT,
    FOREIGN KEY(product_id) REFERENCES products(id),
    UNIQUE(product_id, key)
);
