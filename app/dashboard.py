"""Streamlit dashboard for Retail Pharmacy Demand Forecasting & Stock Optimization."""

from __future__ import annotations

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


def inject_custom_css() -> None:
    """Apply consistent Navy/Blue/Sky/Slate styling and pill-tab navigation."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2.2rem;
            padding-bottom: 2.5rem;
        }
        .hero-banner {
            background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
            color: #FFFFFF;
            padding: 1.5rem 1.8rem;
            border-radius: 12px;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 14px rgba(30, 58, 138, 0.14);
        }
        .hero-title {
            font-size: 1.7rem;
            font-weight: 700;
            margin: 0 0 0.35rem 0;
            color: #FFFFFF;
        }
        .hero-subtitle {
            font-size: 0.98rem;
            margin: 0;
            color: #E0F2FE;
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #1E3A8A;
            border-radius: 10px;
            padding: 0.9rem 1rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
        }
        .kpi-label {
            font-size: 0.82rem;
            color: #475569;
            font-weight: 600;
            margin-bottom: 0.25rem;
        }
        .kpi-value {
            font-size: 1.45rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #64748B;
            margin-top: 0.25rem;
        }
        .insight-box {
            background: #F8FAFC;
            border-left: 4px solid #2563EB;
            border-radius: 8px;
            padding: 0.9rem 1.1rem;
            margin: 0.9rem 0 1.1rem 0;
            color: #1E293B;
            font-size: 0.93rem;
        }
        .status-banner {
            padding: 0.95rem 1.2rem;
            border-radius: 10px;
            font-weight: 600;
            margin: 0.8rem 0 1rem 0;
            color: #FFFFFF;
        }
        div[data-baseweb="tab-list"] {
            gap: 0.5rem;
            background-color: #F8FAFC;
            padding: 0.35rem;
            border-radius: 10px;
            border: 1px solid #E2E8F0;
        }
        button[data-baseweb="tab"] {
            border-radius: 8px;
            padding: 0.45rem 1rem;
            font-weight: 600;
            color: #334155;
            background-color: transparent;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background-color: #1E3A8A !important;
            color: #FFFFFF !important;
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


def render_kpi_card(label: str, value: str, sub: str = "", border_color: str = "#1E3A8A") -> None:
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


def main() -> None:
    inject_custom_css()
    daily_sales, daily_stock, model_metrics, test_predictions = load_dashboard_data()

    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-title">Optimasi Stok & Prediksi Permintaan Apotek</div>
            <p class="hero-subtitle">
                Pantau risiko kehabisan stok per lokasi, bandingkan ramalan permintaan harian dengan realisasi penjualan,
                dan hitung jumlah pemesanan ulang secara cepat untuk 25 obat fast-moving.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Sidebar Filters
    st.sidebar.header("Filter Dashboard")
    location = st.sidebar.selectbox(
        "Pilih Lokasi Penyimpanan",
        options=["Total Gabungan", "Apotek", "Gudang Obat 1"],
        index=0,
    )

    sku_options = (
        daily_sales[["DrugCode", "DrugName", "Unit"]]
        .drop_duplicates()
        .sort_values("DrugName")
        .reset_index(drop=True)
    )
    sku_labels = [f"{r['DrugName']} ({r['Unit']})" for _, r in sku_options.iterrows()]
    selected_label = st.sidebar.selectbox("Pilih Obat (SKU)", options=sku_labels, index=0)
    selected_idx = sku_labels.index(selected_label)
    selected_sku = sku_options.iloc[selected_idx]
    selected_code = str(selected_sku["DrugCode"])
    selected_name = str(selected_sku["DrugName"])
    selected_unit = str(selected_sku["Unit"])

    horizon_days = st.sidebar.selectbox(
        "Horizon Tampilan Grafik (Hari Terakhir)",
        options=[7, 14, 30, 90],
        index=2,
    )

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
        total_sku = len(snapshot_df)
        reorder_cnt = int((snapshot_df["status"] == "Perlu Pesan Ulang").sum())
        risk_cnt = int((snapshot_df["status"] == "Risiko Habis").sum())
        urgent_cnt = reorder_cnt + risk_cnt

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Total SKU Dipantau", f"{total_sku} Obat", f"Lokasi: {location}", "#1E3A8A")
        with c2:
            render_kpi_card("Perlu Pesan Ulang", f"{reorder_cnt} Obat", "Stok di bawah batas pesan ulang", "#F59E0B")
        with c3:
            render_kpi_card("Risiko Habis", f"{risk_cnt} Obat", "Stok menyentuh/di bawah safety stock", "#DC2626")
        with c4:
            render_kpi_card("Akurasi Model (WAPE)", "22,26% Mingguan", "Harian LightGBM L1: 51,56%", "#2563EB")

        st.markdown(
            f"""
            <div class="insight-box">
                <strong>Ringkasan Cepat ({location}):</strong> Saat ini terdapat <strong>{urgent_cnt} obat</strong> yang
                memerlukan perhatian pengadaan (<strong>{risk_cnt} Risiko Habis</strong> dan <strong>{reorder_cnt} Perlu Pesan Ulang</strong>).
                Sebagai acuan belanja stok, <strong>akurasi mingguan Ensemble (WAPE 22,26%)</strong> jauh lebih stabil
                dibandingkan akurasi harian (<strong>51,56%</strong>) karena permintaan harian apotek sangat fluktuatif
                (pembelian resep mendadak), sedangkan total kebutuhan per 7 hari jauh lebih konsisten.
            </div>
            """,
            unsafe_allow_html=True,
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
        sku_preds = (
            test_predictions[
                (test_predictions["DrugCode"] == selected_code) & (test_predictions["Unit"] == selected_unit)
            ]
            .sort_values("Date")
            .tail(horizon_days)
            .copy()
        )

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=sku_preds["Date"],
                y=sku_preds["actual_qty"],
                mode="lines+markers",
                name="Penjualan Aktual",
                line=dict(color="#1E3A8A", width=2.5),
                marker=dict(size=5),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sku_preds["Date"],
                y=sku_preds["lgbm_pred"],
                mode="lines",
                name="Prediksi LightGBM L1",
                line=dict(color="#2563EB", width=2.2),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sku_preds["Date"],
                y=sku_preds["baseline_pred"],
                mode="lines",
                name="Moving Average 28 (Baseline)",
                line=dict(color="#38BDF8", width=2, dash="dash"),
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
                    marker=dict(color="#64748B", size=10, symbol="x"),
                )
            )

        fig.update_layout(
            title=f"Perbandingan Penjualan Aktual vs Ramalan: {selected_name} ({selected_unit}) — {horizon_days} Hari Terakhir",
            xaxis_title="Tanggal",
            yaxis_title=f"Jumlah Terjual ({selected_unit})",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=20, r=20, t=60, b=20),
            plot_bgcolor="#FFFFFF",
        )
        st.plotly_chart(fig, width="stretch")

        sku_met = model_metrics[
            (model_metrics["scope"] == "per_sku")
            & (model_metrics["DrugCode"] == selected_code)
            & (model_metrics["Unit"] == selected_unit)
        ]
        lgbm_row = sku_met[sku_met["Model"] == "LightGBM L1"].iloc[0]
        base_row = sku_met[sku_met["Model"] != "LightGBM L1"].iloc[0]
        winner_model = "LightGBM L1" if float(lgbm_row["WAPE"]) < float(base_row["WAPE"]) else "Moving Average 28"

        m1, m2, m3 = st.columns(3)
        with m1:
            render_kpi_card("MAE (LightGBM L1)", f"{lgbm_row['MAE']:.2f} {selected_unit}", f"Baseline MA28: {base_row['MAE']:.2f}", "#1E3A8A")
        with m2:
            render_kpi_card("RMSE (LightGBM L1)", f"{lgbm_row['RMSE']:.2f} {selected_unit}", f"Baseline MA28: {base_row['RMSE']:.2f}", "#2563EB")
        with m3:
            render_kpi_card("WAPE (LightGBM L1)", f"{lgbm_row['WAPE']:.2f}%", f"Pemenang SKU ini: {winner_model} ({min(lgbm_row['WAPE'], base_row['WAPE']):.2f}%)", "#38BDF8")

    # TAB 3: Simulasi Pesan Ulang
    with tab3:
        sku_snap = snapshot_df[
            (snapshot_df["DrugCode"] == selected_code) & (snapshot_df["Unit"] == selected_unit)
        ].iloc[0]

        st.subheader(f"Simulasi Pengadaan: {selected_name} ({selected_unit}) — {location}")
        col_in1, col_in2, col_in3 = st.columns(3)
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

        status_color = {
            "Risiko Habis": "#DC2626",
            "Perlu Pesan Ulang": "#F59E0B",
            "Aman": "#10B981",
        }[str(sim_res["status"])]

        st.markdown(
            f"""
            <div class="status-banner" style="background-color: {status_color};">
                Status Stok Simulasi: {sim_res['status']}
            </div>
            """,
            unsafe_allow_html=True,
        )

        s1, s2, s3, s4 = st.columns(4)
        with s1:
            render_kpi_card("Safety Stock", f"{sim_res['safety_stock']:,.1f} {selected_unit}", f"Target layanan {service_label.split()[0]}", "#1E3A8A")
        with s2:
            render_kpi_card("Reorder Point", f"{sim_res['reorder_point']:,.1f} {selected_unit}", f"Termasuk lead time {lead_time} hari", "#2563EB")
        with s3:
            doi_str = "N/A" if sim_res["days_of_inventory"] is None else f"{sim_res['days_of_inventory']:.1f} Hari"
            render_kpi_card("Days of Inventory", doi_str, f"Rata-rata jual {sku_snap['avg_daily_demand']:.1f} {selected_unit}/hari", "#38BDF8")
        with s4:
            render_kpi_card("Saran Jumlah Pesan", f"{sim_res['suggested_order_qty']:,} {selected_unit}", "Target kecukupan stok 7 hari", status_color)

        st.markdown(
            f"""
            <div class="insight-box">
                Dengan rata-rata penjualan <strong>{sku_snap['avg_daily_demand']:.1f} {selected_unit}/hari</strong> dan waktu tunggu supplier
                <strong>{lead_time} hari</strong>, apotek sebaiknya selalu menyimpan cadangan pengaman minimal
                <strong>{sim_res['safety_stock']:,.1f} {selected_unit}</strong> dan segera melakukan pemesanan ulang saat stok
                menyentuh <strong>{sim_res['reorder_point']:,.1f} {selected_unit}</strong>. Pada posisi stok simulasi saat ini
                (<strong>{sim_stock:,.0f} {selected_unit}</strong>), status stok berada pada kondisi
                <strong>{sim_res['status']}</strong> dengan rekomendasi pemesanan sebanyak
                <strong>{sim_res['suggested_order_qty']:,} {selected_unit}</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()
