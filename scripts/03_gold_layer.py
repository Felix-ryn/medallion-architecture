"""
=============================================================
GOLD LAYER - Medallion Architecture (Star Schema)
=============================================================
Deskripsi : Membuat Star Schema (Dimension & Fact tables)
            dari Silver Layer dan menyimpannya di gold_layer.db
Author    : Felix Ryan Agusta
Date      : 2026-06-16
=============================================================
"""

import pandas as pd
import sqlite3
import os
from datetime import datetime

# ============================================================
# KONFIGURASI PATH
# ============================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "databases")
SILVER_DB = os.path.join(DB_DIR, "silver_layer.db")
GOLD_DB = os.path.join(DB_DIR, "gold_layer.db")

def print_separator(char="=", length=60):
    print(char * length)

def print_header(title):
    print_separator()
    print(f"  {title}")
    print_separator()

def create_dim_date(df_sales):
    """Membuat tabel dimensi waktu dari semua tanggal transaksi"""
    print(">> Membangun Dimensi: dim_date")
    
    # Kumpulkan semua tanggal unik
    dates = pd.concat([
        df_sales['order_date'],
        df_sales['ship_date'],
        df_sales['due_date']
    ]).dropna().unique()
    
    df_date = pd.DataFrame({'full_date': dates})
    df_date['full_date'] = pd.to_datetime(df_date['full_date'])
    df_date = df_date.sort_values('full_date').reset_index(drop=True)
    
    # Ekstrak atribut tanggal
    df_date['date_key'] = df_date['full_date'].dt.strftime('%Y%m%d').astype(int) # Smart surrogate key
    df_date['year'] = df_date['full_date'].dt.year
    df_date['quarter'] = df_date['full_date'].dt.quarter
    df_date['month'] = df_date['full_date'].dt.month
    df_date['month_name'] = df_date['full_date'].dt.strftime('%B')
    df_date['day'] = df_date['full_date'].dt.day
    df_date['day_name'] = df_date['full_date'].dt.strftime('%A')
    df_date['week_of_year'] = df_date['full_date'].dt.isocalendar().week
    df_date['is_weekend'] = df_date['full_date'].dt.dayofweek.isin([5, 6]).astype(int)
    
    # Format kembali ke string untuk SQLite
    df_date['full_date'] = df_date['full_date'].dt.strftime('%Y-%m-%d')
    
    # Reorder columns
    df_date = df_date[['date_key', 'full_date', 'year', 'quarter', 'month', 'month_name', 
                       'day', 'day_name', 'week_of_year', 'is_weekend']]
                       
    print(f"   [OK] dim_date: {len(df_date):,} records")
    return df_date

def create_dim_customer(df_cust):
    """Membuat tabel dimensi customer"""
    print(">> Membangun Dimensi: dim_customer")
    
    dim_cust = df_cust.copy()
    
    # Rename natural key to avoid collision
    dim_cust.rename(columns={'customer_key': 'customer_number'}, inplace=True)
    
    # Tambahkan Surrogate Key
    dim_cust.insert(0, 'customer_key', range(1, 1 + len(dim_cust)))
    
    # Generate Full Name
    dim_cust['full_name'] = dim_cust['first_name'] + ' ' + dim_cust['last_name']
    
    # Calculate Age (Diasumsikan tahun saat ini = 2026 atau tahun max dari data)
    dim_cust['birthdate'] = pd.to_datetime(dim_cust['birthdate'], errors='coerce')
    current_year = 2026
    dim_cust['age'] = current_year - dim_cust['birthdate'].dt.year
    
    # Format date ke string
    dim_cust['birthdate'] = dim_cust['birthdate'].dt.strftime('%Y-%m-%d')
    
    # Drop customer_key string asli karena sekarang kita punya surrogate dan ID natural
    # Tapi tetap simpan customer_id sebagai natural key (bisa di rename jika mau)
    
    dim_cust = dim_cust[['customer_key', 'customer_id', 'customer_number', 'first_name', 'last_name', 'full_name',
                         'marital_status', 'gender', 'birthdate', 'age', 'country', 'create_date']]
                         
    print(f"   [OK] dim_customer: {len(dim_cust):,} records")
    return dim_cust

def create_dim_product(df_prd):
    """Membuat tabel dimensi produk"""
    print(">> Membangun Dimensi: dim_product")
    
    dim_prd = df_prd.copy()
    
    # Rename natural key
    dim_prd.rename(columns={'product_key': 'product_number'}, inplace=True)
    
    # Tambahkan Surrogate Key
    dim_prd.insert(0, 'product_key', range(1, 1 + len(dim_prd)))
    
    dim_prd = dim_prd[['product_key', 'product_id', 'product_number', 'sales_match_key', 'product_name', 'category', 'subcategory',
                       'product_line', 'product_cost', 'maintenance', 'start_date', 'end_date']]
                       
    print(f"   [OK] dim_product: {len(dim_prd):,} records")
    return dim_prd

def create_fact_sales(df_sales, dim_cust, dim_prd, dim_date):
    """Membuat tabel fakta sales (FACT) dengan surrogate keys"""
    print(">> Membangun Fakta: fact_sales")
    
    fact_sales = df_sales.copy()
    
    # 1. Join dengan dim_customer untuk mendapat customer_key
    fact_sales = pd.merge(fact_sales, dim_cust[['customer_id', 'customer_key']], 
                          on='customer_id', how='inner')
                          
    # 2. Join dengan dim_product untuk mendapat product_key dan cost
    # Karena source product adalah SCD Type 2 (banyak versi per key), ambil versi terbaru
    dim_prd_unique = dim_prd.sort_values(['sales_match_key', 'start_date'], na_position='first').drop_duplicates(subset=['sales_match_key'], keep='last')
    
    fact_sales = pd.merge(fact_sales, dim_prd_unique[['sales_match_key', 'product_key', 'product_cost']], 
                          left_on='product_match_key', right_on='sales_match_key', how='inner')
                          
    # 3. Join tanggal untuk mendapat date_keys
    date_mapping = dim_date[['full_date', 'date_key']].set_index('full_date')['date_key'].to_dict()
    
    fact_sales['order_date_key'] = fact_sales['order_date'].map(date_mapping).astype('Int64')
    fact_sales['ship_date_key'] = fact_sales['ship_date'].map(date_mapping).astype('Int64')
    fact_sales['due_date_key'] = fact_sales['due_date'].map(date_mapping).astype('Int64')
    
    # 4. Kalkulasi metrik (Cost, Profit)
    fact_sales['total_cost'] = fact_sales['quantity'] * fact_sales['product_cost']
    fact_sales['profit'] = fact_sales['sales_amount'] - fact_sales['total_cost']
    
    # 5. Buat Sales Surrogate Key
    fact_sales = fact_sales.sort_values(['order_date_key', 'order_number']).reset_index(drop=True)
    fact_sales.insert(0, 'sales_key', range(1, 1 + len(fact_sales)))
    
    # 6. Reorder final columns (hanya simpan keys & metrics)
    fact_sales = fact_sales[['sales_key', 'order_number', 'customer_key', 'product_key',
                             'order_date_key', 'ship_date_key', 'due_date_key', 
                             'sales_amount', 'quantity', 'unit_price', 'total_cost', 'profit']]
                             
    print(f"   [OK] fact_sales: {len(fact_sales):,} records")
    return fact_sales


def build_star_schema():
    print_header("GOLD LAYER - Build Star Schema")
    print(f"Waktu mulai : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Source DB   : {SILVER_DB}")
    print(f"Target DB   : {GOLD_DB}")
    print()
    
    if not os.path.exists(SILVER_DB):
        print(f"[ERROR] Database Silver tidak ditemukan: {SILVER_DB}")
        sys.exit(1)
        
    # Hapus database gold lama jika ada
    if os.path.exists(GOLD_DB):
        os.remove(GOLD_DB)
        
    # Koneksi
    conn_silver = sqlite3.connect(SILVER_DB)
    conn_gold = sqlite3.connect(GOLD_DB)
    
    try:
        # Load Silver Tables
        df_cust = pd.read_sql("SELECT * FROM silver_customers", conn_silver)
        df_prd = pd.read_sql("SELECT * FROM silver_products", conn_silver)
        df_sales = pd.read_sql("SELECT * FROM silver_sales", conn_silver)
        
        # Build Dimensions
        dim_date = create_dim_date(df_sales)
        dim_cust = create_dim_customer(df_cust)
        dim_prd = create_dim_product(df_prd)
        
        # Build Facts
        fact_sales = create_fact_sales(df_sales, dim_cust, dim_prd, dim_date)
        
        # Load to SQLite (Gold)
        print_separator("-")
        print(">> Loading to Gold Database...")
        
        dim_date.to_sql('dim_date', conn_gold, if_exists='replace', index=False)
        dim_cust.to_sql('dim_customer', conn_gold, if_exists='replace', index=False)
        dim_prd.to_sql('dim_product', conn_gold, if_exists='replace', index=False)
        fact_sales.to_sql('fact_sales', conn_gold, if_exists='replace', index=False)
        
        print("   [OK] dim_date")
        print("   [OK] dim_customer")
        print("   [OK] dim_product")
        print("   [OK] fact_sales")
        
    except Exception as e:
        print(f"[ERROR] Terjadi kesalahan saat build star schema: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        conn_silver.close()
        conn_gold.close()
        
    print()
    print_separator()
    print(f"  Gold Layer SELESAI!")
    print(f"  Waktu selesai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print_separator()

if __name__ == "__main__":
    build_star_schema()
