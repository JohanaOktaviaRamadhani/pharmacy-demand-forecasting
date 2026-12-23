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

## Hari 3 (5 Jam) — Baseline, Modeling & Evaluasi Jujur

### Jam 1: Time-Based Split (Tanpa Acak!)
- **File:** `src/train.py`
- [ ] Bagi data berdasarkan `Date`:
  - **Train:** `Date < "2025-01-01"` (2023–2024)
  - **Test:** `Date >= "2025-01-01"` (2025 penuh)
- [ ] Saat mengevaluasi metrik prediksi, kecualikan hari tutup (`is_closed == 1`) — dan paksa prediksi hari tutup = `0`.

### Jam 2: Bangun Baseline Sederhana
- [ ] Hitung 2 *baseline* untuk pembanding jujur:
  - **Seasonal Naive (Lag 7):** prediksi hari ini = penjualan 7 hari lalu (`lag_7`).
  - **Moving Average 28:** prediksi hari ini = `rolling_mean_28`.
- [ ] Buat fungsi metrik:
  - `MAE` = `mean(|y_true - y_pred|)`
  - `RMSE` = `sqrt(mean((y_true - y_pred)^2))`
  - `WAPE` = `sum(|y_true - y_pred|) / sum(y_true) * 100` *(aman untuk angka 0, tidak meledak seperti MAPE)*

### Jam 3–4: Latih Model LightGBM Global (Multi-SKU)
- [ ] Latih 1 model **LightGBM Regressor** untuk seluruh Top SKU (masukkan `DrugCode` + `Unit` sebagai fitur kategorikal `category`).
- [ ] Pastikan prediksi tidak pernah negatif (`np.clip(preds, 0, None)`).
- [ ] Bandingkan skor **overall** dan **per SKU** antara *Baseline* vs *LightGBM* (`MAE`, `RMSE`, `WAPE`).
- [ ] Lakukan *tuning* ringan maksimal 1–2 iterasi (`learning_rate`, `num_leaves`, `n_estimators`) jika LightGBM masih kalah dari baseline.

### Jam 5: Simpan Artefak Model & Hasil Evaluasi
- [ ] Simpan ke folder `models/`:
  - `lgbm_model.pkl` (model terbaik)
  - `model_metrics.csv` (perbandingan Baseline vs LightGBM overall & per SKU)
  - `test_predictions.csv` (`Date`, `DrugCode`, `DrugName`, `Unit`, `actual_qty`, `baseline_pred`, `lgbm_pred`, `is_closed`)
  - `model_metadata.json` (tanggal split, daftar fitur, parameter, metrik ringkas)
- [ ] **Done Criteria:** Tabel perbandingan `MAE`, `RMSE`, `WAPE` sudah tersimpan dan semua angka siap dipakai di dashboard & `README.md`.

---

## Hari 4 (5 Jam) — Optimasi Stok & Dashboard Streamlit

### Jam 1–2: Modul Logika Optimasi Stok
- **File:** `src/inventory.py`
- [ ] Buat fungsi `calculate_inventory_metrics(avg_daily_demand, demand_std, current_stock, lead_time_days=3, service_level_z=1.65)`:
  - `safety_stock = z * demand_std * sqrt(lead_time_days)` *(default `z=1.65` untuk target layanan ~95%)*
  - `reorder_point = (avg_daily_demand * lead_time_days) + safety_stock`
  - `days_of_inventory = current_stock / avg_daily_demand` *(jika `avg_daily_demand <= 0`, kembalikan `None` / `"N/A"`)*
  - `suggested_order_qty = max(0, ceil(reorder_point - current_stock + avg_daily_demand * 7))` *(contoh target cover 7 hari)*
- [ ] Tambahkan status stok otomatis:
  - `Risiko Habis` jika `current_stock <= safety_stock` (atau `< 0`)
  - `Perlu Pesan Ulang` jika `safety_stock < current_stock <= reorder_point`
  - `Aman` jika `current_stock > reorder_point`
- [ ] Tangani saldo per lokasi (`Apotek`, `Gudang Obat 1`, dan `Total Gabungan`) tanpa merusak nilai saat `current_stock <= 0`.

### Jam 3–5: Bangun Dashboard 3 Tab
- **File:** `app/dashboard.py`
- [ ] Gunakan `@st.cache_data` untuk memuat file dari `data/processed/` dan `models/`.
- [ ] **Sidebar filter:**
  - Pilih Lokasi (`Total Gabungan`, `Apotek`, `Gudang Obat 1`)
  - Pilih Obat (`DrugName` + `Unit`)
  - Pilih Horizon Evaluasi / Simulasi (`7`, `14`, `30` hari)
- [ ] **Tab 1 — Ringkasan Risiko Stok:**
  - 4 kartu KPI: Total SKU Dipantau, Perlu Pesan Ulang, Risiko Habis, dan Rata-rata `WAPE` Model vs Baseline.
  - Tabel prioritas stok seluruh Top SKU (urutkan dari status paling mendesak).
- [ ] **Tab 2 — Ramalan vs Aktual:**
  - Grafik garis interaktif Plotly: *Aktual vs Prediksi LightGBM vs Baseline* (pakai `width="stretch"`).
  - Penanda tanggal hari tutup (`is_closed`) + ringkasan metrik `MAE`, `RMSE`, `WAPE` khusus SKU terpilih.
- [ ] **Tab 3 — Simulasi Pesan Ulang:**
  - Slider: *Lead Time* supplier (1–14 hari), *Target Layanan* (90% / 95% / 99%), dan input *Stok Saat Ini* (default terisi saldo terakhir dari data).
  - Output langsung: `Safety Stock`, `Reorder Point`, `Days of Inventory`, Status Stok, dan **Saran Jumlah Pesan** dalam satuan asli (`Unit`).

- [ ] **Done Criteria:** `streamlit run app/dashboard.py` jalan mulus tanpa error/warning, semua tab menampilkan angka konsisten dengan `models/model_metrics.csv`.

---

## Hari 5 (5 Jam) — Testing, Deploy & Finishing Portofolio

### Jam 1: Automated Testing (`pytest`)
- **File:** `tests/test_pipeline.py`
- [ ] Tulis minimal 4 unit test:
  1. `test_no_leakage_features`: pastikan nilai fitur `lag_7`/`rolling_mean_7` berubah hanya oleh data masa lalu (bukan baris hari ini/besok).
  2. `test_inventory_math`: uji rumus `safety_stock`, `reorder_point`, dan `suggested_order_qty` selalu `>= 0`.
  3. `test_zero_demand_guard`: pastikan `days_of_inventory` tidak error pembagian nol saat `avg_daily_demand == 0`.
  4. `test_closed_days_flag`: pastikan 8 hari tutup tercatat `is_closed == 1`.
- [ ] Jalankan `pytest -v` dan pastikan semua tes **PASSED**.

### Jam 2: Uji Manual UX & Rapikan Kode
- [ ] Cek kasus ekstrem di dashboard: ganti semua lokasi, pilih obat dengan penjualan rendah, atur *Stok Saat Ini* = `0`, dan pastikan label satuan (`Tab`/`Strip`/`Fls`/`Box`) selalu jelas.
- [ ] Pastikan bahasa label ramah untuk non-teknis/pemilik apotek.

### Jam 3: Persiapan Deploy
- [ ] Kunci versi utama di `requirements.txt` & buat `.python-version` (mis. `3.10` atau `3.11`).
- [ ] Pastikan file di `data/processed/` dan `models/` ukurannya ringan (aman di-push ke GitHub agar Streamlit Cloud bisa membaca langsung tanpa perlu `raw_dataset/` yang besar).

### Jam 4: Screenshot & Finalisasi `README.md`
- [ ] Ambil 3 screenshot rapi (desktop 1440×900) dan simpan ke `assets/`:
  - `01_ringkasan_stok.png` (Tab 1)
  - `02_ramalan_aktual.png` (Tab 2)
  - `03_simulasi_order.png` (Tab 3)
- [ ] Isi angka asli pada tabel perbandingan `Baseline` vs `LightGBM` di `README.md`, pasang 3 screenshot, serta pastikan sitasi Mendeley (`10.17632/w6zjtdjk9m.3`) tercantum.

### Jam 5: Push & Deploy Live
- [ ] `git add .`, `git commit -m "Complete pharmacy demand forecasting & stock optimization project"`, dan `git push origin main`.
- [ ] Deploy ke **Streamlit Community Cloud** (pilih `app/dashboard.py`).
- [ ] Buka URL *live* di mode Incognito dan tempel link-nya ke bagian atas `README.md`.