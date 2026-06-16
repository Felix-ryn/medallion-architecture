"""
=============================================================
VISUALIZATION - Medallion Architecture
=============================================================
Deskripsi : Membuat visualisasi dan analisa data dari Data Mart
            di gold_layer.db menggunakan Matplotlib & Seaborn
Author    : Felix Ryan Agusta
Date      : 2026-06-16
=============================================================
"""

import pandas as pd
import sqlite3
import os
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

# ============================================================
# KONFIGURASI PATH
# ============================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "databases")
GOLD_DB = os.path.join(DB_DIR, "gold_layer.db")
CHARTS_DIR = os.path.join(BASE_DIR, "output", "charts")

# Set Seaborn theme
sns.set_theme(style="whitegrid", palette="muted")

def print_separator(char="=", length=60):
    print(char * length)

def print_header(title):
    print_separator()
    print(f"  {title}")
    print_separator()

def generate_charts():
    print_header("VISUALIZATION - Generating Charts")
    print(f"Waktu mulai : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Source DB   : {GOLD_DB}")
    print(f"Output Dir  : {CHARTS_DIR}")
    print()
    
    if not os.path.exists(GOLD_DB):
        print(f"[ERROR] Database Gold tidak ditemukan: {GOLD_DB}")
        return
        
    os.makedirs(CHARTS_DIR, exist_ok=True)
    conn = sqlite3.connect(GOLD_DB)

    try:
        # 1. Total Sales by Country
        print(">> Generating: Total Sales by Country...")
        df_country = pd.read_sql("SELECT * FROM vw_sales_by_country", conn)
        plt.figure(figsize=(10, 6))
        ax = sns.barplot(data=df_country, x='total_sales', y='country', palette='Blues_r')
        plt.title('Total Sales Revenue by Country', fontsize=14, fontweight='bold')
        plt.xlabel('Total Sales (USD)')
        plt.ylabel('Country')
        
        # Add labels
        for i, p in enumerate(ax.patches):
            width = p.get_width()
            ax.text(width + (df_country['total_sales'].max() * 0.01), p.get_y() + p.get_height()/2., 
                    f'${width:,.0f}', ha="left", va="center")
                    
        plt.tight_layout()
        plt.savefig(os.path.join(CHARTS_DIR, '01_sales_by_country.png'), dpi=300)
        plt.close()
        
        # 2. Total Sales by Category
        print(">> Generating: Total Sales by Category...")
        df_category = pd.read_sql("SELECT category, SUM(total_sales) as total_sales FROM vw_sales_by_category GROUP BY category ORDER BY total_sales DESC", conn)
        plt.figure(figsize=(8, 8))
        plt.pie(df_category['total_sales'], labels=df_category['category'], autopct='%1.1f%%', startangle=140, 
                colors=sns.color_palette('pastel'))
        plt.title('Sales Distribution by Category', fontsize=14, fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(CHARTS_DIR, '02_sales_by_category.png'), dpi=300)
        plt.close()
        
        # 3. Monthly Sales Trend
        print(">> Generating: Monthly Sales Trend...")
        df_month = pd.read_sql("SELECT year, month_name, total_sales FROM vw_sales_by_month", conn)
        
        # Create a proper date label for sorting
        month_order = ['January', 'February', 'March', 'April', 'May', 'June', 
                       'July', 'August', 'September', 'October', 'November', 'December']
        
        df_month['month_name'] = pd.Categorical(df_month['month_name'], categories=month_order, ordered=True)
        df_month = df_month.sort_values(['year', 'month_name'])
        df_month['period'] = df_month['month_name'].astype(str).str[:3] + " " + df_month['year'].astype(str)
        
        plt.figure(figsize=(12, 6))
        sns.lineplot(data=df_month, x='period', y='total_sales', marker='o', linewidth=2.5, color='darkblue')
        plt.title('Monthly Sales Trend', fontsize=14, fontweight='bold')
        plt.xlabel('Period')
        plt.ylabel('Total Sales (USD)')
        plt.xticks(rotation=45)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()
        plt.savefig(os.path.join(CHARTS_DIR, '03_monthly_sales_trend.png'), dpi=300)
        plt.close()
        
        # 4. Top 10 Products
        print(">> Generating: Top 10 Products...")
        df_products = pd.read_sql("SELECT product_name, total_revenue FROM vw_top_products ORDER BY total_revenue DESC", conn)
        plt.figure(figsize=(12, 6))
        ax = sns.barplot(data=df_products, x='total_revenue', y='product_name', palette='viridis')
        plt.title('Top 10 Products by Revenue', fontsize=14, fontweight='bold')
        plt.xlabel('Total Revenue (USD)')
        plt.ylabel('')
        plt.tight_layout()
        plt.savefig(os.path.join(CHARTS_DIR, '04_top_10_products.png'), dpi=300)
        plt.close()
        
        # 5. Customer Segmentation (Sales by Age Group & Gender)
        print(">> Generating: Customer Segmentation...")
        df_seg = pd.read_sql("SELECT age_group, gender, SUM(total_sales) as sum_sales FROM vw_customer_segmentation GROUP BY age_group, gender", conn)
        
        plt.figure(figsize=(10, 6))
        sns.barplot(data=df_seg, x='age_group', y='sum_sales', hue='gender', palette='Set2',
                    order=['Under 30', '30-45', '46-60', 'Over 60'])
        plt.title('Sales Revenue by Customer Age Group & Gender', fontsize=14, fontweight='bold')
        plt.xlabel('Age Group')
        plt.ylabel('Total Sales (USD)')
        plt.legend(title='Gender')
        plt.tight_layout()
        plt.savefig(os.path.join(CHARTS_DIR, '05_customer_segmentation.png'), dpi=300)
        plt.close()
        
        print("\n   [OK] Semua visualisasi berhasil dibuat!")
        print(f"   [INFO] Check folder: {CHARTS_DIR}")
        
    except Exception as e:
        print(f"[ERROR] Gagal membuat visualisasi: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()

    print()
    print_separator()
    print(f"  Visualization SELESAI!")
    print(f"  Waktu selesai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print_separator()

if __name__ == "__main__":
    generate_charts()
