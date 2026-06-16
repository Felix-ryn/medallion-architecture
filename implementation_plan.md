# Data Warehouse Medallion Architecture - Implementation Plan

Membangun Data Warehouse dari data source CRM & ERP menggunakan **Medallion Architecture** (Bronze → Silver → Gold) dengan Python dan SQLite.

## Ringkasan Data Source

| Source | File | Records | Deskripsi |
|--------|------|---------|-----------|
| CRM | `cust_info.csv` | ~18.494 | Info customer (ID, nama, status, gender, create date) |
| CRM | `prd_info.csv` | 398 | Info produk (ID, key, nama, cost, line, start/end date) |
| CRM | `sales_details.csv` | ~60.399 | Detail penjualan (order, produk, customer, tanggal, harga) |
| ERP | `CUST_AZ12.csv` | ~18.484 | Customer birthdate & gender dari ERP |
| ERP | `LOC_A101.csv` | ~18.485 | Lokasi/negara customer dari ERP |
| ERP | `PX_CAT_G1V2.csv` | 37 | Kategori & subkategori produk |

## Data Quality Issues (Ditemukan saat Eksplorasi)

> [!WARNING]
> Berikut masalah kualitas data yang ditemukan dan harus ditangani di Silver Layer:

| Issue | File | Detail |
|-------|------|--------|
| Leading/trailing spaces | `cust_info.csv` | Nama depan/belakang ada spasi: `" Jon"`, `"Yang "`, `"  Lauren"` |
| Missing gender | `cust_info.csv` | Baris 162+ banyak kolom `cst_gndr` kosong |
| Inconsistent gender format | `CUST_AZ12.csv` | Mix antara `Male`/`Female`, `M`/`F`, `M `/`F `, dan spasi |
| Leading spaces di prd_line | `prd_info.csv` | Nilai `prd_line` ada spasi: `"R "`, `"S "`, `"M "` |
| NULL/empty prd_cost | `prd_info.csv` | Beberapa produk tidak punya cost (baris 2, 3) |
| Tanggal format YYYYMMDD | `sales_details.csv` | `sls_order_dt` format integer `20101229`, perlu convert ke DATE |
| Customer key prefix berbeda | Semua | CRM: `AW00011000`, ERP_AZ12: `NASAW00011000`, ERP_LOC: `AW-00011000` |
| Future birthdate | `CUST_AZ12.csv` | Ada BDATE tahun 2050, 2042, 2038 (anomaly) |
| prd_end_dt < prd_start_dt | `prd_info.csv` | Beberapa produk punya end date sebelum start date |
| Duplikat prd_key | `prd_info.csv` | Produk sama muncul berkali-kali (versi historis) |

---

## ERD (Entity Relationship Diagram) - Source Data

```mermaid
erDiagram
    CRM_CUST_INFO {
        int cst_id PK
        string cst_key
        string cst_firstname
        string cst_lastname
        string cst_marital_status
        string cst_gndr
        date cst_create_date
    }
    
    CRM_PRD_INFO {
        int prd_id PK
        string prd_key
        string prd_nm
        float prd_cost
        string prd_line
        date prd_start_dt
        date prd_end_dt
    }
    
    CRM_SALES_DETAILS {
        string sls_ord_num PK
        string sls_prd_key FK
        int sls_cust_id FK
        int sls_order_dt
        int sls_ship_dt
        int sls_due_dt
        float sls_sales
        int sls_quantity
        float sls_price
    }
    
    ERP_CUST_AZ12 {
        string CID PK
        date BDATE
        string GEN
    }
    
    ERP_LOC_A101 {
        string CID PK
        string CNTRY
    }
    
    ERP_PX_CAT_G1V2 {
        string ID PK
        string CAT
        string SUBCAT
        string MAINTENANCE
    }

    CRM_SALES_DETAILS }|--|| CRM_CUST_INFO : "sls_cust_id → cst_id"
    CRM_SALES_DETAILS }|--|| CRM_PRD_INFO : "sls_prd_key ~ prd_key"
    ERP_CUST_AZ12 ||--|| CRM_CUST_INFO : "CID(extract) → cst_key"
    ERP_LOC_A101 ||--|| CRM_CUST_INFO : "CID(extract) → cst_key"
    ERP_PX_CAT_G1V2 ||--|| CRM_PRD_INFO : "ID → prd_key(prefix)"
```

**Relasi Kunci antar sumber:**
- `sales_details.sls_cust_id` → `cust_info.cst_id`
- `sales_details.sls_prd_key` → substring dari `prd_info.prd_key` (tanpa prefix kategori)
- `CUST_AZ12.CID` → strip `"NASA"` → `cust_info.cst_key`
- `LOC_A101.CID` → replace `"AW-"` → `"AW"` → `cust_info.cst_key`
- `PX_CAT_G1V2.ID` → replace `"_"` → `"-"` → match prefix 5 karakter dari `prd_info.prd_key`

---

## Star Schema Design (Gold Layer)

```mermaid
erDiagram
    DIM_CUSTOMER {
        int customer_key PK
        int customer_id
        string customer_number
        string first_name
        string last_name
        string full_name
        string marital_status
        string gender
        date birthdate
        int age
        string country
        date create_date
    }
    
    DIM_PRODUCT {
        int product_key PK
        int product_id
        string product_number
        string product_name
        string category
        string subcategory
        string product_line
        float product_cost
        string maintenance
        date start_date
    }
    
    DIM_DATE {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
        string month_name
        int day
        string day_name
        int week_of_year
        int is_weekend
    }
    
    FACT_SALES {
        int sales_key PK
        string order_number
        int customer_key FK
        int product_key FK
        int order_date_key FK
        int ship_date_key FK
        int due_date_key FK
        float sales_amount
        int quantity
        float unit_price
        float cost
        float profit
    }

    FACT_SALES }|--|| DIM_CUSTOMER : "customer_key"
    FACT_SALES }|--|| DIM_PRODUCT : "product_key"
    FACT_SALES }|--|| DIM_DATE : "order_date_key"
```

---

## Proposed Changes

### 1. Struktur Folder Project

```
data warehouse/
├── data source/                  # (sudah ada)
│   ├── source_crm/
│   └── source_erp/
├── scripts/
│   ├── 01_bronze_layer.py        # [NEW] Extract & Load ke bronze_layer.db
│   ├── 02_silver_layer.py        # [NEW] Cleaning → silver_layer.db
│   ├── 03_gold_layer.py          # [NEW] Star Schema → gold_layer.db
│   ├── 04_data_mart_views.py     # [NEW] Data Mart & Views
│   ├── 05_visualization.py       # [NEW] Visualisasi & Analisa
│   └── 06_airflow_dag.py         # [NEW] Airflow DAG (nilai tambah)
├── databases/
│   ├── bronze_layer.db           # [NEW] Raw data
│   ├── silver_layer.db           # [NEW] Cleaned data
│   └── gold_layer.db             # [NEW] Star schema
└── output/
    └── charts/                   # [NEW] Hasil visualisasi
```

---

### 2. Bronze Layer (`01_bronze_layer.py`)

**Tujuan:** Extract CSV → Load as-is ke SQLite `bronze_layer.db`

| Tabel di DB | Source File |
|-------------|------------|
| `crm_cust_info` | `source_crm/cust_info.csv` |
| `crm_prd_info` | `source_crm/prd_info.csv` |
| `crm_sales_details` | `source_crm/sales_details.csv` |
| `erp_cust_az12` | `source_erp/CUST_AZ12.csv` |
| `erp_loc_a101` | `source_erp/LOC_A101.csv` |
| `erp_px_cat_g1v2` | `source_erp/PX_CAT_G1V2.csv` |

**Proses:**
1. Baca setiap CSV dengan `pandas.read_csv()`
2. Load ke SQLite database `bronze_layer.db` menggunakan `to_sql(if_exists='replace')`
3. Print jumlah record dan info tabel setelah loading
4. Validasi: query count dari tiap tabel

---

### 3. Silver Layer (`02_silver_layer.py`)

**Tujuan:** Koneksi ke `bronze_layer.db` → Cleaning → Store ke `silver_layer.db`

**Proses cleaning detail:**

#### Table `silver_customers` (dari `crm_cust_info` + `erp_cust_az12` + `erp_loc_a101`)
1. **Trim whitespace** pada `cst_firstname`, `cst_lastname`
2. **Standardisasi gender:** Map `cst_gndr` → `Male`/`Female`; jika kosong, ambil dari ERP `CUST_AZ12.GEN`
3. **Standardisasi marital status:** `M` → `Married`, `S` → `Single`
4. **Normalize customer key** dari ERP: strip prefix `NASA` dari `CUST_AZ12.CID`, replace `-` dari `LOC_A101.CID`
5. **JOIN** customer CRM + ERP birthdate + ERP lokasi
6. **Filter birthdate anomali** (tahun > 2025 → set NULL)
7. **Standardisasi country:** `DE` → `Germany`, `US` → `United States`
8. **Hapus duplikat** berdasarkan `cst_id`

#### Table `silver_products` (dari `crm_prd_info` + `erp_px_cat_g1v2`)
1. **Trim whitespace** pada `prd_line`, `prd_nm`
2. **Extract category key** dari `prd_key` (5 karakter pertama, replace `-` → `_`)
3. **JOIN** dengan `PX_CAT_G1V2` untuk mendapatkan `CAT`, `SUBCAT`, `MAINTENANCE`
4. **Map product line:** `R` → `Road`, `M` → `Mountain`, `S` → `Other Sale`, `T` → `Touring`
5. **Handle NULL cost:** Isi dengan 0 atau median
6. **Filter hanya record aktif** (prd_end_dt IS NULL = produk masih dijual) — atau ambil record terbaru per prd_key
7. **Fix date anomaly:** `prd_end_dt` < `prd_start_dt` → set `prd_end_dt = NULL`

#### Table `silver_sales` (dari `crm_sales_details`)
1. **Convert tanggal** integer `YYYYMMDD` → proper DATE format
2. **Validasi:** `sls_order_dt <= sls_ship_dt <= sls_due_dt`
3. **Handle NULL/negative sales:** Recalculate `sls_sales = sls_quantity * sls_price` jika NULL
4. **Validasi foreign key:** Pastikan `sls_cust_id` ada di silver_customers & `sls_prd_key` ada di silver_products
5. **Hapus duplikat** berdasarkan `sls_ord_num`

---

### 4. Gold Layer (`03_gold_layer.py`)

**Tujuan:** Koneksi ke `silver_layer.db` → Build Star Schema → Store ke `gold_layer.db`

#### Tabel Dimensi:
1. **`dim_customer`**: Dari `silver_customers` — surrogate key, full name, age calculation
2. **`dim_product`**: Dari `silver_products` — surrogate key, category enrichment
3. **`dim_date`**: Generate dari range tanggal di `silver_sales` — year, quarter, month, day, day_name, is_weekend

#### Tabel Fakta:
4. **`fact_sales`**: Dari `silver_sales` — foreign keys ke dimensi, calculated profit (`sales - cost*qty`)

---

### 5. Data Mart & Views (`04_data_mart_views.py`)

**Analisa yang akan dibangun:**

| View / Data Mart | Deskripsi |
|------------------|-----------|
| `vw_sales_by_country` | Total sales per negara |
| `vw_sales_by_category` | Total sales per kategori produk |
| `vw_sales_by_month` | Trend penjualan bulanan |
| `vw_top_customers` | Top 10 customer berdasarkan total pembelian |
| `vw_top_products` | Top 10 produk terlaris |
| `vw_customer_segmentation` | Segmentasi customer berdasarkan gender, marital status, negara |
| `vw_sales_performance` | Revenue, quantity, profit per periode |

---

### 6. Visualisasi (`05_visualization.py`)

Menggunakan `matplotlib` dan `seaborn`:

1. **Bar Chart** — Top 10 Produk Terlaris
2. **Bar Chart** — Sales per Country
3. **Line Chart** — Trend Penjualan Bulanan
4. **Pie Chart** — Distribusi Sales per Kategori
5. **Bar Chart** — Segmentasi Customer by Gender
6. **Heatmap** — Sales by Month & Year

---

### 7. Airflow DAG (`06_airflow_dag.py`) — Nilai Tambah

DAG sederhana dengan task:
```
extract_bronze → transform_silver → load_gold → create_views
```

---

## Open Questions

> [!IMPORTANT]
> 1. **Database engine:** Saya mengusulkan **SQLite** karena ringan dan tidak perlu instalasi server. Apakah dosen mengharapkan MySQL/PostgreSQL?
> 2. **Produk historis:** `prd_info.csv` berisi versi historis produk (key sama, cost berbeda per periode). Apakah ambil yang terbaru saja, atau simpan semua versi?
> 3. **Format laporan:** Apakah output perlu dalam format `.docx`/`.pdf` atau cukup screenshot/capture dari terminal dan chart?

---

## Verification Plan

### Automated Tests
- Setiap script Python akan print row count sebelum & sesudah setiap transformasi
- Validasi foreign key integrity di Gold Layer
- Bandingkan total sales amount di Bronze vs Silver vs Gold

### Manual Verification
- Cek isi database dengan query SELECT di setiap layer
- Visual inspect chart yang dihasilkan
- Capture screenshot setiap langkah
