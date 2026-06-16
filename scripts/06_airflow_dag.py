"""
=============================================================
AIRFLOW DAG - Medallion Architecture
=============================================================
Deskripsi : Apache Airflow DAG untuk menjadwalkan dan mengotomasi 
            pipeline ETL Data Warehouse secara berurutan.
            (Nilai Tambah / Bonus)
Author    : Felix Ryan Agusta
Date      : 2026-06-16
=============================================================
"""

import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

# Path to the scripts folder
BASE_DIR = "/mnt/c/Tugas Pens/semester 4/data warehouse/scripts"
PYTHON_BIN = "/home/felix_ryan/airflow_env/bin/python" # Path absolute python virtual env di WSL

default_args = {
    'owner': 'felix_agusta',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# Define the DAG
with DAG(
    'dw_medallion_pipeline',
    default_args=default_args,
    description='A Medallion Architecture ETL pipeline for CRM & ERP data',
    schedule='0 2 * * *', # Dijalankan setiap hari jam 2 pagi
    start_date=datetime(2026, 6, 15),
    catchup=False,
    tags=['data_warehouse', 'medallion', 'sales'],
) as dag:

    # 1. Task: Extract & Load to Bronze Layer
    run_bronze = BashOperator(
        task_id='extract_bronze_layer',
        bash_command=f'{PYTHON_BIN} "{BASE_DIR}/01_bronze_layer.py"',
    )

    # 2. Task: Clean & Standardize to Silver Layer
    run_silver = BashOperator(
        task_id='clean_silver_layer',
        bash_command=f'{PYTHON_BIN} "{BASE_DIR}/02_silver_layer.py"',
    )

    # 3. Task: Build Star Schema to Gold Layer
    run_gold = BashOperator(
        task_id='build_gold_layer',
        bash_command=f'{PYTHON_BIN} "{BASE_DIR}/03_gold_layer.py"',
    )

    # 4. Task: Create Data Mart Views
    run_data_mart = BashOperator(
        task_id='create_data_mart_views',
        bash_command=f'{PYTHON_BIN} "{BASE_DIR}/04_data_mart_views.py"',
    )

    # 5. Task: Generate Visualizations
    run_visualization = BashOperator(
        task_id='generate_visualizations',
        bash_command=f'{PYTHON_BIN} "{BASE_DIR}/05_visualization.py"',
    )

    # Define DAG Dependencies (Order of Execution)
    run_bronze >> run_silver >> run_gold >> run_data_mart >> run_visualization
