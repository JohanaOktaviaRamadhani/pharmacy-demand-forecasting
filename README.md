# Retail Pharmacy Demand Forecasting & Stock Optimization (2023–2025)

Proyek portofolio *end-to-end* untuk memprediksi permintaan harian obat *fast-moving* dan mengoptimalkan pengelolaan stok pada apotek ritel di Indonesia menggunakan data transaksi tahun 2023–2025. Proyek ini menggabungkan model *machine learning* (LightGBM) dengan perhitungan *Safety Stock*, *Reorder Point*, dan dashboard interaktif Streamlit per lokasi penyimpanan (`Apotek` & `Gudang Obat 1`).

🔗 **Live Demo:** [Link Streamlit Community Cloud (Coming Soon)](#)

---

## Masalah Bisnis

Apotek ritel menghadapi dua risiko utama dalam manajemen persediaan:
- **Stockout (Kekosongan Stok):** Menyebabkan hilangnya penjualan, menurunnya kepercayaan pasien, dan terganggunya layanan resep/obat rutin.
- **Overstock (Kelebihan Stok):** Mengikat modal kerja, meningkatkan biaya penyimpanan, serta memperbesar risiko obat kedaluwarsa (*expired*).

Dengan peramalan permintaan (*demand forecasting*) yang akurat dan perhitungan *Reorder Point* berbasis lokasi, apotek dapat menjaga ketersediaan obat di area penjualan (`Apotek`) maupun gudang cadangan (`Gudang Obat 1`) secara seimbang.

---

## Aturan Data (Data Hygiene)

Proyek ini menggunakan pendekatan **Hybrid** berdasarkan karakteristik dataset IRPD:
- **Basis Data:** Menggunakan `data/raw/sales_processed.csv` dan `data/raw/stock_processed.csv`, lalu me-*merge* kolom `Warehouse` dari `data/raw/stock_raw.csv` (berdasarkan `RowNumber`) agar saldo stok `Apotek` dan `Gudang Obat 1` tidak tercampur.
- **Granularitas Unit:** Analisis dan peramalan selalu dipisahkan per `DrugCode` + `Unit` (`Tab`, `Strip`, `Fls`, `Box`, dll.) karena kuantitas tidak boleh dijumlahkan lintas satuan.
- **Target Demand:** Menggunakan data penjualan (`sales_processed.csv`), **bukan** kolom `StockOut` pada tabel stok, karena `StockOut` juga mencakup pergerakan non-penjualan seperti `Mutasi` antar gudang dan penyesuaian `Stokopname`.
- **Hari Tutup Apotek:** Menambahkan flag `is_closed = 1` pada 8 hari kalender tanpa transaksi penjualan (1 Jan 2023, 1 Jan 2024, 1 Jan 2025; Idulfitri 22 Apr 2023, 10 Apr 2024, 31 Mar 2025; serta 9–10 Okt 2025).
- **Kualitas Batch & Expiry:** Mengabaikan `ExpiryDate` dan `BatchNumber` untuk pemodelan karena banyak nilai *placeholder* atau tanggal yang tidak diperbarui saat penerimaan barang di POS.
- **Stok Negatif POS:** Mencatat adanya 2.132 baris `RemainingStock` negatif pada data stok akibat transaksi penjualan tercatat di POS sebelum input pembelian/mutasi/stok opname selesai dilakukan (ditangani dalam logika status inventaris).

---

## Status Progress

- **Hari 1 (Selesai):** Setup environment, *merge* `Warehouse` ke data stok (`775,560` baris, `0` `NaN`, `Apotek`: `715,864`, `Gudang Obat 1`: `59,696`), seleksi Top 25 SKU *fast-moving* (dari `3,159` SKU awal -> `118` lolos filter 3 tahun & ≥60% hari buka -> `25` terpilih), pembentukan deret waktu harian rapat, serta dokumentasi resume alur kerja (`notebooks/01_data_prep.ipynb`) dengan output:
  - `data/processed/top_skus.csv` (`25 × 7`)
  - `data/processed/daily_sales_top_skus.csv` (`27,375 × 7`, `is_closed == 1` pada 7 hari dalam rentang)
  - `data/processed/daily_stock_by_warehouse.csv` (`52,560 × 5`)
- **Hari 2 (Selesai):**
  - **EDA Bisnis (`notebooks/02_eda_business.ipynb`):** Penjualan akhir pekan lebih ramai (`1,167.0` vs `997.4` unit/hari kerja, `+17.0%`, puncak di hari `Minggu` `1,268.4` unit/hari); periode **H-7 s.d. H+7 Idulfitri** melonjak `+51.0%` (`1,548.9` vs `1,025.8` unit/hari normal); saldo stok rata-rata di etalase `Apotek` (`893.9` unit) vs cadangan di `Gudang Obat 1` (`1,109.8` unit) berbanding `0.81 : 1`; serta pengadaan dilakukan ke `133` supplier dengan rata-rata jarak pesan ulang `1.16` hari (median `1.0` hari).
  - **Feature Engineering (`src/features.py`, `notebooks/03_feature_engineering.ipynb`):** Menghasilkan 20 fitur kalender & historis bebas *data leakage* (`horizon=7`, termasuk fitur Idulfitri & stabilitas 28 hari) ke `data/processed/features_top_skus.csv` (`26,525 × 26`, rentang `2023-02-05`–`2025-12-31`, `0` `NaN`, `0` duplikat).
- **Hari 3 (Selesai):**
  - **Modeling & Evaluasi (`src/train.py`, `notebooks/04_modeling.ipynb`, `notebooks/04_modeling_v2.ipynb`):** Evaluasi kronologis pada Test Set 2025 (`9,025` hari buka). **LightGBM L1** mengungguli baseline `Moving Average 28` (`51.56%` vs `53.06%` WAPE harian, menang 20/25 SKU), sedangkan **Ensemble (`0.5 MA28 + 0.5 LightGBM L1`)** mencapai **WAPE mingguan `22.26%`** (menang 22/25 SKU). Artefak tersimpan di `models/`.
- **Hari 4 (Selesai):**
  - **Optimasi Stok & Dashboard (`src/inventory.py`, `app/dashboard.py`, `.streamlit/config.toml`):** Modul perhitungan *Safety Stock*, *Reorder Point*, *Days of Inventory*, dan saran jumlah pesan per lokasi (`Total Gabungan`, `Apotek`, `Gudang Obat 1`), serta dashboard Streamlit 3 tab interaktif.

---

## Perbandingan Model (Evaluasi Test Set 2025, `is_closed == 0`)

| Model | WAPE Harian (%) | MAE Harian | RMSE Harian | WAPE Mingguan (%) |
| :--- | :---: | :---: | :---: | :---: |
| Seasonal Naive (`lag_7`) | `71.12` | `26.41` | `43.69` | — |
| Moving Average 28 (`rolling_mean_28`) | `53.06` | `19.71` | `31.83` | `23.52` |
| **LightGBM L1 (v2)** | **`51.56`** | **`19.15`** | **`31.44`** | `22.83` |
| **Ensemble (`0.5 MA28 + 0.5 LightGBM L1`)** | `51.72` | `19.21` | **`31.32`** | **`22.26`** |

> **Catatan Jujur Evaluasi:** Penjualan harian apotek memiliki varians tinggi (`CV` median `0.72`, `skewness` hingga `8.16`, `7.43%` hari nol), sehingga kesalahan harian relatif lebih tinggi dibanding agregasi mingguan (`22.26%` WAPE). `LightGBM L1` memiliki bias kecil `-2.25%` secara agregat (sifat objektif median/`L1`), sehingga perhitungan *Safety Stock* di `src/inventory.py` tetap menggunakan `demand_std` historis penuh agar perlindungan stok tetap aman.

---

## Preview Dashboard

1. **Ringkasan Risiko Stok**
   ![Ringkasan Risiko Stok](assets/01_stock_risk_summary.png)

2. **Ramalan vs Aktual**
   ![Ramalan vs Aktual](assets/02_forecast_vs_actual.png)

3. **Simulasi Pesan Ulang**
   ![Simulasi Pesan Ulang](assets/03_reorder_simulation.png)

---

## Cara Menjalankan di Lokal

1. **Install dependensi:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Jalankan dashboard Streamlit:**
   ```bash
   streamlit run app/dashboard.py
   ```

3. **Jalankan unit test:**
   ```bash
   pytest -v
   ```

---

## Sumber Data & Sitasi

- **Dataset:** IRPD: Indonesian Retail Pharmacy Sales and Stock Transaction Dataset (2023–2025), Version 3 (2 Desember 2026) — Mendeley Data
- **Kontributor:** Davon Perry Nugroho, Elvin Clementius Edison Liong, dkk.
- **DOI:** `10.17632/w6zjtdjk9m.3`
- **Tautan:** https://data.mendeley.com/datasets/w6zjtdjk9m/3
