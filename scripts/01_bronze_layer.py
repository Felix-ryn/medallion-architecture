"""
=============================================================
BRONZE LAYER - Medallion Architecture
=============================================================
Deskripsi : Extract data dari CSV source files dan load
            ke database SQLite bronze_layer.db (as-is, tanpa transformasi)
Author    : Felix Ryan Agusta
Date      : 2026-06-16
=============================================================
"""

import pandas as pd
import sqlite3
import os
import sys
from datetime import datetime

# ============================================================
# KONFIGURASI PATH
# ============================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_SOURCE_DIR = os.path.join(BASE_DIR, "data source")
DB_DIR = os.path.join(BASE_DIR, "databases")
DB_PATH = os.path.join(DB_DIR, "bronze_layer.db")

# Definisi source files
SOURCE_FILES = {
    "crm_cust_info": os.path.join(DATA_SOURCE_DIR, "source_crm", "cust_info.csv"),
    "crm_prd_info": os.path.join(DATA_SOURCE_DIR, "source_crm", "prd_info.csv"),
    "crm_sales_details": os.path.join(DATA_SOURCE_DIR, "source_crm", "sales_details.csv"),
    "erp_cust_az12": os.path.join(DATA_SOURCE_DIR, "source_erp", "CUST_AZ12.csv"),
    "erp_loc_a101": os.path.join(DATA_SOURCE_DIR, "source_erp", "LOC_A101.csv"),
    "erp_px_cat_g1v2": os.path.join(DATA_SOURCE_DIR, "source_erp", "PX_CAT_G1V2.csv"),
}


def print_separator(char="=", length=60):
    print(char * length)


def print_header(title):
    print_separator()
    print(f"  {title}")
    print_separator()


def extract_and_load():
    """Extract semua CSV dan load ke bronze_layer.db"""
    
    print_header("BRONZE LAYER - Extract & Load")
    print(f"Waktu mulai : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Database    : {DB_PATH}")
    print()

    # Pastikan folder database ada
    os.makedirs(DB_DIR, exist_ok=True)

    # Hapus database lama jika ada (fresh load)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("[INFO] Database lama dihapus, membuat baru...")
    
    # Koneksi ke database
    conn = sqlite3.connect(DB_PATH)
    
    summary = []
    
    for table_name, file_path in SOURCE_FILES.items():
        print_separator("-")
        print(f">> Processing: {table_name}")
        print(f"   Source: {os.path.basename(file_path)}")
        
        # Cek file ada
        if not os.path.exists(file_path):
            print(f"   [ERROR] File tidak ditemukan: {file_path}")
            continue
        
        # Step 1: Read CSV
        df = pd.read_csv(file_path)
        row_count = len(df)
        col_count = len(df.columns)
        print(f"   [EXTRACT] Berhasil baca {row_count:,} baris, {col_count} kolom")
        print(f"   Kolom: {list(df.columns)}")
        
        # Step 2: Load ke SQLite (as-is, tanpa transformasi)
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        print(f"   [LOAD] Berhasil load ke tabel '{table_name}'")
        
        # Step 3: Verifikasi dengan query count
        cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
        db_count = cursor.fetchone()[0]
        print(f"   [VERIFY] Record di DB: {db_count:,}")
        
        # Status check
        status = "[OK]" if db_count == row_count else "[MISMATCH]"
        print(f"   Status: {status}")
        
        summary.append({
            "table": table_name,
            "source_file": os.path.basename(file_path),
            "csv_rows": row_count,
            "db_rows": db_count,
            "columns": col_count,
            "status": status
        })
    
    # ============================================================
    # RINGKASAN
    # ============================================================
    print()
    print_header("RINGKASAN BRONZE LAYER")
    print(f"{'Tabel':<25} {'Source File':<25} {'CSV Rows':>10} {'DB Rows':>10} {'Status':>10}")
    print("-" * 85)
    
    total_rows = 0
    for s in summary:
        print(f"{s['table']:<25} {s['source_file']:<25} {s['csv_rows']:>10,} {s['db_rows']:>10,} {s['status']:>10}")
        total_rows += s['db_rows']
    
    print("-" * 85)
    print(f"{'TOTAL':<25} {'':<25} {total_rows:>10,}")
    print()
    
    # ============================================================
    # SAMPLE DATA - Tampilkan 5 baris pertama dari setiap tabel
    # ============================================================
    print_header("SAMPLE DATA (5 baris pertama)")
    
    for table_name in SOURCE_FILES.keys():
        print(f"\n>> Tabel: {table_name}")
        df_sample = pd.read_sql(f"SELECT * FROM {table_name} LIMIT 5", conn)
        print(df_sample.to_string(index=False))
        print()
    
    # ============================================================
    # INFO TABEL DI DATABASE
    # ============================================================
    print_header("DAFTAR TABEL DI DATABASE")
    
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = cursor.fetchall()
    for i, (table,) in enumerate(tables, 1):
        cursor2 = conn.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor2.fetchone()[0]
        print(f"  {i}. {table} ({count:,} records)")
    
    conn.close()
    
    print()
    print_separator()
    print(f"  Bronze Layer SELESAI!")
    print(f"  Database: {DB_PATH}")
    print(f"  Waktu selesai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print_separator()


if __name__ == "__main__":
    extract_and_load()
