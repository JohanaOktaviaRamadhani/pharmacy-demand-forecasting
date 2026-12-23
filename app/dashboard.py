"""Streamlit dashboard for Retail Pharmacy Demand Forecasting & Stock Optimization."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.inventory import build_inventory_snapshot, calculate_inventory_metrics

st.set_page_config(
    page_title="Optimasi Stok & Prediksi Permintaan Apotek",
    layout="wide",
    initial_sidebar_state="expanded",
)

SERVICE_LEVEL_MAP = {
    "90% (Standar)": 1.28,
    "95% (Direkomendasikan)": 1.65,
    "99% (Sangat Ketat)": 2.33,
}

# Palet warna konsisten (Merah khusus Risiko Habis, Amber Perlu Pesan Ulang, Hijau Aman)
COLOR_NAVY = "#1E3A8A"
COLOR_BLUE = "#2563EB"
COLOR_SKY = "#38BDF8"
COLOR_SLATE = "#64748B"
COLOR_SAFE = "#10B981"
COLOR_WARN = "#F59E0B"
COLOR_RISK = "#DC2626"

STATUS_COLOR_MAP = {
    "Risiko Habis": COLOR_RISK,
    "Perlu Pesan Ulang": COLOR_WARN,
    "Aman": COLOR_SAFE,
}


def inject_custom_css() -> None:
    """Apply consistent Navy/Blue/Sky/Slate styling and pill-tab navigation."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #FFFFFF;
            color: #0F172A;
        }
        section[data-testid="stSidebar"] {
            background-color: #F8FAFC;
            border-right: 1px solid #E2E8F0;
        }
        .block-container {
            padding-top: 3.2rem;
            padding-bottom: 2.5rem;
        }
        .hero-banner {
            background: linear-gradient(135deg, #1E3A8A 0%, #1D4ED8 60%, #0284C7 100%);
            color: #FFFFFF;
            padding: 1.55rem 1.85rem;
            border-radius: 14px;
            margin-top: 0.5rem;
            margin-bottom: 1.3rem;
            box-shadow: 0 4px 16px rgba(30, 58, 138, 0.14);
        }
        .hero-title {
            font-size: 1.75rem;
            font-weight: 800;
            margin: 0 0 0.4rem 0;
            color: #FFFFFF;
            letter-spacing: -0.02em;
        }
        .hero-subtitle {
            font-size: 0.96rem;
            margin: 0 0 0.85rem 0;
            color: #E0F2FE;
            line-height: 1.55;
            max-width: 900px;
        }
        .hero-badge {
            display: inline-block;
            background-color: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.34);
            color: #FFFFFF;
            font-size: 0.78rem;
            font-weight: 600;
            padding: 0.24rem 0.75rem;
            border-radius: 999px;
            margin-right: 0.4rem;
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #1E3A8A;
            border-radius: 12px;
            padding: 0.95rem 1.1rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
            height: 100%;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 14px rgba(30, 58, 138, 0.08);
        }
        .kpi-label {
            font-size: 0.82rem;
            color: #475569;
            font-weight: 600;
            margin-bottom: 0.25rem;
        }
        .kpi-value {
            font-size: 1.48rem;
            font-weight: 800;
            color: #0F172A;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #64748B;
            margin-top: 0.28rem;
        }
        .section-intro {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #38BDF8;
            border-radius: 10px;
            padding: 11px 15px;
            margin-bottom: 1.1rem;
            color: #334155;
            font-size: 0.92rem;
            line-height: 1.5;
        }
        .insight-box {
            background: #F0F9FF;
            border: 1px solid #BAE6FD;
            border-left: 5px solid #0284C7;
            border-radius: 10px;
            padding: 0.95rem 1.2rem;
            margin: 1rem 0 1.2rem 0;
            color: #0F172A;
            font-size: 0.93rem;
            line-height: 1.6;
        }
        .insight-box strong.title {
            color: #1E3A8A;
        }
        .status-banner {
            padding: 1rem 1.25rem;
            border-radius: 10px;
            margin: 0.8rem 0 1.1rem 0;
            color: #FFFFFF;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
        }
        .status-banner-title {
            font-size: 1.05rem;
            font-weight: 700;
            margin-bottom: 0.15rem;
        }
        .status-banner-desc {
            font-size: 0.88rem;
            opacity: 0.95;
        }
        .sidebar-guide {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 3px solid #1E3A8A;
            border-radius: 8px;
            padding: 10px 12px;
            font-size: 0.84rem;
            color: #334155;
            line-height: 1.55;
            margin-bottom: 0.75rem;
        }
        .section-heading {
            font-size: 1.05rem;
            font-weight: 700;
            color: #0F172A;
            margin: 1.1rem 0 0.2rem 0;
        }
        /* Navigasi Tab (Pill Bar) */
        div[data-baseweb="tab-list"] {
            gap: 0.5rem;
            background-color: #EFF6FF;
            padding: 6px;
            border-radius: 12px;
            border: 1px solid #BFDBFE;
            margin-bottom: 1.15rem;
        }
        button[data-baseweb="tab"] {
            border-radius: 8px;
            padding: 9px 18px;
            font-size: 0.93rem;
            font-weight: 600;
            color: #1E3A8A;
            background-color: transparent;
            border: none !important;
            transition: all 0.2s ease;
        }
        button[data-baseweb="tab"]:hover {
            background-color: #DBEAFE;
            color: #1E3A8A;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background-color: #1E3A8A !important;
            color: #FFFFFF !important;
            font-weight: 700;
            box-shadow: 0 2px 6px rgba(30, 58, 138, 0.24);
        }
        div[data-baseweb="tab-highlight"],
        div[data-baseweb="tab-border"] {
            display: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data
def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load processed sales, stock, model metrics, and test predictions."""
    daily_sales = pd.read_csv(ROOT / "data/processed/daily_sales_top_skus.csv", parse_dates=["Date"])
    daily_stock = pd.read_csv(ROOT / "data/processed/daily_stock_by_warehouse.csv", parse_dates=["Date"])
    model_metrics = pd.read_csv(ROOT / "models/model_metrics.csv")
    test_predictions = pd.read_csv(ROOT / "models/test_predictions.csv", parse_dates=["Date"])
    return daily_sales, daily_stock, model_metrics, test_predictions


def render_kpi_card(label: str, value: str, sub: str = "", border_color: str = COLOR_NAVY) -> None:
    """Render a styled KPI card."""
    st.markdown(
        f"""
        <div class="kpi-card" style="border-top-color: {border_color};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_status_cell(val: str) -> str:
    """Color-code stock status cells strictly by semantic meaning."""
    if val == "Risiko Habis":
        return "background-color: #FEE2E2; color: #DC2626; font-weight: 700;"
    if val == "Perlu Pesan Ulang":
        return "background-color: #FEF3C7; color: #B45309; font-weight: 700;"
    if val == "Aman":
        return "background-color: #D1FAE5; color: #047857; font-weight: 700;"
    return ""


def get_model_wape_summary(model_metrics: pd.DataFrame) -> tuple[str, str]:
    """Read daily LightGBM L1 WAPE and weekly Ensemble WAPE dynamically with safe fallbacks."""
    daily_str = "51,56%"
    weekly_str = "22,26%"

    overall = model_metrics[model_metrics["scope"] == "overall"]
    lgbm_row = overall[overall["Model"] == "LightGBM L1"]
    if not lgbm_row.empty:
        daily_str = f"{float(lgbm_row['WAPE'].iloc[0]):.2f}%".replace(".", ",")

    meta_path = ROOT / "models/model_metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for item in meta.get("overall_weekly_metrics", []):
            if str(item.get("Model", "")).startswith("Ensemble"):
                weekly_str = f"{float(item['WAPE']):.2f}%".replace(".", ",")
                break

    return daily_str, weekly_str


def main() -> None:
    inject_custom_css()
    daily_sales, daily_stock, model_metrics, test_predictions = load_dashboard_data()
    daily_wape_str, weekly_wape_str = get_model_wape_summary(model_metrics)

    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-title">Optimasi Stok & Prediksi Permintaan Apotek</div>
            <p class="hero-subtitle">
                Pantau risiko kehabisan stok per lokasi, bandingkan ramalan permintaan terhadap realisasi penjualan harian,
                dan hitung jumlah pemesanan ulang secara cepat untuk 25 obat fast-moving.
            </p>
            <span class="hero-badge">Top 25 SKU Fast-Moving</span>
            <span class="hero-badge">Data 2023–2025</span>
            <span class="hero-badge">WAPE Mingguan {weekly_wape_str}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Sidebar
    st.sidebar.markdown("### Panduan Singkat")
    st.sidebar.markdown(
        """
        <div class="sidebar-guide">
            <b>1. Ringkasan Risiko Stok</b><br>Pantau status seluruh 25 obat & prioritas belanja.<br><br>
            <b>2. Ramalan vs Aktual</b><br>Bandingkan tebakan sistem dengan penjualan nyata.<br><br>
            <b>3. Simulasi Pesan Ulang</b><br>Hitung batas aman & saran jumlah order supplier.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.markdown("---")
    st.sidebar.header("Filter Dashboard")

    location = st.sidebar.selectbox(
        "Pilih Lokasi Penyimpanan",
        options=["Total Gabungan", "Apotek", "Gudang Obat 1"],
        index=0,
        help="Memengaruhi Tab 1 (Ringkasan Risiko Stok) dan Tab 3 (Simulasi Pesan Ulang).",
    )
    st.sidebar.caption("• **Lokasi** berlaku di **Tab 1 & Tab 3**.")

    sku_options = (
        daily_sales[["DrugCode", "DrugName", "Unit"]]
        .drop_duplicates()
        .sort_values("DrugName")
        .reset_index(drop=True)
    )
    sku_labels = [f"{r['DrugName']} ({r['Unit']})" for _, r in sku_options.iterrows()]
    selected_label = st.sidebar.selectbox(
        "Pilih Obat (SKU)",
        options=sku_labels,
        index=0,
        help="Memengaruhi Tab 2 (Ramalan vs Aktual) dan Tab 3 (Simulasi Pesan Ulang).",
    )
    st.sidebar.caption("• **Obat** berlaku di **Tab 2 & Tab 3**.")
    selected_idx = sku_labels.index(selected_label)
    selected_sku = sku_options.iloc[selected_idx]
    selected_code = str(selected_sku["DrugCode"])
    selected_name = str(selected_sku["DrugName"])
    selected_unit = str(selected_sku["Unit"])

    horizon_days = st.sidebar.selectbox(
        "Horizon Tampilan Grafik (Hari Terakhir)",
        options=[7, 14, 30, 90],
        index=2,
        help="Memengaruhi Tab 2 untuk mengatur rentang hari yang ditampilkan pada grafik.",
    )
    st.sidebar.caption("• **Horizon Grafik** berlaku di **Tab 2**.")

    snapshot_df = build_inventory_snapshot(daily_stock, daily_sales, location=location)

    tab1, tab2, tab3 = st.tabs(
        [
            "1. Ringkasan Risiko Stok",
            "2. Ramalan vs Aktual",
            "3. Simulasi Pesan Ulang",
        ]
    )

    # TAB 1: Ringkasan Risiko Stok
    with tab1:
        st.markdown(
            """
            <div class="section-intro">
                <b>Ringkasan Risiko Stok:</b> Gambaran kesehatan stok 25 obat fast-moving di lokasi terpilih
                untuk membantu menentukan barang mana yang paling mendesak segera dipesan ulang.
            </div>
            """,
            unsafe_allow_html=True,
        )
        total_sku = len(snapshot_df)
        reorder_cnt = int((snapshot_df["status"] == "Perlu Pesan Ulang").sum())
        risk_cnt = int((snapshot_df["status"] == "Risiko Habis").sum())
        safe_cnt = int((snapshot_df["status"] == "Aman").sum())
        urgent_cnt = reorder_cnt + risk_cnt

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Total SKU Dipantau", f"{total_sku} Obat", f"Lokasi: {location}", COLOR_NAVY)
        with c2:
            render_kpi_card("Perlu Pesan Ulang", f"{reorder_cnt} Obat", "Stok di bawah batas pesan ulang", COLOR_WARN)
        with c3:
            render_kpi_card("Risiko Habis", f"{risk_cnt} Obat", "Menyentuh/di bawah safety stock", COLOR_RISK)
        with c4:
            render_kpi_card("Akurasi Model (WAPE)", f"{weekly_wape_str} Mingguan", f"Harian LightGBM L1: {daily_wape_str}", COLOR_BLUE)

        st.markdown(
            f"""
            <div class="insight-box">
                <strong class="title">Ringkasan Cepat ({location}):</strong> Saat ini terdapat <strong>{urgent_cnt} obat</strong> yang
                memerlukan perhatian pengadaan (<strong>{risk_cnt} Risiko Habis</strong> dan <strong>{reorder_cnt} Perlu Pesan Ulang</strong>),
                sementara <strong>{safe_cnt} obat</strong> berada dalam kondisi aman.
                Untuk acuan belanja stok, <strong>akurasi mingguan Ensemble (WAPE {weekly_wape_str})</strong> jauh lebih stabil
                dibandingkan akurasi harian (<strong>{daily_wape_str}</strong>) karena permintaan harian apotek cenderung fluktuatif,
                sedangkan total kebutuhan per 7 hari lebih konsisten.
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Visualisasi Ringkas Tab 1: Donut Status + Top 10 Ketahanan Stok Terpendek
        col_donut, col_doi = st.columns([1, 1.6], gap="large")
        with col_donut:
            status_order = ["Risiko Habis", "Perlu Pesan Ulang", "Aman"]
            status_counts = [
                int((snapshot_df["status"] == s).sum()) for s in status_order
            ]
            fig_donut = go.Figure(
                data=[
                    go.Pie(
                        labels=status_order,
                        values=status_counts,
                        hole=0.58,
                        marker=dict(colors=[COLOR_RISK, COLOR_WARN, COLOR_SAFE]),
                        textinfo="value",
                        textposition="inside",
                        insidetextfont=dict(color="#FFFFFF", size=13),
                        sort=False,
                        hovertemplate="%{label}: <b>%{value} obat</b> (%{percent})<extra></extra>",
                    )
                ]
            )
            fig_donut.update_layout(
                title=f"Proporsi Status Stok ({location})",
                showlegend=True,
                legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5),
                height=320,
                margin=dict(l=10, r=10, t=55, b=45),
                annotations=[
                    dict(
                        text=f"<b>{urgent_cnt}</b><br><span style='font-size:11px;color:#64748B;'>Mendesak</span>",
                        x=0.5,
                        y=0.5,
                        font_size=20,
                        showarrow=False,
                    )
                ],
            )
            st.plotly_chart(fig_donut, use_container_width=True)

        with col_doi:
            doi_df = snapshot_df.dropna(subset=["days_of_inventory"]).sort_values("days_of_inventory").head(10).copy()
            doi_df["label"] = doi_df["DrugName"] + " (" + doi_df["Unit"] + ")"
            doi_df = doi_df.sort_values("days_of_inventory", ascending=False)
            bar_colors = [STATUS_COLOR_MAP.get(s, COLOR_BLUE) for s in doi_df["status"]]

            fig_doi = go.Figure(
                go.Bar(
                    x=doi_df["days_of_inventory"],
                    y=doi_df["label"],
                    orientation="h",
                    marker_color=bar_colors,
                    text=doi_df["days_of_inventory"].apply(lambda v: f"{v:.1f} hari"),
                    textposition="outside",
                    hovertemplate="%{y}<br>Ketahanan Stok: <b>%{x:.1f} hari</b><extra></extra>",
                )
            )
            fig_doi.update_layout(
                title="10 Obat dengan Ketahanan Stok Terpendek",
                xaxis_title="Perkiraan Ketahanan Stok (Hari)",
                yaxis_title="",
                height=310,
                margin=dict(l=10, r=55, t=50, b=35),
                plot_bgcolor="#FFFFFF",
                xaxis=dict(gridcolor="#E2E8F0", range=[0, max(doi_df["days_of_inventory"].max() * 1.25, 5)]),
            )
            st.plotly_chart(fig_doi, use_container_width=True)

        st.markdown('<div class="section-heading">Daftar Prioritas Stok Seluruh Obat</div>', unsafe_allow_html=True)
        st.caption(
            "Diurutkan dari status paling mendesak (merah = Risiko Habis, kuning = Perlu Pesan Ulang, hijau = Aman). "
            "Gunakan kolom **Saran Pesan** sebagai acuan jumlah belanja."
        )

        display_cols = {
            "DrugName": "Nama Obat",
            "Unit": "Satuan",
            "current_stock": "Stok Saat Ini",
            "avg_daily_demand": "Rata-Rata Jual/Hari",
            "safety_stock": "Safety Stock",
            "reorder_point": "Batas Pesan Ulang",
            "days_of_inventory": "Ketahanan Stok (Hari)",
            "suggested_order_qty": "Saran Pesan",
            "status": "Status Stok",
        }
        table_df = snapshot_df[list(display_cols.keys())].rename(columns=display_cols)
        table_df["Ketahanan Stok (Hari)"] = table_df["Ketahanan Stok (Hari)"].apply(
            lambda v: "N/A" if pd.isna(v) else f"{v:.1f}"
        )
        styled_table = table_df.style.map(style_status_cell, subset=["Status Stok"]).format(
            {
                "Stok Saat Ini": "{:,.0f}",
                "Rata-Rata Jual/Hari": "{:,.1f}",
                "Safety Stock": "{:,.1f}",
                "Batas Pesan Ulang": "{:,.1f}",
                "Saran Pesan": "{:,.0f}",
            }
        )
        st.dataframe(styled_table, use_container_width=True, hide_index=True)

    # TAB 2: Ramalan vs Aktual
    with tab2:
        st.markdown(
            """
            <div class="section-intro">
                <b>Ramalan vs Aktual:</b> Bandingkan prediksi penjualan (LightGBM L1 dan Moving Average 28) terhadap
                realisasi kasir harian untuk menilai seberapa cocok model pada obat yang sedang dipilih.
            </div>
            """,
            unsafe_allow_html=True,
        )
        sku_preds = (
            test_predictions[
                (test_predictions["DrugCode"] == selected_code) & (test_predictions["Unit"] == selected_unit)
            ]
            .sort_values("Date")
            .tail(horizon_days)
            .copy()
        )
        show_ensemble = st.checkbox(
            "Tampilkan garis Ensemble (gabungan 50% LightGBM L1 + 50% MA28)",
            value=False,
        )

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=sku_preds["Date"],
                y=sku_preds["actual_qty"],
                mode="lines+markers",
                name="Penjualan Aktual",
                line=dict(color=COLOR_NAVY, width=2.6),
                marker=dict(size=6, color=COLOR_NAVY),
                hovertemplate="Aktual: <b>%{y:.0f} " + selected_unit + "</b><extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sku_preds["Date"],
                y=sku_preds["lgbm_pred"],
                mode="lines",
                name="Prediksi LightGBM L1",
                line=dict(color=COLOR_BLUE, width=2.2),
                hovertemplate="LightGBM L1: <b>%{y:.1f} " + selected_unit + "</b><extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sku_preds["Date"],
                y=sku_preds["baseline_pred"],
                mode="lines",
                name="Moving Average 28 (Baseline)",
                line=dict(color=COLOR_SKY, width=2.2, dash="dash"),
                hovertemplate="MA28: <b>%{y:.1f} " + selected_unit + "</b><extra></extra>",
            )
        )
        if show_ensemble:
            ens_series = 0.5 * sku_preds["baseline_pred"] + 0.5 * sku_preds["lgbm_pred"]
            fig.add_trace(
                go.Scatter(
                    x=sku_preds["Date"],
                    y=ens_series,
                    mode="lines",
                    name="Ensemble (50/50)",
                    line=dict(color=COLOR_SAFE, width=2.2, dash="dot"),
                    hovertemplate="Ensemble: <b>%{y:.1f} " + selected_unit + "</b><extra></extra>",
                )
            )

        closed_pts = sku_preds[sku_preds["is_closed"] == 1]
        if not closed_pts.empty:
            fig.add_trace(
                go.Scatter(
                    x=closed_pts["Date"],
                    y=closed_pts["actual_qty"],
                    mode="markers",
                    name="Hari Tutup Apotek",
                    marker=dict(color=COLOR_SLATE, size=10, symbol="x"),
                    hovertemplate="Hari Tutup Apotek<extra></extra>",
                )
            )

        fig.update_layout(
            title=f"Penjualan Aktual vs Ramalan: {selected_name} ({selected_unit}) ({horizon_days} Hari Terakhir)",
            xaxis_title="Tanggal",
            yaxis_title=f"Jumlah Terjual ({selected_unit})",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=20, r=20, t=65, b=25),
            height=410,
            plot_bgcolor="#FFFFFF",
            xaxis=dict(gridcolor="#F1F5F9"),
            yaxis=dict(gridcolor="#E2E8F0"),
        )
        st.plotly_chart(fig, use_container_width=True)

        sku_met = model_metrics[
            (model_metrics["scope"] == "per_sku")
            & (model_metrics["DrugCode"] == selected_code)
            & (model_metrics["Unit"] == selected_unit)
        ]
        lgbm_row = sku_met[sku_met["Model"] == "LightGBM L1"].iloc[0]
        base_row = sku_met[sku_met["Model"] != "LightGBM L1"].iloc[0]
        winner_model = "LightGBM L1" if float(lgbm_row["WAPE"]) < float(base_row["WAPE"]) else "Moving Average 28"
        winner_wape = min(float(lgbm_row["WAPE"]), float(base_row["WAPE"]))

        st.markdown('<div class="section-heading">Ukuran Keakuratan Ramalan untuk Obat Ini</div>', unsafe_allow_html=True)
        st.caption(
            "Mengukur seberapa jauh selisih perkiraan sistem dibanding penjualan nyata sepanjang data uji 2025. Semakin kecil angkanya, semakin akurat."
        )
        m1, m2, m3 = st.columns(3)
        with m1:
            render_kpi_card(
                "Rata-Rata Selisih Harian (MAE)",
                f"{lgbm_row['MAE']:.2f} {selected_unit}",
                f"Meleset ±{lgbm_row['MAE']:.1f} {selected_unit}/hari (MA28: {base_row['MAE']:.2f})",
                COLOR_NAVY,
            )
        with m2:
            render_kpi_card(
                "Kepekaan Lonjakan (RMSE)",
                f"{lgbm_row['RMSE']:.2f} {selected_unit}",
                f"Lebih sensitif saat ada pembelian besar (MA28: {base_row['RMSE']:.2f})",
                COLOR_BLUE,
            )
        with m3:
            render_kpi_card(
                "Persentase Kesalahan Total (WAPE)",
                f"{lgbm_row['WAPE']:.2f}%",
                f"Pemenang di obat ini: {winner_model} ({winner_wape:.2f}%)",
                COLOR_SKY,
            )

        st.markdown(
            f"""
            <div class="insight-box">
                <strong class="title">Catatan Pembacaan ({selected_name}):</strong> Pada data uji 2025, model yang paling akurat untuk obat ini adalah
                <strong>{winner_model}</strong> dengan WAPE harian <strong>{winner_wape:.2f}%</strong>. Jika grafik terlihat melompat tajam antar hari
                (umumnya karena pembelian per strip/resep sekaligus), gunakan metrik mingguan di Tab 1 dan <em>Safety Stock</em> di Tab 3 sebagai pengaman utama.
            </div>
            """,
            unsafe_allow_html=True,
        )

    # TAB 3: Simulasi Pesan Ulang
    with tab3:
        st.markdown(
            """
            <div class="section-intro">
                <b>Simulasi Pesan Ulang:</b> Ubah lama pengiriman supplier, target ketersediaan stok, dan saldo stok di rak/gudang
                untuk menghitung batas aman serta rekomendasi jumlah pemesanan dalam satuan asli obat.
            </div>
            """,
            unsafe_allow_html=True,
        )
        sku_snap = snapshot_df[
            (snapshot_df["DrugCode"] == selected_code) & (snapshot_df["Unit"] == selected_unit)
        ].iloc[0]

        st.markdown(f'<div class="section-heading">Pengaturan Simulasi: {selected_name} ({selected_unit}) di {location}</div>', unsafe_allow_html=True)
        with st.container(border=True):
            col_in1, col_in2, col_in3 = st.columns(3, gap="medium")
            with col_in1:
                lead_time = st.slider("Lead Time Pengiriman Supplier (Hari)", min_value=1, max_value=14, value=3)
            with col_in2:
                service_label = st.selectbox("Target Ketersediaan Layanan", options=list(SERVICE_LEVEL_MAP.keys()), index=1)
                z_val = SERVICE_LEVEL_MAP[service_label]
            with col_in3:
                default_stock = float(sku_snap["current_stock"])
                sim_stock = st.number_input(
                    f"Stok Saat Ini ({selected_unit})",
                    value=default_stock,
                    step=1.0,
                )

        sim_res = calculate_inventory_metrics(
            avg_daily_demand=float(sku_snap["avg_daily_demand"]),
            demand_std=float(sku_snap["demand_std"]),
            current_stock=sim_stock,
            lead_time_days=lead_time,
            service_level_z=z_val,
            cover_days=7,
        )

        status_color = STATUS_COLOR_MAP[str(sim_res["status"])]
        status_desc = {
            "Risiko Habis": "Stok menyentuh atau berada di bawah batas pengaman (Safety Stock). Disarankan segera melakukan pemesanan darurat.",
            "Perlu Pesan Ulang": "Stok sudah melewati batas pesan ulang (Reorder Point). Jadwalkan pemesanan ke supplier sebelum stok menipis.",
            "Aman": "Persediaan saat ini masih berada di atas batas pesan ulang. Belum perlu melakukan pemesanan tambahan.",
        }[str(sim_res["status"])]

        st.markdown(
            f"""
            <div class="status-banner" style="background-color: {status_color};">
                <div class="status-banner-title">Status Stok Simulasi: {sim_res['status']}</div>
                <div class="status-banner-desc">{status_desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        s1, s2, s3, s4 = st.columns(4)
        with s1:
            render_kpi_card("Safety Stock (Pengaman)", f"{sim_res['safety_stock']:,.1f} {selected_unit}", f"Cadangan target {service_label.split()[0]}", COLOR_NAVY)
        with s2:
            render_kpi_card("Reorder Point (Batas Pesan)", f"{sim_res['reorder_point']:,.1f} {selected_unit}", f"Lead time {lead_time} hari", COLOR_BLUE)
        with s3:
            doi_str = "N/A" if sim_res["days_of_inventory"] is None else f"{sim_res['days_of_inventory']:.1f} Hari"
            render_kpi_card("Ketahanan Stok (DOI)", doi_str, f"Rata-rata {sku_snap['avg_daily_demand']:.1f} {selected_unit}/hari", COLOR_SKY)
        with s4:
            render_kpi_card("Saran Jumlah Pesan", f"{sim_res['suggested_order_qty']:,} {selected_unit}", "Cukup untuk 7 hari + cadangan", status_color)

        # Visualisasi Posisi Stok vs Safety Stock & Reorder Point
        bar_vals = [
            float(sim_res["safety_stock"]),
            float(sim_res["reorder_point"]),
            max(0.0, float(sim_stock)),
        ]
        bar_labels = [
            "Safety Stock<br>(Batas Pengaman)",
            "Reorder Point<br>(Batas Pesan Ulang)",
            "Stok Simulasi<br>Saat Ini",
        ]
        fig_pos = go.Figure(
            go.Bar(
                x=bar_labels,
                y=bar_vals,
                marker_color=[COLOR_RISK, COLOR_WARN, status_color],
                text=[f"{v:,.1f} {selected_unit}" for v in bar_vals],
                textposition="outside",
                hovertemplate="%{x}: <b>%{y:,.1f} " + selected_unit + "</b><extra></extra>",
            )
        )
        fig_pos.update_layout(
            title=f"Posisi Stok Saat Ini vs Ambang Batas ({selected_name})",
            yaxis_title=f"Jumlah ({selected_unit})",
            xaxis_title="",
            height=300,
            margin=dict(l=20, r=20, t=55, b=20),
            plot_bgcolor="#FFFFFF",
            yaxis=dict(gridcolor="#E2E8F0", range=[0, max(max(bar_vals) * 1.28, 10)]),
        )
        st.plotly_chart(fig_pos, use_container_width=True)

        st.markdown(
            f"""
            <div class="insight-box">
                <strong class="title">Rekomendasi Pengadaan:</strong> Dengan rata-rata penjualan <strong>{sku_snap['avg_daily_demand']:.1f} {selected_unit}/hari</strong>
                dan waktu tunggu supplier <strong>{lead_time} hari</strong>, apotek sebaiknya menyimpan cadangan pengaman minimal
                <strong>{sim_res['safety_stock']:,.1f} {selected_unit}</strong> dan segera memesan ulang saat stok menyentuh
                <strong>{sim_res['reorder_point']:,.1f} {selected_unit}</strong>. Pada posisi stok simulasi
                (<strong>{sim_stock:,.0f} {selected_unit}</strong>), status berada pada kondisi <strong>{sim_res['status']}</strong>
                dengan saran pemesanan sebanyak <strong>{sim_res['suggested_order_qty']:,} {selected_unit}</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()