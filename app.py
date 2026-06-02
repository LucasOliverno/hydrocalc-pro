"""
HydroCalc Pro — Professional Hydraulic Pump System Calculator
"""
from __future__ import annotations
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from hydraulics import calculate_all, system_curve
from pumps import fit_pump_curve, pump_head, compare_pumps
from npsh import calculate_npsha, cavitation_status
from pdf_report import generate_pdf_report
from services.gemini_report import generate_technical_report
from utils import (
    MATERIAL_ROUGHNESS as ROUGHNESS_DB,
    water_properties,
    ft_to_m, m_to_ft,
    inch_to_m, m_to_inch,
    gpm_to_m3h, m3h_to_gpm,
    psi_to_pa,
    bar_to_pa,
    mm_to_m,
)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="HydroCalc Pro",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
st.session_state.setdefault("pumps", [
    {
        "name":       "Bomba A — KSB Etanorm 100-080-200",
        "Q_points":   [0, 40, 80, 120, 160, 200, 240],
        "H_points":   [80, 79, 76, 70,  60,  44,  20],
        "eff_points": [0,  42, 60, 70,  72,  65,  45],
        "NPSHr":      4.5,
    },
    {
        "name":       "Bomba B — Grundfos NK 100-315",
        "Q_points":   [0, 40, 80, 120, 160, 200, 240],
        "H_points":   [70, 69, 66, 62,  55,  44,  28],
        "eff_points": [0,  38, 57, 70,  76,  72,  58],
        "NPSHr":      3.8,
    },
])
st.session_state.setdefault("pdf_bytes", None)
st.session_state.setdefault("ai_report", None)
st.session_state.setdefault("ai_report_error", None)


# ══════════════════════════════════════════════════════════════════════════════
# CACHING
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=60)
def cached_calculate(Q_m3h, D, L, epsilon, K_minor, rho, mu, H_static):
    return calculate_all(Q_m3h, D, L, epsilon, K_minor, rho, mu, H_static)

@st.cache_data(ttl=60)
def cached_npsha(P_atm, rho, z_suc, hf_suc, P_v):
    return calculate_npsha(P_atm, rho, z_suc, hf_suc, P_v)


# ══════════════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════════════
st.title(":material/water_pump: HydroCalc Pro")
st.caption(
    "Sistema profissional de cálculo hidráulico industrial · "
    "Darcy-Weisbach · Swamee-Jain · NPSH · Curva do sistema · v1.0"
)
st.divider()


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR  ── todos os parâmetros de entrada
# ══════════════════════════════════════════════════════════════════════════════
# Como mudar os inputs:
#   Cada widget abaixo tem um parâmetro  value=  que define o valor padrão.
#   Altere esse valor para ajustar o ponto de partida da simulação.
#   Exemplo:  value=150.0  →  value=200.0  muda a vazão padrão para 200 m³/h.
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.title("Parâmetros")

    # ── Sistema de unidades ──────────────────────────────────────────────────
    unit_sys = st.segmented_control(
        "Unidades",
        options=["SI (m, m³/h)", "Imperial (ft, GPM)"],
        default="SI (m, m³/h)",
    )
    imperial = unit_sys == "Imperial (ft, GPM)"

    # ── Tubulação ────────────────────────────────────────────────────────────
    st.subheader(":material/plumbing: Tubulação")

    if imperial:
        D_in = st.number_input(
            "Diâmetro interno (in)",
            min_value=0.25, max_value=120.0,
            value=6.065,           # ← valor padrão: 6.065 in ≈ 154 mm
            step=0.1, format="%.3f",
        )
        D = inch_to_m(D_in)
        L_ft = st.number_input(
            "Comprimento (ft)",
            min_value=1.0, max_value=100_000.0,
            value=1476.4,          # ← valor padrão: 1476 ft ≈ 450 m
            step=10.0,
        )
        L = ft_to_m(L_ft)
    else:
        D_mm = st.number_input(
            "Diâmetro interno (mm)",
            min_value=10.0, max_value=3000.0,
            value=154.0,           # ← valor padrão: 154 mm (DN150)
            step=1.0, format="%.1f",
        )
        D = mm_to_m(D_mm)
        L = st.number_input(
            "Comprimento (m)",
            min_value=1.0, max_value=100_000.0,
            value=450.0,           # ← valor padrão: 450 m
            step=5.0,
        )

    material = st.selectbox(
        "Material",
        list(ROUGHNESS_DB.keys()),
        index=0,                   # ← índice na lista: 0 = Aço comercial
    )
    if ROUGHNESS_DB[material] is None:
        eps_mm = st.number_input(
            "Rugosidade ε (mm)",
            min_value=0.0001, max_value=20.0,
            value=0.045,           # ← valor padrão personalizado
            format="%.4f",
        )
        epsilon = mm_to_m(eps_mm)
    else:
        epsilon = ROUGHNESS_DB[material]
        st.caption(f"ε = {epsilon*1000:.5f} mm")

    K_minor = st.number_input(
        "Perdas localizadas ΣK",
        min_value=0.0, max_value=500.0,
        value=5.0,                 # ← valor padrão: 5.0
        step=0.5,
        help="Soma dos coeficientes K de válvulas, cotovelos e demais singularidades.",
    )

    # ── Fluido ───────────────────────────────────────────────────────────────
    st.subheader(":material/water_drop: Fluido")

    fluid_opt = st.selectbox(
        "Tipo de fluido",
        ["Água — automático", "Personalizado"],
        index=0,                   # ← 0 = Água automático
    )

    if fluid_opt.startswith("Água"):
        T_c = st.slider(
            "Temperatura (°C)",
            min_value=0, max_value=100,
            value=20,              # ← valor padrão: 20 °C
        )
        wp  = water_properties(T_c)
        rho, mu, P_v = wp["rho"], wp["mu"], wp["P_vapor"]
        st.caption(
            f"ρ = {rho:.2f} kg/m³  ·  "
            f"μ = {mu*1000:.4f} mPa·s  ·  "
            f"Pv = {P_v:.0f} Pa"
        )
    else:
        rho = st.number_input("Densidade ρ (kg/m³)",  value=1000.0, min_value=100.0)
        mu  = st.number_input("Viscosidade μ (mPa·s)", value=1.0,    min_value=0.001, format="%.4f") / 1000.0
        P_v = st.number_input("Pressão de vapor (Pa)", value=2338.0, min_value=0.0)

    # ── Operação ─────────────────────────────────────────────────────────────
    st.subheader(":material/settings: Operação")

    if imperial:
        Q_gpm = st.number_input(
            "Vazão (GPM)",
            min_value=0.1, max_value=500_000.0,
            value=661.0,           # ← valor padrão: 661 GPM ≈ 150 m³/h
            step=10.0,
        )
        Q_m3h = gpm_to_m3h(Q_gpm)
        dz_ft = st.number_input(
            "Diferença de elevação Δz (ft)",
            min_value=-1000.0, max_value=5000.0,
            value=114.8,           # ← valor padrão: 114.8 ft ≈ 35 m
            step=1.0,
        )
        H_static_raw = ft_to_m(dz_ft)
        P_suc  = psi_to_pa(st.number_input("Pressão sucção (psi-g)",   value=0.0, format="%.2f"))
        P_dis  = psi_to_pa(st.number_input("Pressão descarga (psi-g)", value=0.0, format="%.2f"))
    else:
        Q_m3h = st.number_input(
            "Vazão (m³/h)",
            min_value=0.1, max_value=100_000.0,
            value=150.0,           # ← valor padrão: 150 m³/h
            step=1.0,
        )
        H_static_raw = st.number_input(
            "Diferença de elevação Δz (m)",
            min_value=-500.0, max_value=5000.0,
            value=35.0,            # ← valor padrão: 35 m
            step=0.5,
        )
        P_suc = bar_to_pa(st.number_input("Pressão sucção (bar-g)",   value=0.0, format="%.3f"))
        P_dis = bar_to_pa(st.number_input("Pressão descarga (bar-g)", value=0.0, format="%.3f"))

    H_static = H_static_raw + (P_dis - P_suc) / (rho * 9.81)

    # ── NPSH ─────────────────────────────────────────────────────────────────
    st.subheader(":material/waves: NPSH / Sucção")

    P_atm = st.number_input(
        "Pressão atmosférica (Pa)",
        min_value=50_000.0, max_value=120_000.0,
        value=101_325.0,           # ← valor padrão: nível do mar
        step=100.0,
    )
    z_suc = st.number_input(
        "Elevação de sucção z_s (m)",
        min_value=-30.0, max_value=30.0,
        value=3.0,                 # ← positivo = tanque acima da bomba
        step=0.25,
        help="Positivo: superfície do tanque ACIMA da bomba. Negativo: bomba acima do tanque.",
    )
    hf_suc = st.number_input(
        "Perdas na sucção (m)",
        min_value=0.0, max_value=50.0,
        value=1.0,                 # ← valor padrão: 1 m
        step=0.1,
    )


# ══════════════════════════════════════════════════════════════════════════════
# CORE CALCULATIONS
# ══════════════════════════════════════════════════════════════════════════════
calc_error: str | None = None
results: dict = {}

try:
    results = cached_calculate(Q_m3h, D, L, epsilon, K_minor, rho, mu, H_static)
except Exception as exc:
    calc_error = str(exc)

try:
    npsha = cached_npsha(P_atm, rho, z_suc, hf_suc, P_v)
except Exception as exc:
    npsha = 0.0
    if not calc_error:
        calc_error = f"NPSH: {exc}"

Q_max   = max(Q_m3h * 2.2, 30.0)
Q_range = np.linspace(0.0, Q_max, 300)

H_sys = (
    system_curve(Q_range, Q_m3h, H_static,
                 results["hf"], results["hm"], results["hv"])
    if not calc_error else np.zeros_like(Q_range)
)

pump_results = compare_pumps(st.session_state.pumps, Q_range, H_sys, rho, npsha)

safe = [p for p in pump_results if p["cavitation"] == "SEGURO" and p["efficiency"]]
if not safe:
    safe = [p for p in pump_results if p.get("Q_op") is not None]
best_pump: dict | None = max(safe, key=lambda p: p.get("efficiency") or 0) if safe else None

if calc_error:
    st.error(f":material/error: Erro de cálculo: {calc_error}")


# ══════════════════════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════════════════════
tab_in, tab_hyd, tab_curves, tab_cmp, tab_pdf, tab_ai = st.tabs([
    ":material/input: Inputs & Bombas",
    ":material/calculate: Resultados",
    ":material/show_chart: Curvas",
    ":material/compare: Comparação",
    ":material/picture_as_pdf: Relatório",
    ":material/smart_toy: Relatório IA",
])

PALETTE = ["#e53935", "#43a047", "#1e88e5", "#fb8c00", "#8e24aa", "#00acc1"]


# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 — INPUTS & PUMP MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────
with tab_in:
    col_left, col_right = st.columns([1, 1], gap="large")

    with col_left:
        st.subheader("Resumo de parâmetros")

        with st.container(border=True):
            st.caption(":material/plumbing: Tubulação")
            c1, c2, c3 = st.columns(3)
            c1.metric("Diâmetro",    f"{D*1000:.1f} mm")
            c2.metric("Comprimento", f"{L:.0f} m")
            c3.metric("Material",    material.split("/")[0].strip()[:12])
            c1.metric("Rugosidade ε", f"{epsilon*1000:.4f} mm")
            c2.metric("ε / D",        f"{epsilon/D:.2e}")
            c3.metric("ΣK local.",    f"{K_minor:.1f}")

        with st.container(border=True):
            st.caption(":material/water_drop: Fluido")
            c1, c2, c3 = st.columns(3)
            c1.metric("Densidade ρ",   f"{rho:.1f} kg/m³")
            c2.metric("Viscosidade μ", f"{mu*1000:.4f} mPa·s")
            c3.metric("Pres. vapor",   f"{P_v:.0f} Pa")

        with st.container(border=True):
            st.caption(":material/settings: Operação")
            c1, c2, c3 = st.columns(3)
            c1.metric("Vazão Q",       f"{Q_m3h:.1f} m³/h")
            c2.metric("Δz estático",   f"{H_static_raw:.2f} m")
            c3.metric("H_static total",f"{H_static:.2f} m")
            c1.metric("z sucção",      f"{z_suc:.2f} m")
            c2.metric("P_atm",         f"{P_atm/1000:.1f} kPa")
            c3.metric("hf sucção",     f"{hf_suc:.2f} m")

        with st.container(border=True):
            st.caption(":material/waves: NPSH disponível")
            c1, c2 = st.columns(2)
            c1.metric("NPSHa", f"{npsha:.3f} m")
            ref_npshr = min(p.get("NPSHr", 99) for p in st.session_state.pumps)
            c2.metric("Menor NPSHr",   f"{ref_npshr:.1f} m",
                      delta=f"{npsha - ref_npshr:+.2f} m margem")

    with col_right:
        st.subheader("Gerenciar bombas")

        # Add pump via popover
        with st.popover(":material/add: Adicionar bomba", use_container_width=True):
            pump_name = st.text_input("Nome da bomba", value="Bomba C — Nova")
            st.caption("Valores separados por vírgula:")
            q_str = st.text_area("Vazões Q (m³/h)", value="0, 50, 100, 150, 200", height=55)
            h_str = st.text_area("Heads H (m)",     value="72, 70, 64, 54, 36",   height=55)
            e_str = st.text_area("Eficiências (%)", value="0, 50, 68, 74, 62",    height=55)
            npshr_new = st.number_input("NPSHr (m)", min_value=0.0, max_value=50.0, value=4.0)

            if st.button("Adicionar", type="primary", use_container_width=True):
                try:
                    q_pts = [float(x.strip()) for x in q_str.split(",") if x.strip()]
                    h_pts = [float(x.strip()) for x in h_str.split(",") if x.strip()]
                    e_pts = [float(x.strip()) for x in e_str.split(",") if x.strip()]
                    if len(q_pts) >= 2 and len(q_pts) == len(h_pts) == len(e_pts):
                        st.session_state.pumps.append({
                            "name": pump_name, "Q_points": q_pts,
                            "H_points": h_pts, "eff_points": e_pts,
                            "NPSHr": npshr_new,
                        })
                        st.rerun()
                    else:
                        st.error("Pontos inconsistentes ou insuficientes (mín. 2).")
                except ValueError as e:
                    st.error(f"Dados inválidos: {e}")

        # Pump list
        for idx, pump in enumerate(st.session_state.pumps):
            with st.container(border=True):
                c_name, c_del = st.columns([4, 1])
                c_name.markdown(f"**{pump['name']}**")
                if c_del.button(":material/delete:", key=f"del_{idx}",
                                help="Remover bomba"):
                    if len(st.session_state.pumps) > 1:
                        st.session_state.pumps.pop(idx)
                        st.rerun()
                    else:
                        st.toast("Mantenha pelo menos uma bomba.", icon="⚠️")

                df_pump = pd.DataFrame({
                    "Q (m³/h)":  pump["Q_points"],
                    "H (m)":     pump["H_points"],
                    "η (%)":     pump.get("eff_points", ["—"] * len(pump["Q_points"])),
                })
                st.dataframe(df_pump, use_container_width=True, hide_index=True, height=150)
                st.caption(f"NPSHr = {pump.get('NPSHr', '—')} m")


# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 — HYDRAULIC RESULTS
# ─────────────────────────────────────────────────────────────────────────────
with tab_hyd:
    if calc_error:
        st.error(f"Cálculo indisponível: {calc_error}")
        st.stop()

    st.subheader("Resultados hidráulicos")

    # KPI strip
    with st.container(border=True):
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric(":material/speed: Velocidade",      f"{results['v']:.3f} m/s")
        k2.metric(":material/numbers: Reynolds",       f"{results['Re']:,.0f}")
        k3.metric(":material/waves: Regime",           results["regime"])
        k4.metric(":material/functions: Fator f",      f"{results['f']:.5f}")
        k5.metric(":material/trending_up: TDH",        f"{results['TDH']:.3f} m",
                  delta=f"↑{results['TDH']-H_static:.2f} m perdas")

    st.divider()
    col_a, col_b = st.columns([1, 1], gap="large")

    with col_a:
        st.markdown("#### Decomposição das perdas")

        tdh = results["TDH"]
        loss_data = {
            "Componente": ["Altura estática", "Atrito hf", "Localizadas hm", "Cinética hv", "TDH total"],
            "Valor (m)":  [results["H_static"], results["hf"], results["hm"], results["hv"], tdh],
            "%":          [
                f'{results["H_static"]/tdh*100:.1f}%' if tdh else "—",
                f'{results["hf"]/tdh*100:.1f}%'       if tdh else "—",
                f'{results["hm"]/tdh*100:.1f}%'       if tdh else "—",
                f'{results["hv"]/tdh*100:.1f}%'       if tdh else "—",
                "100.0%",
            ],
        }
        df_loss = pd.DataFrame(loss_data)
        df_loss["Valor (m)"] = df_loss["Valor (m)"].map("{:.4f}".format)
        st.dataframe(df_loss, use_container_width=True, hide_index=True)

        fig_pie = go.Figure(go.Pie(
            labels=["Estática", "Atrito", "Localizadas", "Cinética"],
            values=[results["H_static"], results["hf"], results["hm"], results["hv"]],
            hole=0.42,
            marker_colors=["#1e3c72", "#e53935", "#fb8c00", "#43a047"],
            textinfo="label+percent",
        ))
        fig_pie.update_layout(
            title_text="Composição do TDH",
            height=280, showlegend=False,
            margin=dict(t=45, b=10, l=10, r=10),
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_b:
        st.markdown("#### Equações aplicadas")

        Re = results["Re"]
        regime_badge = (
            ":green[Laminar]" if Re < 2300
            else (":orange[Transição]" if Re < 4000 else ":red[Turbulento]")
        )

        with st.expander(f"Regime: {regime_badge}  ·  Re = {Re:,.0f}", expanded=True):
            st.latex(r"v = \frac{4Q}{\pi D^2} \qquad Re = \frac{\rho\,v\,D}{\mu}")
            st.caption(f"A = {results['A']*1e4:.2f} cm²  ·  v = {results['v']:.4f} m/s  ·  Re = {Re:,.1f}")

        with st.expander("Fator de atrito", expanded=True):
            if Re < 2300:
                st.latex(r"f = \frac{64}{Re}")
            else:
                st.latex(r"f = \frac{0.25}{\left[\log_{10}\!\left(\frac{\varepsilon}{3.7D}+\frac{5.74}{Re^{0.9}}\right)\right]^2}")
            st.caption(f"ε/D = {epsilon/D:.2e}  ·  f = {results['f']:.6f}")

        with st.expander("Darcy-Weisbach  ·  TDH", expanded=True):
            st.latex(r"h_f = f\,\frac{L}{D}\,\frac{v^2}{2g} \qquad TDH = H_{est}+h_f+h_m+h_v")
            st.caption(
                f"hf = {results['hf']:.4f} m  ·  "
                f"hm = {results['hm']:.4f} m  ·  "
                f"hv = {results['hv']:.5f} m"
            )
            st.success(f"**TDH = {results['TDH']:.4f} m**")

        # NPSH status
        st.markdown("#### NPSH")
        ref_npshr = best_pump["NPSHr"] if best_pump else 0.0
        cav_info  = cavitation_status(npsha, ref_npshr)

        if cav_info["status"] == "SEGURO":
            st.success(
                f"**{cav_info['status']}** — "
                f"NPSHa = {npsha:.3f} m  ·  NPSHr = {ref_npshr:.2f} m  ·  "
                f"Margem = {cav_info['margin']:.3f} m\n\n"
                f"{cav_info['message']}"
            )
        elif cav_info["status"] == "ALERTA":
            st.warning(
                f"**{cav_info['status']}** — "
                f"NPSHa = {npsha:.3f} m  ·  NPSHr = {ref_npshr:.2f} m  ·  "
                f"Margem = {cav_info['margin']:.3f} m\n\n"
                f"{cav_info['message']}"
            )
        else:
            st.error(
                f"**{cav_info['status']}** — "
                f"NPSHa = {npsha:.3f} m  ·  NPSHr = {ref_npshr:.2f} m  ·  "
                f"Margem = {cav_info['margin']:.3f} m\n\n"
                f"{cav_info['message']}"
            )

    # Imperial conversion
    if not imperial:
        with st.expander(":material/swap_horiz: Conversão para unidades imperiais"):
            conv = pd.DataFrame({
                "Parâmetro": ["Vazão Q", "Head TDH", "Velocidade v", "Diâmetro D",
                              "Comprimento L"],
                "SI":        [f"{Q_m3h:.2f} m³/h", f"{results['TDH']:.3f} m",
                              f"{results['v']:.3f} m/s", f"{D*1000:.1f} mm", f"{L:.0f} m"],
                "Imperial":  [f"{m3h_to_gpm(Q_m3h):.1f} GPM",
                              f"{m_to_ft(results['TDH']):.2f} ft",
                              f"{m_to_ft(results['v'])*60:.2f} ft/min",
                              f"{m_to_inch(D):.3f} in",
                              f"{m_to_ft(L):.0f} ft"],
            })
            st.dataframe(conv, use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 — CURVES
# ─────────────────────────────────────────────────────────────────────────────
with tab_curves:
    st.subheader("Curvas do sistema e das bombas")

    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        row_heights=[0.62, 0.38],
        subplot_titles=("Curvas H-Q — sistema e bombas", "Eficiência η (%)"),
        vertical_spacing=0.08,
    )

    fig.add_trace(go.Scatter(
        x=Q_range, y=H_sys, mode="lines",
        name="Curva do sistema",
        line=dict(color="#1e3c72", width=3, dash="dash"),
        hovertemplate="Q = %{x:.1f} m³/h<br>H = %{y:.2f} m<extra>Sistema</extra>",
    ), row=1, col=1)

    for i, pump in enumerate(st.session_state.pumps):
        color = PALETTE[i % len(PALETTE)]
        label = pump["name"]
        try:
            coeffs  = fit_pump_curve(pump["Q_points"], pump["H_points"])
            Q_pump  = np.linspace(0, max(pump["Q_points"]), 300)
            H_pumpv = [pump_head(coeffs, q) for q in Q_pump]

            fig.add_trace(go.Scatter(
                x=Q_pump, y=H_pumpv, mode="lines", name=label,
                line=dict(color=color, width=2),
                hovertemplate="Q = %{x:.1f} m³/h<br>H = %{y:.2f} m<extra>" + label + "</extra>",
            ), row=1, col=1)

            if pump.get("eff_points"):
                fig.add_trace(go.Scatter(
                    x=pump["Q_points"], y=pump["eff_points"],
                    mode="lines+markers", name=f"η {label.split('—')[-1].strip()}",
                    line=dict(color=color, width=2, dash="dot"),
                    marker=dict(size=6), showlegend=False,
                    hovertemplate="Q = %{x:.1f} m³/h<br>η = %{y:.1f}%<extra>" + label + "</extra>",
                ), row=2, col=1)

            pr = next((p for p in pump_results if p["name"] == label), None)
            if pr and pr.get("Q_op") is not None:
                fig.add_trace(go.Scatter(
                    x=[pr["Q_op"]], y=[pr["H_op"]], mode="markers",
                    name=f"P.O. {label.split('—')[-1].strip()}",
                    marker=dict(color=color, size=14, symbol="star",
                                line=dict(color="white", width=1.5)),
                    hovertemplate=(
                        f"<b>Ponto operacional</b><br>"
                        f"Q = {pr['Q_op']:.1f} m³/h<br>"
                        f"H = {pr['H_op']:.2f} m<br>"
                        f"η = {pr.get('efficiency', 0):.1f}%<extra></extra>"
                    ),
                ), row=1, col=1)

                if pr.get("efficiency") is not None:
                    fig.add_trace(go.Scatter(
                        x=[pr["Q_op"]], y=[pr["efficiency"]],
                        mode="markers", showlegend=False,
                        marker=dict(color=color, size=10, symbol="star",
                                    line=dict(color="white", width=1.5)),
                        hovertemplate=f"η_op = {pr['efficiency']:.1f}%<extra></extra>",
                    ), row=2, col=1)

        except Exception as e:
            st.warning(f"Erro ao plotar '{label}': {e}")

    if not calc_error:
        fig.add_vline(x=Q_m3h, line_dash="dot", line_color="#888", opacity=0.4)

    fig.update_layout(
        height=600, hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.01,
                    xanchor="right", x=1, font=dict(size=10)),
        plot_bgcolor="rgba(240,244,251,.5)", paper_bgcolor="white",
        margin=dict(t=60, b=10),
    )
    fig.update_xaxes(title_text="Vazão Q (m³/h)", row=2, col=1,
                     gridcolor="rgba(200,200,200,.5)")
    fig.update_yaxes(title_text="Head H (m)", row=1, col=1,
                     gridcolor="rgba(200,200,200,.5)", rangemode="tozero")
    fig.update_yaxes(title_text="η (%)", row=2, col=1,
                     gridcolor="rgba(200,200,200,.5)", range=[0, 105])

    st.plotly_chart(fig, use_container_width=True)

    if not calc_error:
        st.info(
            f":material/info: **Ponto de projeto:** "
            f"Q = {Q_m3h:.1f} m³/h  ·  TDH = {results['TDH']:.3f} m  ·  "
            f"H_est = {H_static:.3f} m  ·  "
            f"K_sys = {(results['hf']+results['hm']+results['hv'])/Q_m3h**2:.4e} m/(m³/h)²"
        )


# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 — PUMP COMPARISON
# ─────────────────────────────────────────────────────────────────────────────
with tab_cmp:
    st.subheader("Comparação de bombas")

    if not pump_results:
        st.warning("Nenhuma bomba cadastrada.")
    else:
        if best_pump:
            q_op = best_pump.get("Q_op", 0) or 0
            h_op = best_pump.get("H_op", 0) or 0
            eff  = best_pump.get("efficiency", 0) or 0
            p_s  = best_pump.get("P_shaft", 0) or 0
            st.success(
                f":material/check_circle: **Bomba recomendada:** {best_pump['name']}  ·  "
                f"Q = {q_op:.1f} m³/h  ·  H = {h_op:.2f} m  ·  "
                f"η = {eff:.1f}%  ·  P = {p_s:.2f} kW"
            )

        def _f(v, d=2):
            return f"{v:.{d}f}" if v is not None else "—"

        table_rows = []
        for pr in pump_results:
            table_rows.append({
                "Bomba":          pr["name"],
                "Q_op (m³/h)":   _f(pr.get("Q_op")),
                "H_op (m)":      _f(pr.get("H_op")),
                "η (%)":         _f(pr.get("efficiency"), 1),
                "P_hid (kW)":    _f(pr.get("P_hyd")),
                "P_eixo (kW)":   _f(pr.get("P_shaft")),
                "NPSHr (m)":     _f(pr.get("NPSHr"), 1),
                "NPSHa (m)":     _f(pr.get("NPSHa")),
                "Margem (m)":    _f(pr.get("npsh_margin")),
                "Cavitação":     pr["cavitation"],
            })

        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

        st.divider()
        st.markdown("#### Status de cavitação")

        cols = st.columns(min(len(pump_results), 3))
        for j, pr in enumerate(pump_results):
            cav_info = cavitation_status(pr["NPSHa"], pr["NPSHr"])
            short    = pr["name"].split("—")[-1].strip() if "—" in pr["name"] else pr["name"]
            with cols[j % 3]:
                with st.container(border=True):
                    if cav_info["status"] == "SEGURO":
                        st.success(f"**{short}**\n\n"
                                   f"NPSHa = {pr['NPSHa']:.2f} m\n\n"
                                   f"NPSHr = {pr['NPSHr']:.2f} m\n\n"
                                   f"Margem: **{cav_info['margin']:.2f} m**")
                    elif cav_info["status"] == "ALERTA":
                        st.warning(f"**{short}**\n\n"
                                   f"NPSHa = {pr['NPSHa']:.2f} m\n\n"
                                   f"NPSHr = {pr['NPSHr']:.2f} m\n\n"
                                   f"Margem: **{cav_info['margin']:.2f} m**")
                    else:
                        st.error(f"**{short}**\n\n"
                                 f"NPSHa = {pr['NPSHa']:.2f} m\n\n"
                                 f"NPSHr = {pr['NPSHr']:.2f} m\n\n"
                                 f"Margem: **{cav_info['margin']:.2f} m**")

        st.divider()

        short_names  = [p["name"].split("—")[-1].strip() for p in pump_results]
        p_shaft_vals = [p.get("P_shaft") or 0 for p in pump_results]
        eff_vals     = [p.get("efficiency") or 0 for p in pump_results]

        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            name="Potência no eixo (kW)", x=short_names, y=p_shaft_vals,
            marker_color="#1e3c72",
        ))
        fig_bar.add_trace(go.Scatter(
            name="Eficiência (%)", x=short_names, y=eff_vals,
            mode="lines+markers", yaxis="y2",
            marker=dict(size=11, color="#e53935"),
            line=dict(width=2, color="#e53935"),
        ))
        fig_bar.update_layout(
            title="Potência × eficiência", height=340,
            yaxis=dict(title="Potência (kW)"),
            yaxis2=dict(title="η (%)", overlaying="y", side="right", range=[0, 100]),
            legend=dict(orientation="h", y=1.08),
            plot_bgcolor="rgba(240,244,251,.4)",
        )
        st.plotly_chart(fig_bar, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# TAB 5 — PDF REPORT
# ─────────────────────────────────────────────────────────────────────────────
with tab_pdf:
    st.subheader("Relatório PDF")

    col_btn, col_dl = st.columns([1, 1], gap="large")

    with col_btn:
        st.markdown(
            "O relatório inclui parâmetros, resultados hidráulicos, "
            "análise de NPSH, tabela comparativa de bombas e a curva do sistema."
        )
        if st.button(
            ":material/picture_as_pdf: Gerar PDF",
            type="primary", disabled=bool(calc_error),
            use_container_width=True,
        ):
            with st.spinner("Gerando relatório…"):
                try:
                    fig_s, ax = plt.subplots(figsize=(11, 5))
                    ax.plot(Q_range, H_sys, "b--", lw=2.5, label="Curva do sistema")
                    for idx_p, pp in enumerate(st.session_state.pumps):
                        c = PALETTE[idx_p % len(PALETTE)]
                        try:
                            cf  = fit_pump_curve(pp["Q_points"], pp["H_points"])
                            Qp  = np.linspace(0, max(pp["Q_points"]), 300)
                            Hp  = [pump_head(cf, q) for q in Qp]
                            ax.plot(Qp, Hp, color=c, lw=2, label=pp["name"])
                            pr_p = next((p for p in pump_results if p["name"] == pp["name"]), None)
                            if pr_p and pr_p.get("Q_op"):
                                ax.plot(pr_p["Q_op"], pr_p["H_op"], "*", color=c, ms=13)
                        except Exception:
                            pass
                    ax.axvline(Q_m3h, color="gray", ls=":", alpha=0.4)
                    ax.set(xlabel="Vazão Q (m³/h)", ylabel="Head H (m)",
                           title="Curvas do sistema e bombas — HydroCalc Pro")
                    ax.legend(fontsize=8); ax.grid(True, alpha=0.3)
                    ax.set_xlim(left=0); ax.set_ylim(bottom=0)
                    ax.set_facecolor("#f8faff")

                    buf = io.BytesIO()
                    fig_s.savefig(buf, format="png", dpi=150, bbox_inches="tight")
                    plt.close(fig_s)

                    ref_npshr    = best_pump["NPSHr"] if best_pump else 0.0
                    cav_bp       = cavitation_status(npsha, ref_npshr)
                    npsh_for_pdf = {
                        "npsha": npsha, "npshr": ref_npshr,
                        "margin": cav_bp["margin"],
                        "status": cav_bp["status"],
                        "message": cav_bp["message"],
                    }
                    pdf_bytes = generate_pdf_report(
                        hydraulic_results=results,
                        npsh_result=npsh_for_pdf,
                        best_pump=best_pump,
                        pump_table=pump_results,
                        chart_image_bytes=buf.getvalue(),
                    )
                    st.session_state["pdf_bytes"] = pdf_bytes
                    st.toast("Relatório gerado!", icon="✅")

                except Exception as exc:
                    import traceback
                    st.error(f"Erro ao gerar PDF: {exc}")
                    st.code(traceback.format_exc())

    with col_dl:
        if st.session_state.get("pdf_bytes"):
            st.download_button(
                label=":material/download: Download PDF",
                data=st.session_state["pdf_bytes"],
                file_name="relatorio_hidraulico_hydrocal.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    if not calc_error:
        st.divider()
        st.markdown("#### Prévia dos dados")
        with st.container(border=True):
            p1, p2, p3 = st.columns(3)
            with p1:
                st.caption("**Entrada**")
                for k, v in [
                    ("D", f"{D*1000:.1f} mm"), ("L", f"{L:.0f} m"),
                    ("ε", f"{epsilon*1000:.4f} mm"), ("ΣK", f"{K_minor:.1f}"),
                    ("Q", f"{Q_m3h:.2f} m³/h"), ("Δz", f"{H_static:.3f} m"),
                ]:
                    st.write(f"**{k}** = {v}")
            with p2:
                st.caption("**Hidráulicos**")
                for k, v in [
                    ("v",  f"{results['v']:.4f} m/s"),
                    ("Re", f"{results['Re']:,.0f}"),
                    ("f",  f"{results['f']:.6f}"),
                    ("hf", f"{results['hf']:.4f} m"),
                    ("hm", f"{results['hm']:.4f} m"),
                    ("TDH", f"{results['TDH']:.4f} m"),
                ]:
                    st.write(f"**{k}** = {v}")
            with p3:
                st.caption("**Bomba selecionada**")
                if best_pump:
                    for k, v in [
                        ("Nome",  best_pump["name"]),
                        ("Q_op",  f"{best_pump.get('Q_op', 0):.2f} m³/h"),
                        ("H_op",  f"{best_pump.get('H_op', 0):.3f} m"),
                        ("η",     f"{best_pump.get('efficiency', 0):.1f}%"),
                        ("P",     f"{best_pump.get('P_shaft', 0):.3f} kW"),
                        ("NPSH",  best_pump.get("cavitation", "—")),
                    ]:
                        st.write(f"**{k}** = {v}")


# ─────────────────────────────────────────────────────────────────────────────
# TAB 6 — AI REPORT  (Gemini)
# ─────────────────────────────────────────────────────────────────────────────
with tab_ai:
    st.subheader(":material/smart_toy: Relatório Técnico por IA")
    st.markdown(
        "Gera um relatório técnico completo e profissional com o modelo **Gemini** do Google. "
        "A IA interpreta os dados hidráulicos atuais, identifica possíveis problemas e "
        "sugere melhorias operacionais."
    )

    if calc_error:
        st.warning(
            ":material/warning: Corrija o erro de cálculo antes de gerar o relatório.",
            icon=None,
        )
    else:
        col_gen, col_clr = st.columns([3, 1], gap="small")
        with col_gen:
            gen_btn = st.button(
                ":material/smart_toy: Gerar Relatório",
                type="primary",
                use_container_width=True,
                key="ai_gen_btn",
            )
        with col_clr:
            clr_btn = st.button(
                "Limpar",
                use_container_width=True,
                key="ai_clr_btn",
                disabled=not bool(st.session_state.get("ai_report")),
            )

        if clr_btn:
            st.session_state["ai_report"] = None
            st.session_state["ai_report_error"] = None
            st.rerun()

        if gen_btn:
            operating_params = {
                "D_mm":            D * 1000,
                "L_m":             L,
                "epsilon_mm":      epsilon * 1000,
                "material":        material,
                "K_minor":         K_minor,
                "rho_kgm3":        rho,
                "mu_mPas":         mu * 1000,
                "T_celsius":       T_c if fluid_opt.startswith("Água") else None,
                "Q_m3h":           Q_m3h,
                "H_static_m":      H_static,
                "H_static_raw_m":  H_static_raw,
                "P_atm_Pa":        P_atm,
                "z_suc_m":         z_suc,
                "hf_suc_m":        hf_suc,
                "P_v_Pa":          P_v,
            }
            with st.spinner("Gerando relatório técnico com Gemini… (15–30 s)"):
                try:
                    report_text = generate_technical_report(
                        hydraulic_results=results,
                        npsha=npsha,
                        best_pump=best_pump,
                        pump_results=pump_results,
                        operating_params=operating_params,
                    )
                    st.session_state["ai_report"] = report_text
                    st.session_state["ai_report_error"] = None
                    st.toast("Relatório gerado com sucesso!", icon="✅")
                except Exception as exc:
                    st.session_state["ai_report_error"] = str(exc)
                    st.session_state["ai_report"] = None

    if st.session_state.get("ai_report_error"):
        st.error(f":material/error: {st.session_state['ai_report_error']}")

    if st.session_state.get("ai_report"):
        st.divider()

        col_dl_txt, col_dl_md = st.columns(2, gap="small")
        with col_dl_txt:
            st.download_button(
                label=":material/download: Exportar .txt",
                data=st.session_state["ai_report"],
                file_name="relatorio_ia_hidraulico.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with col_dl_md:
            st.download_button(
                label=":material/download: Exportar .md",
                data=st.session_state["ai_report"],
                file_name="relatorio_ia_hidraulico.md",
                mime="text/markdown",
                use_container_width=True,
            )

        st.divider()
        st.markdown(st.session_state["ai_report"])

        with st.expander(":material/code: Texto bruto (copiar)"):
            st.code(st.session_state["ai_report"], language="markdown")
