# Data Warehouse Medallion Architecture

## Overview

Project ini merupakan implementasi **Data Warehouse menggunakan Medallion Architecture (Bronze → Silver → Gold)** dengan memanfaatkan data dari sistem **CRM** dan **ERP**. Seluruh proses ETL dibangun menggunakan **Python**, sedangkan penyimpanan data menggunakan **SQLite Database**.

Tujuan utama proyek ini adalah mengintegrasikan berbagai sumber data, melakukan pembersihan dan standarisasi data, kemudian membangun Data Warehouse berbasis **Star Schema** yang siap digunakan untuk kebutuhan analisis bisnis dan visualisasi data.

---

## Architecture

Proyek ini menerapkan konsep Medallion Architecture yang terdiri dari tiga layer utama:

### Bronze Layer

Layer pertama yang berfungsi untuk menyimpan data mentah (raw data) dari seluruh sumber data tanpa modifikasi.

**Aktivitas:**

* Extract data dari file CSV
* Load data ke database SQLite
* Menyimpan data secara apa adanya (as-is)

**Output:**

* `bronze_layer.db`

---

### Silver Layer

Layer kedua yang bertugas melakukan proses data cleaning, standarisasi, validasi, dan integrasi data.

**Aktivitas:**

* Membersihkan data kosong dan duplikat
* Standarisasi format gender dan marital status
* Normalisasi customer key
* Konversi format tanggal
* Validasi relasi antar tabel
* Integrasi data CRM dan ERP

**Output:**

* `silver_layer.db`

---

### Gold Layer

Layer terakhir yang digunakan untuk membangun Data Warehouse dalam bentuk Star Schema.

**Aktivitas:**

* Pembuatan Dimension Table
* Pembuatan Fact Table
* Perhitungan metrik bisnis
* Penyediaan data siap analisis

**Output:**

* `gold_layer.db`

---

## Data Sources

### CRM Data

| File              | Deskripsi                |
| ----------------- | ------------------------ |
| cust_info.csv     | Data customer            |
| prd_info.csv      | Data produk              |
| sales_details.csv | Data transaksi penjualan |

### ERP Data

| File            | Deskripsi                                   |
| --------------- | ------------------------------------------- |
| CUST_AZ12.csv   | Informasi gender dan tanggal lahir customer |
| LOC_A101.csv    | Informasi lokasi customer                   |
| PX_CAT_G1V2.csv | Kategori dan subkategori produk             |

---

## Project Structure

```text
data-warehouse/
│
├── data source/
│   ├── source_crm/
│   └── source_erp/
│
├── scripts/
│   ├── 01_bronze_layer.py
│   ├── 02_silver_layer.py
│   ├── 03_gold_layer.py
│   ├── 04_data_mart_views.py
│   ├── 05_visualization.py
│   └── 06_airflow_dag.py
│
├── databases/
│   ├── bronze_layer.db
│   ├── silver_layer.db
│   └── gold_layer.db
│
├── output/
│   └── charts/
│
└── README.md
```

---

## Database Design

### Source System ERD

Sumber data terdiri dari:

* CRM Customer Information
* CRM Product Information
* CRM Sales Details
* ERP Customer Data
* ERP Customer Location
* ERP Product Category

Relasi antar tabel digunakan untuk menggabungkan informasi customer, produk, dan transaksi penjualan.

---

## Star Schema Design

### Dimension Tables

#### Dim Customer

Menyimpan informasi customer yang telah dibersihkan dan diperkaya.

**Atribut utama:**

* Customer ID
* Customer Name
* Gender
* Marital Status
* Birthdate
* Country

#### Dim Product

Menyimpan informasi produk beserta kategori.

**Atribut utama:**

* Product ID
* Product Name
* Category
* Subcategory
* Product Line
* Product Cost

#### Dim Date

Menyimpan informasi kalender untuk analisis berbasis waktu.

**Atribut utama:**

* Year
* Quarter
* Month
* Day
* Week
* Day Name

### Fact Sales

Menyimpan seluruh transaksi penjualan.

**Metrik utama:**

* Sales Amount
* Quantity
* Unit Price
* Cost
* Profit

---

## ETL Workflow

### 1. Bronze Layer

```bash
python scripts/01_bronze_layer.py
```

Proses:

* Membaca seluruh file CSV
* Memuat data ke SQLite
* Validasi jumlah record

---

### 2. Silver Layer

```bash
python scripts/02_silver_layer.py
```

Proses:

* Data Cleaning
* Data Standardization
* Data Validation
* Data Integration

---

### 3. Gold Layer

```bash
python scripts/03_gold_layer.py
```

Proses:

* Membuat Star Schema
* Generate Dimension Tables
* Generate Fact Table

---

### 4. Data Mart & Views

```bash
python scripts/04_data_mart_views.py
```

View yang dihasilkan:

* Sales by Country
* Sales by Category
* Monthly Sales Trend
* Top Customers
* Top Products
* Customer Segmentation
* Sales Performance

---

### 5. Visualization

```bash
python scripts/05_visualization.py
```

Visualisasi yang dihasilkan:

* Top 10 Products
* Sales per Country
* Monthly Sales Trend
* Category Distribution
* Customer Gender Distribution
* Sales Heatmap

---

### 6. Airflow Orchestration

```bash
python scripts/06_airflow_dag.py
```

Pipeline:

```text
Extract Bronze
      ↓
Transform Silver
      ↓
Load Gold
      ↓
Create Views
```

---

## Technologies Used

* Python
* Pandas
* SQLite
* SQL
* Matplotlib
* Seaborn
* Apache Airflow

---

## Expected Output

Setelah seluruh pipeline dijalankan, proyek akan menghasilkan:

* Database Bronze Layer
* Database Silver Layer
* Database Gold Layer
* Data Mart dan Analytical Views
* Visualisasi Data
* Pipeline ETL terotomasi menggunakan Airflow

---

## Author

**Felix Ryan Agusta**
Politeknik Elektronika Negeri Surabaya (PENS)
Program Studi Sains Data
