"""
=============================================================
SILVER LAYER - Medallion Architecture
=============================================================
Deskripsi : Membersihkan, menstandardisasi, dan menggabungkan 
            data dari Bronze Layer, lalu disimpan ke silver_layer.db
Author    : Felix Ryan Agusta
Date      : 2026-06-16
=============================================================
"""

import pandas as pd
import sqlite3
import os
import numpy as np
from datetime import datetime

# ============================================================
# KONFIGURASI PATH
# ============================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "databases")
BRONZE_DB = os.path.join(DB_DIR, "bronze_layer.db")
SILVER_DB = os.path.join(DB_DIR, "silver_layer.db")

def print_separator(char="=", length=60):
    print(char * length)

def print_header(title):
    print_separator()
    print(f"  {title}")
    print_separator()

def clean_customers(conn_bronze):
    print(">> Cleaning Customers (CRM + ERP)...")
    
    # 1. Load Data
    crm_cust = pd.read_sql("SELECT * FROM crm_cust_info", conn_bronze)
    erp_cust = pd.read_sql("SELECT * FROM erp_cust_az12", conn_bronze)
    erp_loc = pd.read_sql("SELECT * FROM erp_loc_a101", conn_bronze)
    
    # 2. Trim whitespace
    crm_cust['cst_firstname'] = crm_cust['cst_firstname'].str.strip()
    crm_cust['cst_lastname'] = crm_cust['cst_lastname'].str.strip()
    
    # 3. Standardize Customer Key untuk Join
    # ERP CUST: "NASAW00011000" -> "AW00011000"
    erp_cust['cst_key'] = erp_cust['CID'].str.replace('NASA', '', regex=False)
    # ERP LOC: "AW-00011000" -> "AW00011000"
    erp_loc['cst_key'] = erp_loc['CID'].str.replace('-', '', regex=False)
    
    # 4. Join Data
    df_cust = pd.merge(crm_cust, erp_cust[['cst_key', 'BDATE', 'GEN']], on='cst_key', how='left')
    df_cust = pd.merge(df_cust, erp_loc[['cst_key', 'CNTRY']], on='cst_key', how='left')
    
    # 5. Clean Gender
    # Gabungkan dari CRM dan ERP
    df_cust['cst_gndr'] = df_cust['cst_gndr'].str.strip()
    df_cust['GEN'] = df_cust['GEN'].str.strip()
    
    # Jika CRM kosong, ambil dari ERP
    df_cust['cst_gndr'] = df_cust['cst_gndr'].fillna(df_cust['GEN'])
    
    # Mapping
    gender_map = {'M': 'Male', 'F': 'Female', 'Male': 'Male', 'Female': 'Female'}
    df_cust['cst_gndr'] = df_cust['cst_gndr'].map(gender_map)
    
    # 6. Clean Marital Status
    df_cust['cst_marital_status'] = df_cust['cst_marital_status'].str.strip()
    marital_map = {'M': 'Married', 'S': 'Single'}
    df_cust['cst_marital_status'] = df_cust['cst_marital_status'].map(marital_map)
    
    # 7. Clean Birthdate (Filter Anomaly)
    df_cust['BDATE'] = pd.to_datetime(df_cust['BDATE'], errors='coerce')
    # Anomaly: Tahun > 2025
    df_cust.loc[df_cust['BDATE'].dt.year > 2025, 'BDATE'] = pd.NaT
    
    # 8. Clean Country
    country_map = {'DE': 'Germany', 'US': 'United States'}
    df_cust['CNTRY'] = df_cust['CNTRY'].replace(country_map)
    
    # 9. Deduplicate
    df_cust = df_cust.drop_duplicates(subset=['cst_id'])
    
    # 10. Select & Rename Columns
    df_cust = df_cust[['cst_id', 'cst_key', 'cst_firstname', 'cst_lastname', 
                       'cst_marital_status', 'cst_gndr', 'cst_create_date', 'BDATE', 'CNTRY']]
    df_cust.columns = ['customer_id', 'customer_key', 'first_name', 'last_name', 
                       'marital_status', 'gender', 'create_date', 'birthdate', 'country']
                       
    print(f"   [OK] Customer rows: {len(df_cust):,}")
    return df_cust


def clean_products(conn_bronze):
    print(">> Cleaning Products (CRM + ERP)...")
    
    # 1. Load Data
    crm_prd = pd.read_sql("SELECT * FROM crm_prd_info", conn_bronze)
    erp_cat = pd.read_sql("SELECT * FROM erp_px_cat_g1v2", conn_bronze)
    
    # 2. Trim whitespace
    crm_prd['prd_line'] = crm_prd['prd_line'].str.strip()
    crm_prd['prd_nm'] = crm_prd['prd_nm'].str.strip()
    
    # 3. Extract Category Key
    # prd_key format: "CO-RF-FR-R92B-58" -> Extract "CO-RF" -> Replace "-" with "_" -> "CO_RF"
    crm_prd['cat_key'] = crm_prd['prd_key'].str[:5].str.replace('-', '_')
    
    # 4. Create matching key for Sales
    # Sales sls_prd_key is typically the suffix after category & subcategory (e.g., "BK-R93R-62")
    # For a prd_key like "BI-RB-BK-R93R-62", the sales key is "BK-R93R-62"
    # We will strip the first 6 characters ("XX-XX-") to match with sales
    crm_prd['sales_match_key'] = crm_prd['prd_key'].str[6:]
    
    # 5. Join Category
    df_prd = pd.merge(crm_prd, erp_cat, left_on='cat_key', right_on='ID', how='left')
    
    # 6. Map Product Line
    line_map = {'R': 'Road', 'M': 'Mountain', 'S': 'Other Sale', 'T': 'Touring'}
    df_prd['prd_line'] = df_prd['prd_line'].map(line_map).fillna(df_prd['prd_line'])
    
    # 7. Handle NULL Cost (Fill with Median)
    median_cost = df_prd['prd_cost'].median()
    df_prd['prd_cost'] = df_prd['prd_cost'].fillna(median_cost)
    
    # 8. Fix Date Anomaly (end_dt < start_dt)
    df_prd['prd_start_dt'] = pd.to_datetime(df_prd['prd_start_dt'], errors='coerce')
    df_prd['prd_end_dt'] = pd.to_datetime(df_prd['prd_end_dt'], errors='coerce')
    
    mask_anomaly = df_prd['prd_end_dt'] < df_prd['prd_start_dt']
    df_prd.loc[mask_anomaly, 'prd_end_dt'] = pd.NaT
    
    # 9. Select & Rename Columns
    df_prd = df_prd[['prd_id', 'prd_key', 'sales_match_key', 'prd_nm', 'CAT', 'SUBCAT', 
                     'prd_line', 'prd_cost', 'MAINTENANCE', 'prd_start_dt', 'prd_end_dt']]
    df_prd.columns = ['product_id', 'product_key', 'sales_match_key', 'product_name', 'category', 'subcategory', 
                      'product_line', 'product_cost', 'maintenance', 'start_date', 'end_date']
                      
    print(f"   [OK] Product rows: {len(df_prd):,}")
    return df_prd


def clean_sales(conn_bronze, df_cust, df_prd):
    print(">> Cleaning Sales Details (CRM)...")
    
    # 1. Load Data
    df_sales = pd.read_sql("SELECT * FROM crm_sales_details", conn_bronze)
    
    # 2. Convert Integer Date to Date String (YYYYMMDD -> YYYY-MM-DD)
    def parse_int_date(date_series):
        # Convert to string, then parse to datetime
        return pd.to_datetime(date_series.astype(str), format='%Y%m%d', errors='coerce')
        
    df_sales['sls_order_dt'] = parse_int_date(df_sales['sls_order_dt'])
    df_sales['sls_ship_dt'] = parse_int_date(df_sales['sls_ship_dt'])
    df_sales['sls_due_dt'] = parse_int_date(df_sales['sls_due_dt'])
    
    # 3. Handle NULL/Negative Sales
    mask_invalid_sales = df_sales['sls_sales'].isna() | (df_sales['sls_sales'] <= 0)
    df_sales.loc[mask_invalid_sales, 'sls_sales'] = df_sales['sls_quantity'] * df_sales['sls_price']
    
    # 4. Foreign Key Validation (Only keep sales with valid customer)
    valid_customers = set(df_cust['customer_id'])
    rows_before = len(df_sales)
    df_sales = df_sales[df_sales['sls_cust_id'].isin(valid_customers)]
    
    # Valid product check (using sales_match_key)
    valid_products = set(df_prd['sales_match_key'])
    df_sales = df_sales[df_sales['sls_prd_key'].isin(valid_products)]
    
    rows_after = len(df_sales)
    print(f"   [INFO] FK Validation: Kept {rows_after:,} / {rows_before:,} rows")
    
    # 5. Deduplicate
    df_sales = df_sales.drop_duplicates(subset=['sls_ord_num', 'sls_prd_key'])
    
    # 6. Select & Rename Columns
    df_sales = df_sales[['sls_ord_num', 'sls_prd_key', 'sls_cust_id', 'sls_order_dt', 
                         'sls_ship_dt', 'sls_due_dt', 'sls_sales', 'sls_quantity', 'sls_price']]
    df_sales.columns = ['order_number', 'product_match_key', 'customer_id', 'order_date', 
                        'ship_date', 'due_date', 'sales_amount', 'quantity', 'unit_price']
                        
    # Convert dates back to string for SQLite
    for col in ['order_date', 'ship_date', 'due_date']:
        df_sales[col] = df_sales[col].dt.strftime('%Y-%m-%d')
        
    print(f"   [OK] Sales rows: {len(df_sales):,}")
    return df_sales


def process_silver_layer():
    print_header("SILVER LAYER - Cleaning & Standardize")
    print(f"Waktu mulai : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Source DB   : {BRONZE_DB}")
    print(f"Target DB   : {SILVER_DB}")
    print()
    
    if not os.path.exists(BRONZE_DB):
        print(f"[ERROR] Database Bronze tidak ditemukan: {BRONZE_DB}")
        print("Jalankan 01_bronze_layer.py terlebih dahulu.")
        sys.exit(1)
        
    # Hapus database silver lama jika ada
    if os.path.exists(SILVER_DB):
        os.remove(SILVER_DB)
        
    # Koneksi
    conn_bronze = sqlite3.connect(BRONZE_DB)
    conn_silver = sqlite3.connect(SILVER_DB)
    
    try:
        # Proses cleaning
        df_cust = clean_customers(conn_bronze)
        df_prd = clean_products(conn_bronze)
        df_sales = clean_sales(conn_bronze, df_cust, df_prd)
        
        # Load ke SQLite (silver_layer.db)
        print_separator("-")
        print(">> Loading to Silver Database...")
        
        df_cust.to_sql('silver_customers', conn_silver, if_exists='replace', index=False)
        df_prd.to_sql('silver_products', conn_silver, if_exists='replace', index=False)
        df_sales.to_sql('silver_sales', conn_silver, if_exists='replace', index=False)
        
        print("   [OK] silver_customers")
        print("   [OK] silver_products")
        print("   [OK] silver_sales")
        
    except Exception as e:
        print(f"[ERROR] Terjadi kesalahan saat proses cleaning: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        conn_bronze.close()
        conn_silver.close()
        
    print()
    print_separator()
    print(f"  Silver Layer SELESAI!")
    print(f"  Waktu selesai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print_separator()

if __name__ == "__main__":
    process_silver_layer()
