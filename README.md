# Retail Pharmacy Demand Forecasting & Stock Optimization (2023–2025)

Proyek portofolio *end-to-end* untuk membantu apotek ritel memprediksi kebutuhan harian 25 obat *fast-moving* dan mengoptimalkan pemesanan ulang stok secara terpisah untuk area penjualan (**Apotek**) maupun cadangan (**Gudang Obat 1**).

🔗 **Live Demo:** https://pharmacy-demand-forecasting-marketing3.streamlit.app/

---

## Masalah Bisnis Apotek

Pengelolaan stok obat di apotek ritel sering dihadapkan pada dua risiko utama:
- **Risiko Kehabisan (*Stockout*):** Obat rutin atau resep tidak tersedia saat pasien membutuhkan, sehingga apotek kehilangan penjualan dan kepercayaan pelanggan.
- **Kelebihan Stok (*Overstock*):** Stok menumpuk terlalu lama di rak atau gudang sehingga mengikat modal kerja dan meningkatkan risiko obat kedaluwarsa.

Solusi ini menggabungkan **peramalan permintaan berbasis *machine learning* (`LightGBM L1` + `Ensemble`)** dengan perhitungan **Safety Stock**, **Reorder Point**, dan **Saran Jumlah Pesan** dalam dashboard interaktif Streamlit yang mudah dipahami oleh pemilik apotek maupun staf non-teknis.

---

## Insight Bisnis Utama (EDA 2023–2025)

> *Catatan metodologi:* Untuk membandingkan pola relatif (`%`) secara makro, angka volume lintas SKU berikut dihitung dari agregat seluruh Top 25 SKU; pada tahap peramalan dan optimasi stok, setiap obat tetap diproses secara terpisah per `DrugCode` + `Unit`.

1. **Lonjakan Penjualan di Akhir Pekan:**  
   Penjualan di akhir pekan lebih ramai dengan rata-rata **1.167,0 unit/hari**, atau **+17,0%** lebih tinggi dibandingkan hari kerja (**997,4 unit/hari**), dengan puncak kunjungan pada hari **Minggu** (**1.268,4 unit/hari**).
2. **Lonjakan Permintaan Periode Idulfitri (H-7 s.d. H+7):**  
   Pada rentang seminggu sebelum hingga seminggu setelah Lebaran, rata-rata penjualan melonjak hingga **1.548,9 unit/hari** (**+51,0%** dibanding hari normal **1.025,8 unit/hari**), sehingga apotek perlu menyiapkan stok pengaman lebih awal.
3. **Keseimbangan Stok Etalase Apotek vs Gudang Utama:**  
   Rata-rata saldo stok di area penjualan (**Apotek**) sebesar **893,9 unit**, sedangkan cadangan di **Gudang Obat 1** mencapai **1.109,8 unit** (rasio **0,81 : 1**), menandakan sebagian besar stok cadangan disimpan di gudang belakang.
4. **Ritme Pengadaan Barang ke Supplier:**  
   Apotek bermitra dengan **133 supplier** dengan frekuensi pemesanan ulang hampir setiap hari (rata-rata jarak antar-pesan ulang **1,16 hari**, nilai tengah **1,0 hari**). Lima supplier tersibuk adalah `Supplier_004` (4.532 transaksi), `Supplier_040` (2.488), `Supplier_060` (2.346), `Supplier_071` (2.329), dan `Supplier_127` (2.242).

---

## Perbandingan Model: Before (v1) vs After (v2)

Evaluasi dilakukan secara kronologis (**Train:** 2023–2024 `17.400` baris | **Test:** 2025 penuh `9.125` baris, dengan metrik dihitung pada `9.025` hari buka / `is_closed == 0` dan prediksi hari tutup dipaksa `0`).

### 1. Evaluasi Harian (`is_closed == 0`)

| Versi & Model | WAPE Harian (%) | MAE | RMSE | Keterangan |
| :--- | :---: | :---: | :---: | :--- |
| v1 — LightGBM Awal (`L2`) | `55.71%` | `20.69` | `32.65` | 12 fitur awal |
| v1 — LightGBM Tuned (`L2`) | `54.62%` | `20.28` | `31.93` | Masih kalah dari baseline |
| Baseline — `Moving Average 28` | `53.06%` | `19.71` | `31.83` | Baseline terkuat |
| **v2 — `LightGBM L1`** | **`51.56%`** | **`19.15`** | **`31.44`** | **20 fitur + `L1`, menang 20/25 SKU** |
| v2 — `Ensemble (0.5 MA28 + 0.5 LGBM L1)` | `51.72%` | `19.21` | `31.32` | Menang 22/25 SKU |

### 2. Evaluasi Mingguan (Agregat 7 Hari per SKU)

| Model | WAPE Mingguan (%) | MAE | RMSE | Keterangan |
| :--- | :---: | :---: | :---: | :--- |
| Baseline — `Moving Average 28` | `23.52%` | `60.64` | `89.90` | Acuan dasar mingguan |
| `LightGBM L1` (v2) | `22.83%` | `58.85` | `89.28` | Lebih stabil dari baseline |
| **`Ensemble (0.5 MA28 + 0.5 LGBM L1)`** | **`22.26%`** | **`57.40`** | **`85.98`** | **Terbaik untuk acuan belanja mingguan** |

> **Catatan Audit Jujur:** Penjualan harian apotek memiliki fluktuasi tinggi (*Coefficient of Variation* median **`0.72`**, *skewness* maksimum **`8.16`**, serta **`7.43%`** hari bernilai nol), sehingga error harian secara alami lebih tinggi daripada agregasi mingguan (`22.26%`). Selain itu, `LightGBM L1` memiliki bias kecil **`-2.25%`** (karakter alami objektif median/`L1` pada data *right-skewed*); karena itu, perhitungan **Safety Stock** pada modul inventaris tetap menggunakan `demand_std` historis penuh agar perlindungan stok tetap aman.

---

## Preview Dashboard

1. **Tab 1 — Ringkasan Risiko Stok**
   ![Ringkasan Risiko Stok](assets/tab1.png)

2. **Tab 2 — Ramalan vs Aktual**
   ![Ramalan vs Aktual](assets/tab2.png)

3. **Tab 3 — Simulasi Pesan Ulang**
   ![Simulasi Pesan Ulang](assets/tab3.png)

---

## Struktur Folder

```text
pharmacy-demand-forecasting/
├── .streamlit/config.toml        # Tema warna & konfigurasi Streamlit
├── app/dashboard.py              # Dashboard interaktif 3 tab
├── assets/                       # Screenshot dashboard untuk dokumentasi
├── data/processed/               # Dataset bersih & fitur (siap deploy, ~9.03 MB)
├── models/                       # Artefak model & evaluasi (~1.48 MB)
├── notebooks/                    # Notebook eksplorasi, prep, EDA, & modeling
├── src/
│   ├── features.py               # Pipeline 20 fitur bebas data leakage (horizon=7)
│   ├── train.py                  # Training & evaluasi v2 (LightGBM L1 & Ensemble)
│   └── inventory.py              # Kalkulasi Safety Stock, ROP, DOI, & status stok
├── tests/test_pipeline.py        # 4 unit test otomatis (pytest)
├── .python-version               # Versi Python (3.10)
└── requirements.txt              # Dependensi terkunci untuk deploy
```

---

## Cara Menjalankan di Lokal

1. **Install dependensi dashboard (runtime):**
   ```bash
   pip install -r requirements.txt
   ```
   *(Jika ingin menjalankan ulang notebook, training model di `src/train.py`, atau `pytest`, install dependensi lengkap pengembangan melalui `pip install -r requirements-dev.txt`.)*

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
