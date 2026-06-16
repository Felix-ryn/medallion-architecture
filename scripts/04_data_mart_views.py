"""
=============================================================
DATA MART & VIEWS - Medallion Architecture
=============================================================
Deskripsi : Membuat SQL Views di gold_layer.db untuk 
            keperluan visualisasi dan analisa (Data Mart)
Author    : Felix Ryan Agusta
Date      : 2026-06-16
=============================================================
"""

import sqlite3
import os
from datetime import datetime

# ============================================================
# KONFIGURASI PATH
# ============================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "databases")
GOLD_DB = os.path.join(DB_DIR, "gold_layer.db")

def print_separator(char="=", length=60):
    print(char * length)

def print_header(title):
    print_separator()
    print(f"  {title}")
    print_separator()

def create_views():
    print_header("DATA MART - Creating Views")
    print(f"Waktu mulai : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Database    : {GOLD_DB}")
    print()

    if not os.path.exists(GOLD_DB):
        print(f"[ERROR] Database Gold tidak ditemukan: {GOLD_DB}")
        return

    conn = sqlite3.connect(GOLD_DB)
    cursor = conn.cursor()

    views = {
        "vw_sales_by_country": """
            CREATE VIEW IF NOT EXISTS vw_sales_by_country AS
            SELECT 
                c.country,
                SUM(f.sales_amount) as total_sales,
                SUM(f.profit) as total_profit,
                SUM(f.quantity) as total_items
            FROM fact_sales f
            JOIN dim_customer c ON f.customer_key = c.customer_key
            GROUP BY c.country
            ORDER BY total_sales DESC;
        """,
        
        "vw_sales_by_category": """
            CREATE VIEW IF NOT EXISTS vw_sales_by_category AS
            SELECT 
                p.category,
                p.subcategory,
                SUM(f.sales_amount) as total_sales,
                SUM(f.profit) as total_profit,
                SUM(f.quantity) as total_items
            FROM fact_sales f
            JOIN dim_product p ON f.product_key = p.product_key
            GROUP BY p.category, p.subcategory
            ORDER BY total_sales DESC;
        """,
        
        "vw_sales_by_month": """
            CREATE VIEW IF NOT EXISTS vw_sales_by_month AS
            SELECT 
                d.year,
                d.month,
                d.month_name,
                SUM(f.sales_amount) as total_sales,
                SUM(f.profit) as total_profit,
                COUNT(DISTINCT f.order_number) as total_orders
            FROM fact_sales f
            JOIN dim_date d ON f.order_date_key = d.date_key
            GROUP BY d.year, d.month, d.month_name
            ORDER BY d.year, d.month;
        """,
        
        "vw_top_customers": """
            CREATE VIEW IF NOT EXISTS vw_top_customers AS
            SELECT 
                c.customer_number,
                c.full_name,
                c.country,
                SUM(f.sales_amount) as total_spent,
                SUM(f.profit) as total_profit,
                COUNT(DISTINCT f.order_number) as total_orders
            FROM fact_sales f
            JOIN dim_customer c ON f.customer_key = c.customer_key
            GROUP BY c.customer_number, c.full_name, c.country
            ORDER BY total_spent DESC
            LIMIT 10;
        """,
        
        "vw_top_products": """
            CREATE VIEW IF NOT EXISTS vw_top_products AS
            SELECT 
                p.product_number,
                p.product_name,
                p.category,
                SUM(f.quantity) as total_sold,
                SUM(f.sales_amount) as total_revenue
            FROM fact_sales f
            JOIN dim_product p ON f.product_key = p.product_key
            GROUP BY p.product_number, p.product_name, p.category
            ORDER BY total_sold DESC
            LIMIT 10;
        """,
        
        "vw_customer_segmentation": """
            CREATE VIEW IF NOT EXISTS vw_customer_segmentation AS
            SELECT 
                c.gender,
                c.marital_status,
                CASE 
                    WHEN c.age < 30 THEN 'Under 30'
                    WHEN c.age BETWEEN 30 AND 45 THEN '30-45'
                    WHEN c.age BETWEEN 46 AND 60 THEN '46-60'
                    ELSE 'Over 60'
                END as age_group,
                COUNT(DISTINCT c.customer_key) as total_customers,
                SUM(f.sales_amount) as total_sales
            FROM dim_customer c
            LEFT JOIN fact_sales f ON c.customer_key = f.customer_key
            GROUP BY c.gender, c.marital_status, age_group
            ORDER BY total_sales DESC;
        """
    }

    try:
        for view_name, query in views.items():
            print(f">> Membuat view: {view_name}")
            cursor.execute(f"DROP VIEW IF EXISTS {view_name}")
            cursor.execute(query)
            
            # Verifikasi
            cursor.execute(f"SELECT COUNT(*) FROM {view_name}")
            count = cursor.fetchone()[0]
            print(f"   [OK] {count:,} records in view")
            
        conn.commit()
        print("\n   Semua views berhasil dibuat!")
        
    except Exception as e:
        print(f"[ERROR] Gagal membuat view: {e}")
    finally:
        conn.close()
        
    print()
    print_separator()
    print(f"  Data Mart SELESAI!")
    print(f"  Waktu selesai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print_separator()

if __name__ == "__main__":
    create_views()
