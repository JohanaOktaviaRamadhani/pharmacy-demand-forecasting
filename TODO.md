# TODO — Retail Pharmacy Demand Forecasting & Stock Optimization (2023–2025)

> **Target:** Portofolio *end-to-end* siap *deploy* (5 Hari × 5 Jam = 25 Jam)  
> **Aturan Emas Data:**  
> 1. Gunakan `processed_dataset/` sebagai basis utama + *merge* kolom `Warehouse` dari `raw_dataset/stock_raw.csv`.  
> 2. Jangan menjumlahkan `Quantity` lintas satuan (`Unit`). Selalu kelompokkan per **`DrugCode` + `Unit`**.  
> 3. Jangan pakai `StockOut` sebagai target *demand* (tercampur `Mutasi`, `Stokopname`, `Retur`). Gunakan `sales_processed.csv`.  
> 4. Abaikan `ExpiryDate` dan `BatchNumber` (banyak data POS lama tidak terbarui).

---

## Hari 1 (5 Jam) — Setup, Merge Warehouse & Audit Data *(Selesai di `notebooks/01_data_prep.ipynb`)*

### Jam 1: Setup Environment & Merge `Warehouse`
- **File:** `notebooks/01_data_prep.ipynb` *(serta `src/data_prep.py` jika diekstrak ke modul)*
- [x] Pastikan *virtual environment* aktif dan install dependensi: `pip install -r requirements.txt`
- [x] Baca `data/raw/stock_raw.csv` **hanya** 2 kolom: `usecols=["RowNumber", "Warehouse"]`.
- [x] Baca `data/raw/stock_processed.csv`, lalu *left merge* dengan data `Warehouse` berdasarkan `RowNumber`.
- [x] **Cek validasi wajib:**
  - Jumlah baris sesudah *merge* = jumlah baris `stock_processed.csv` (`775,560` baris, sama persis).
  - Tidak ada nilai `NaN` di kolom `Warehouse` (`0`).
  - Sebaran nilai unik `Warehouse`: `Apotek` (`715,864`) & `Gudang Obat 1` (`59,696`).
  - Baris `RemainingStock < 0` tercatat `2,132` baris (tidak dihapus).

### Jam 2: Audit & Seleksi Top 20–30 Obat *Fast-Moving*
- **File:** `notebooks/01_data_prep.ipynb`
- [x] Baca `data/raw/sales_processed.csv` (`Date`, `Year`, `DrugCode`, `DrugName`, `Unit`, `Quantity`, `TotalPrice`).
- [x] Agregasi per kombinasi `DrugCode` + `Unit` untuk menghitung `active_days`, `years_active`, `total_qty`, dan `total_revenue`.
- [x] Filter SKU yang aktif di **2023, 2024, dan 2025** (`years_active == 3`) dengan `active_days >= 60%` hari buka (`118` dari `3,159` SKU lolos filter).
- [x] Ambil **Top 25 kombinasi `DrugCode` + `Unit`** berdasarkan `active_days` dan `total_qty`.
- [x] Simpan daftar SKU terpilih ke `data/processed/top_skus.csv`.

### Jam 3–4: Bentuk Tabel Deret Waktu Harian Rapat (2023–2025)
- **File:** `notebooks/01_data_prep.ipynb`
- [x] Buat kalender lengkap harian dari `2023-01-02` sampai `2025-12-31` (1.095 hari).
- [x] Lakukan *cross join* kalender × Top 25 SKU agar setiap produk punya baris di **setiap tanggal** (`27,375` baris; hari tanpa transaksi diisi `qty = 0`, `revenue = 0`).
- [x] Tambahkan kolom `is_closed` (`1` untuk 8 hari tutup, `0` selainnya; 7 tanggal masuk rentang `2023-01-02`–`2025-12-31` = `175` baris):
  - Tahun Baru: `2023-01-01`, `2024-01-01`, `2025-01-01` *(7 hari masuk rentang)*
  - Idulfitri: `2023-04-22`, `2024-04-10`, `2025-03-31`
  - Acara staf: `2025-10-09`, `2025-10-10`
- [x] Agregasi saldo stok terakhir per **`Date` + `DrugCode` + `Unit` + `Warehouse`** dari hasil *merge* Jam 1, lalu *forward fill* per grup untuk mendapatkan stok harian kontinu (`52,560` baris).
- [x] Catat (tanpa menghapus) jumlah baris stok negatif (`RemainingStock < 0`) sebagai catatan audit POS.

### Jam 5: Simpan & Verifikasi Output Hari 1
- [x] Simpan file hasil:
  - `data/processed/top_skus.csv` (`25 × 7`, `0.0014 MB`)
  - `data/processed/daily_sales_top_skus.csv` (`27,375 × 7`, `1.5172 MB`)
  - `data/processed/daily_stock_by_warehouse.csv` (`52,560 × 5`, `2.2925 MB`)
- [x] **Done Criteria:** Tidak ada `NaN` pada `qty`/`Date` (`0`), jumlah baris `daily_sales_top_skus.csv` = `1,095 × 25 = 27,375`, dan setiap `DrugCode` hanya punya `1` `Unit` yang konsisten.
- [x] Tambahkan resume menyeluruh & alur proses di bagian akhir `notebooks/01_data_prep.ipynb`.

---

## Hari 2 (5 Jam) — EDA Bisnis & Feature Engineering *(Selesai)*

### Jam 1–2: EDA Ringkas Berbasis Bisnis
- **File:** `notebooks/02_eda_business.ipynb`
- [x] Cek pola permintaan harian rata-rata per `DayOfWeek` (hari kerja `997.4` vs akhir pekan `1,167.0` unit/hari, `+17.0%`; tersibuk `Sunday` = `1,268.4` unit/hari).
- [x] Cek pola bulanan (`Month`) dan bandingkan penjualan **H-7 sampai H+7 Idulfitri** (`1,548.9` unit/hari) vs hari normal (`1,025.8` unit/hari, `+51.0%`).
- [x] Hitung frekuensi pembelian supplier di `data/raw/stock_processed.csv` (`TransactionType` berawalan `Pembelian (`): `133` supplier unik, rata-rata jarak antar-pesan ulang `1.16` hari (median `1.0` hari), Top 5: `Supplier_004` (`4,532`), `Supplier_040` (`2,488`), `Supplier_060` (`2,346`), `Supplier_071` (`2,329`), `Supplier_127` (`2,242`).
- [x] Catat 4 *insight* angka nyata (termasuk rasio rata-rata stok `Apotek` `893.9` vs `Gudang Obat 1` `1,109.8` = `0.81x`) serta rapikan copywriting agar mudah dipahami untuk bahan `README.md`.

### Jam 3–4: Bangun Pipeline Fitur Tanpa *Data Leakage*
- **File:** `src/features.py` (fungsi `build_features(df, horizon=7)`) & `notebooks/03_feature_engineering.ipynb`
- [x] Pastikan data sudah diurutkan per `["DrugCode", "Unit", "Date"]`.
- [x] Buat fitur kalender:
  - `day_of_week` (0–6), `day_of_month` (1–31), `month` (1–12), `is_weekend` (0/1), `is_payday_window` (tanggal 25–31 atau 1–5), `is_closed` (0/1).
- [x] Buat fitur historis (`horizon=7`, `shift >= 7`):
  - `lag_7`, `lag_14`, `lag_28`
  - `rolling_mean_7` (`shift(7).rolling(7).mean()`)
  - `rolling_mean_28` (`shift(7).rolling(28).mean()`)
  - `rolling_std_28` (`shift(7).rolling(28).std()`)
- [x] Buang baris awal yang `NaN` akibat *lag/rolling* (34 hari pertama per SKU; rentang tersisa `2023-02-05` s.d. `2025-12-31`).

### Jam 5: Simpan Dataset Siap Latih
- [x] Simpan ke `data/processed/features_top_skus.csv` (`26,525 × 18`, `3.4282 MB`).
- [x] **Done Criteria:** Korelasi fitur vs target `qty` sehat (tertinggi `rolling_mean_28` = `0.6066`, tidak ada *leakage*), `NaN` di seluruh 12 kolom fitur = `0`.
- [x] Tambahkan cek duplikat (`0` baris duplikat penuh & `0` duplikat kunci `Date + DrugCode + Unit`), visualisasi korelasi (*bar chart* & *heatmap*), serta penjelasan rinci output verifikasi akhir di `notebooks/03_feature_engineering.ipynb`.

---

## Hari 3 (5 Jam) — Baseline, Modeling & Evaluasi Jujur *(Selesai + Optimasi v2)*

### Jam 1: Time-Based Split (Tanpa Acak!)
- **File:** `src/train.py`, `notebooks/04_modeling.ipynb`, & `notebooks/04_modeling_v2.ipynb`
- [x] Bagi data berdasarkan `Date`:
  - **Train:** `Date < "2025-01-01"` (`17,400` baris, `2023-02-05`–`2024-12-31`)
  - **Test:** `Date >= "2025-01-01"` (`9,125` baris, `2025-01-01`–`2025-12-31`)
- [x] Saat mengevaluasi metrik prediksi, kecualikan hari tutup (`is_closed == 1`) — dan paksa prediksi hari tutup = `0`.

### Jam 2: Bangun Baseline Sederhana
- [x] Hitung *baseline* untuk pembanding jujur:
  - **Seasonal Naive (Lag 7):** `MAE = 26.4107`, `RMSE = 43.6868`, `WAPE = 71.1212%`
  - **Moving Average 28 (`rolling_mean_28`):** `MAE = 19.7056`, `RMSE = 31.8328`, `WAPE = 53.0649%` (Mingguan `WAPE = 23.5213%`)
- [x] Buat fungsi metrik `calculate_metrics(y_true, y_pred)` (`MAE`, `RMSE`, `WAPE`).

### Jam 3–4: Latih Model LightGBM Global (Multi-SKU) & Optimasi v2
- [x] Latih 1 model **LightGBM Regressor** untuk seluruh Top 25 SKU (`DrugCode` + `Unit` sebagai `category`), dengan prediksi `>= 0` (`np.clip(preds, 0, None)`).
- [x] Optimasi v2 (`src/features.py` 20 fitur + `notebooks/04_modeling_v2.ipynb`): **LightGBM L1 (`objective="regression_l1"`)** mencapai `MAE = 19.1461`, `RMSE = 31.4353`, `WAPE = 51.5584%` (menang **20/25 SKU** vs MA28), dan **Ensemble (`0.5 MA28 + 0.5 LGBM L1`)** mencapai **WAPE Mingguan = `22.2640%`** (menang **22/25 SKU** vs MA28).

### Jam 5: Simpan Artefak Model & Hasil Evaluasi
- [x] Simpan ke folder `models/`:
  - `lgbm_model.pkl` (`287.5 KB`)
  - `model_metrics.csv` (`6.11 KB` — overall & per SKU)
  - `test_predictions.csv` (`755.84 KB` — `Date`, `DrugCode`, `DrugName`, `Unit`, `actual_qty`, `baseline_pred`, `lgbm_pred`, `is_closed`)
  - `model_metadata.json` (`1.11 KB`)
- [x] **Done Criteria:** Tabel perbandingan `MAE`, `RMSE`, `WAPE` sudah tersimpan dan diaudit (GO ke Hari 4).

---

## Hari 4 (5 Jam) — Optimasi Stok & Dashboard Streamlit *(Selesai)*

### Jam 1–2: Modul Logika Optimasi Stok
- **File:** `src/inventory.py`
- [x] Buat fungsi `calculate_inventory_metrics(avg_daily_demand, demand_std, current_stock, lead_time_days=3, service_level_z=1.65, cover_days=7)`:
  - `safety_stock = z * demand_std * sqrt(lead_time_days)` *(default `z=1.65` untuk target layanan ~95%)*
  - `reorder_point = (avg_daily_demand * lead_time_days) + safety_stock`
  - `days_of_inventory = current_stock / avg_daily_demand` *(mengembalikan `None` jika `avg_daily_demand <= 0`)*
  - `suggested_order_qty = max(0, ceil(reorder_point - current_stock + avg_daily_demand * cover_days))`
- [x] Tambahkan status stok otomatis (`Risiko Habis`, `Perlu Pesan Ulang`, `Aman`) dan fungsi `build_inventory_snapshot(...)` per lokasi (`Total Gabungan`: 2 Risiko Habis, 1 Perlu Pesan Ulang, 22 Aman).

### Jam 3–5: Bangun Dashboard 3 Tab
- **File:** `app/dashboard.py` & `.streamlit/config.toml`
- [x] Gunakan `@st.cache_data` untuk memuat file dari `data/processed/` dan `models/`.
- [x] **Sidebar filter:** Pilih Lokasi (`Total Gabungan`, `Apotek`, `Gudang Obat 1`), Pilih Obat (`DrugName` + `Unit`), Pilih Horizon Tampilan Grafik (`7`, `14`, `30`, `90` hari).
- [x] **Tab 1 — Ringkasan Risiko Stok:** 4 kartu KPI, kotak insight akurasi mingguan vs harian, dan tabel prioritas stok Top 25 SKU.
- [x] **Tab 2 — Ramalan vs Aktual:** Grafik garis interaktif Plotly (`Aktual vs LightGBM L1 vs MA28`), penanda hari tutup (`is_closed`), dan 3 kartu KPI metrik SKU terpilih.
- [x] **Tab 3 — Simulasi Pesan Ulang:** Slider *Lead Time* (1–14 hari), *Target Layanan* (90% / 95% / 99%), input *Stok Saat Ini*, banner status semantik, dan saran jumlah pesan dalam satuan asli (`Unit`).
- [x] **Polish UI/UX & Copywriting Non-Teknis:** Hilangkan *underline* bawah tab, tambahkan keterangan kegunaan tiap tab, cakupan filter sidebar, serta penjelasan ramah non-teknis di setiap bagian dalam tab.
- [x] **Done Criteria:** `streamlit.testing.v1.AppTest` pada `app/dashboard.py` lolos tanpa exception (`3` tab, `13` caption, `1` dataframe).

---

## Hari 5 (5 Jam) — Testing, Deploy & Finishing Portofolio

### Jam 1: Automated Testing (`pytest`)
- **File:** `tests/test_pipeline.py`
- [x] Tulis minimal 4 unit test:
  1. `test_no_leakage_features`: pastikan nilai fitur `lag_7`/`rolling_mean_7` berubah hanya oleh data masa lalu (bukan baris hari ini/besok).
  2. `test_inventory_math`: uji rumus `safety_stock`, `reorder_point`, dan `suggested_order_qty` selalu `>= 0`.
  3. `test_zero_demand_guard`: pastikan `days_of_inventory` tidak error pembagian nol saat `avg_daily_demand == 0`.
  4. `test_closed_days_flag`: pastikan 7 hari tutup dalam rentang `2023-01-02`–`2025-12-31` tercatat `is_closed == 1` (`175` baris) dan prediksinya `0`.
- [x] Jalankan `pytest -v` dan pastikan semua tes **PASSED** (`4 passed`).

### Jam 2: Uji Manual UX & Rapikan Kode
- [x] Cek kasus ekstrem di dashboard: ganti semua lokasi (`Total Gabungan`, `Apotek`, `Gudang Obat 1`), pastikan label satuan (`Unit`) selalu jelas, dan `current_stock = 0` menghasilkan status `Risiko Habis`.
- [x] Pastikan bahasa label ramah untuk non-teknis/pemilik apotek.

### Jam 3: Persiapan Deploy
- [x] Kunci versi utama di `requirements.txt` & buat `.python-version` (`3.10`).
- [x] Pastikan file di `data/processed/` (`9.0251 MB`) dan `models/` (`1.4807 MB`) ukurannya ringan & diizinkan `.gitignore` agar Streamlit Cloud bisa membaca langsung tanpa perlu `data/raw/`.

### Jam 4: Screenshot & Finalisasi `README.md`
- [x] Ambil 3 screenshot dan simpan ke `assets/`:
  - `tab1.png` (Tab 1)
  - `tab2.png` (Tab 2)
  - `tab3.png` (Tab 3)
- [x] Isi angka asli pada tabel perbandingan `Before (v1) vs After (v2)` di `README.md`, pasang 3 screenshot (`assets/tab1.png`, `assets/tab2.png`, `assets/tab3.png`), serta pastikan sitasi Mendeley (`10.17632/w6zjtdjk9m.3`) tercantum.

### Jam 5: Push & Deploy Live
- [ ] `git add .`, `git commit -m "Complete pharmacy demand forecasting & stock optimization project"`, dan `git push origin main`.
- [ ] Deploy ke **Streamlit Community Cloud** (pilih `app/dashboard.py`).
- [ ] Buka URL *live* di mode Incognito dan tempel link-nya ke bagian atas `README.md`.