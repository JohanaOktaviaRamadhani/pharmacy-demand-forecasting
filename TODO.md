# TODO — Retail Pharmacy Demand Forecasting & Stock Optimization (2023–2025)

> **Status:** Selesai & Live di [Streamlit Community Cloud](https://pharmacy-demand-forecasting-marketing3.streamlit.app/)  
> **Aturan Data:** Pakai `sales_processed.csv` sebagai target *demand* (bukan `StockOut`), pisahkan per `DrugCode` + `Unit`, dan *merge* `Warehouse` dari `stock_raw.csv`.

---

## Hari 1 — Data Prep & Audit (`notebooks/01_data_prep.ipynb`)
- [x] *Merge* kolom `Warehouse` ke `stock_processed.csv` (`775,560` baris, `0` `NaN`, `0` duplikat).
- [x] Seleksi Top 25 SKU *fast-moving* (aktif 3 tahun & ≥60% hari buka) → `data/processed/top_skus.csv`.
- [x] Bentuk deret waktu harian rapat (`2023-01-02`–`2025-12-31`, tandai `is_closed`) → `daily_sales_top_skus.csv` (`27,375 × 7`) & `daily_stock_by_warehouse.csv` (`52,560 × 5`).

## Hari 2 — EDA Bisnis & Feature Engineering (`02_eda_business.ipynb`, `src/features.py`, `03_feature_engineering.ipynb`)
- [x] Analisis pola harian/akhir pekan (`+17.0%`), lonjakan Idulfitri (`+51.0%`), rasio stok `Apotek` vs `Gudang Obat 1` (`0.81 : 1`), dan *reorder* supplier (`133` supplier).
- [x] Bangun 20 fitur kalender & historis bebas *data leakage* (`horizon=7`) → `data/processed/features_top_skus.csv` (`26,525 × 26`, `0` `NaN`, `0` duplikat).

## Hari 3 — Modeling & Evaluasi (`src/train.py`, `notebooks/04_modeling_v2.ipynb`)
- [x] *Time-based split* (Train `2023–2024`, Test `2025`, evaluasi pada `is_closed == 0`).
- [x] Optimasi v2: **LightGBM L1** (`WAPE` harian `51.56%`) mengalahkan `MA28` (`53.06%`), dan **Ensemble** mencapai `WAPE` mingguan `22.26%`.
- [x] Simpan artefak model & metrik ke `models/` (`lgbm_model.pkl`, `model_metrics.csv`, `test_predictions.csv`, `model_metadata.json`).

## Hari 4 — Optimasi Stok & Dashboard (`src/inventory.py`, `app/dashboard.py`, `.streamlit/config.toml`)
- [x] Modul kalkulasi `Safety Stock`, `Reorder Point`, `Days of Inventory`, saran pesan, dan status stok per lokasi (`Total Gabungan`, `Apotek`, `Gudang Obat 1`).
- [x] Bangun dashboard Streamlit 3 tab (*Ringkasan Risiko Stok*, *Ramalan vs Aktual*, *Simulasi Pesan Ulang*) dengan copywriting ramah non-teknis.

## Hari 5 — Testing, Dokumentasi & Deploy
- [x] Unit test (`tests/test_pipeline.py` — `4 passed`) & verifikasi `AppTest` dashboard.
- [x] Siapkan `.python-version` (`3.10`), kunci `requirements.txt`, dan rapikan `.gitignore`.
- [x] Tambahkan screenshot ke `assets/` (`tab1.png`–`tab3.png`), lengkapi `README.md`, push ke GitHub, dan deploy live ke Streamlit Cloud.
