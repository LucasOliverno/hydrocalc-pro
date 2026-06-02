"""
PDF report generation using fpdf2.
Produces a professional single-document report of the hydraulic analysis.

Note: Helvetica (built-in) only supports Latin-1 (U+0000–U+00FF).
      All Greek letters and non-Latin-1 symbols are mapped to ASCII
      equivalents by _safe() before being passed to any cell() call.
"""
from __future__ import annotations
import datetime
import os
import tempfile
from typing import Dict, List, Optional

from fpdf import FPDF


# ---------------------------------------------------------------------------
# Colour palette (R, G, B)
# ---------------------------------------------------------------------------
BLUE_DARK  = (30,  60,  114)
BLUE_MID   = (42,  82,  152)
BLUE_LIGHT = (220, 232, 255)
GREY_LIGHT = (245, 247, 250)
GREY_TEXT  = (90,  90,  90)
GREEN_BG   = (200, 240, 200)
AMBER_BG   = (255, 243, 205)
RED_BG     = (255, 213, 213)
WHITE      = (255, 255, 255)
BLACK      = (10,  10,  10)


# ---------------------------------------------------------------------------
# Latin-1 sanitiser
# ---------------------------------------------------------------------------
_REPLACEMENTS = {
    # Greek lower-case
    "ε": "eps",   # ε
    "ρ": "rho",   # ρ
    "μ": "mu",    # μ  (U+03BC — different from µ U+00B5 which IS Latin-1)
    "η": "eta",   # η
    "π": "pi",    # π
    "α": "alpha", # α
    "β": "beta",  # β
    "δ": "delta", # δ
    # Greek upper-case
    "Δ": "Delta", # Δ
    "Σ": "Sigma", # Σ
    "Ω": "Omega", # Ω
    # Superscripts not in Latin-1
    "⁰": "^0",    # ⁰
    "¹": "^1",    # ¹  (Latin-1 but keep consistent)
    "²": "^2",    # ² — actually in Latin-1, but fpdf core encoding sometimes rejects
    "³": "^3",    # ³ — same
    "⁴": "^4",    # ⁴
    "⁹": "^9",    # ⁹
    # Subscripts
    "₀": "0",     # ₀
    "₁": "1",     # ₁
    "₂": "2",     # ₂
    # Dashes / arrows / math
    "—": " - ",   # — em dash
    "–": " - ",   # – en dash
    "→": "->",    # →
    "≥": ">=",    # ≥
    "≤": "<=",    # ≤
    "×": "x",     # × multiplication sign
    "÷": "/",     # ÷
    "·": ".",     # · middle dot  (Latin-1 but excluded by fpdf core encoding)
    "⋅": ".",     # ⋅ dot operator
}


def _safe(text: str) -> str:
    """Replace every non-Latin-1 character with a printable ASCII equivalent."""
    for char, replacement in _REPLACEMENTS.items():
        text = text.replace(char, replacement)
    # Final fallback: drop any remaining non-Latin-1 characters
    return text.encode("latin-1", errors="replace").decode("latin-1")


# ---------------------------------------------------------------------------
# Custom FPDF sub-class
# ---------------------------------------------------------------------------

class _HydroReport(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 25, 18)

    # ------------------------------------------------------------------
    def header(self):
        self.set_fill_color(*BLUE_DARK)
        self.rect(0, 0, 210, 20, style="F")
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(*WHITE)
        self.set_xy(0, 4)
        self.cell(210, 12, "RELATORIO DE CALCULO HIDRAULICO INDUSTRIAL", align="C")
        self.set_text_color(*BLACK)
        self.ln(6)

    # ------------------------------------------------------------------
    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(*GREY_TEXT)
        ts = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(
            0, 8,
            f"HydroCalc Pro v1.0  |  Gerado em {ts}  |  Pagina {self.page_no()}",
            align="C",
        )
        self.set_text_color(*BLACK)

    # ------------------------------------------------------------------
    def section_title(self, text: str) -> None:
        self.set_font("Helvetica", "B", 10)
        self.set_fill_color(*BLUE_LIGHT)
        self.set_text_color(*BLUE_DARK)
        self.cell(0, 7, _safe(f"  {text}"), border=0, ln=True, fill=True)
        self.set_text_color(*BLACK)
        self.ln(1)

    # ------------------------------------------------------------------
    def data_row(
        self,
        label: str,
        value: str,
        unit: str = "",
        bold_value: bool = False,
    ) -> None:
        self.set_font("Helvetica", "", 8.5)
        self.cell(82, 5.5, _safe(label))
        style = "B" if bold_value else ""
        self.set_font("Helvetica", style, 8.5)
        self.cell(60, 5.5, _safe(value))
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(*GREY_TEXT)
        self.cell(0, 5.5, _safe(unit), ln=True)
        self.set_text_color(*BLACK)

    # ------------------------------------------------------------------
    def highlight_row(
        self,
        label: str,
        value: str,
        unit: str = "",
        bg: tuple = BLUE_LIGHT,
    ) -> None:
        self.set_fill_color(*bg)
        self.set_font("Helvetica", "B", 9)
        self.cell(82, 7, _safe(f"  {label}"), fill=True)
        self.cell(60, 7, _safe(value), fill=True)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*GREY_TEXT)
        self.cell(0, 7, _safe(unit), fill=True, ln=True)
        self.set_text_color(*BLACK)

    # ------------------------------------------------------------------
    def status_banner(self, text: str, bg: tuple) -> None:
        self.set_fill_color(*bg)
        self.set_font("Helvetica", "B", 9)
        self.cell(0, 8, _safe(f"  {text}"), fill=True, ln=True)
        self.ln(1)

    # ------------------------------------------------------------------
    def divider(self) -> None:
        self.set_draw_color(*BLUE_MID)
        self.line(self.l_margin, self.get_y(), 210 - self.r_margin, self.get_y())
        self.ln(2)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate_pdf_report(
    hydraulic_results: Dict,
    npsh_result: Dict,
    best_pump: Optional[Dict],
    pump_table: Optional[List] = None,
    chart_image_bytes: Optional[bytes] = None,
) -> bytes:
    """
    Build a complete PDF report and return it as raw bytes.

    Parameters
    ----------
    hydraulic_results : Output dict from hydraulics.calculate_all().
    npsh_result       : Dict with keys: npsha, npshr, margin, status, message.
    best_pump         : Result dict for the recommended pump (may be None).
    pump_table        : List of pump result dicts (comparison table).
    chart_image_bytes : PNG bytes of the system/pump curve chart (optional).
    """
    pdf = _HydroReport()
    pdf.add_page()

    r = hydraulic_results
    ts = datetime.datetime.now().strftime("%d/%m/%Y  %H:%M")

    # ── Metadata bar ──────────────────────────────────────────────────
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*GREY_TEXT)
    pdf.cell(
        0, 5,
        _safe(f"Data de emissao: {ts}  |  Projeto: Analise de Sistema de Bombeamento"),
        ln=True,
    )
    pdf.set_text_color(*BLACK)
    pdf.ln(2)

    # ══ SECTION 1: System Parameters ══════════════════════════════════
    pdf.section_title("1. PARAMETROS DO SISTEMA")

    pdf.data_row("Diametro interno (D):",          f"{r['D']*1000:.1f}",            "mm")
    pdf.data_row("Comprimento da linha (L):",       f"{r['L']:.1f}",                "m")
    pdf.data_row("Rugosidade absoluta (eps):",      f"{r['epsilon']*1000:.5f}",     "mm")
    pdf.data_row("eps/D (rugosidade relativa):",    f"{r['epsilon']/r['D']:.6f}",   "-")
    pdf.data_row("Coef. perdas localizadas (SumK):", f"{r['K_minor']:.2f}",         "-")
    pdf.data_row("Densidade do fluido (rho):",      f"{r['rho']:.2f}",              "kg/m3")
    pdf.data_row("Viscosidade dinamica (mu):",      f"{r['mu']*1000:.4f}",          "mPa.s")
    pdf.data_row("Vazao de projeto (Q):",           f"{r['Q_m3h']:.2f}",            "m3/h")
    pdf.data_row("Area da secao (A):",              f"{r['A']*1e4:.2f}",            "cm2")
    pdf.data_row("Altura estatica (Delta Z):",      f"{r['H_static']:.3f}",         "m")
    pdf.ln(3)

    # ══ SECTION 2: Hydraulic Results ═══════════════════════════════════
    pdf.section_title("2. RESULTADOS HIDRAULICOS")

    pdf.data_row("Velocidade media (v):",          f"{r['v']:.4f}",   "m/s")
    pdf.data_row("Numero de Reynolds (Re):",       f"{r['Re']:.1f}",  "-")
    pdf.data_row("Regime de escoamento:",          r["regime"],       "")
    pdf.data_row("Fator de atrito Darcy (f):",     f"{r['f']:.6f}",   "-")
    pdf.ln(1)
    pdf.data_row("Perda de carga friccional (hf):", f"{r['hf']:.4f}", "m")
    pdf.data_row("Perdas localizadas (hm):",        f"{r['hm']:.4f}", "m")
    pdf.data_row("Carga cinetica (hv):",            f"{r['hv']:.5f}", "m")
    pdf.ln(1)
    pdf.highlight_row(
        "ALTURA MANOMETRICA TOTAL (TDH):",
        f"{r['TDH']:.4f}", "m",
    )
    pdf.ln(1)

    # Loss breakdown
    if r["TDH"] > 0:
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*GREY_TEXT)
        pdf.cell(0, 5, (
            f"  Composicao do TDH:  Estatica {r['H_static']/r['TDH']*100:.1f}%  |  "
            f"Atrito {r['hf']/r['TDH']*100:.1f}%  |  "
            f"Localizadas {r['hm']/r['TDH']*100:.1f}%  |  "
            f"Cinetica {r['hv']/r['TDH']*100:.1f}%"
        ), ln=True)
        pdf.set_text_color(*BLACK)
    pdf.ln(2)

    # ══ SECTION 3: NPSH ════════════════════════════════════════════════
    pdf.section_title("3. ANALISE DE NPSH E CAVITACAO")

    npsha  = npsh_result.get("npsha",  0.0)
    npshr  = npsh_result.get("npshr",  0.0)
    margin = npsh_result.get("margin", npsha - npshr)
    status = npsh_result.get("status", "N/D")
    msg    = _safe(npsh_result.get("message", ""))

    pdf.data_row("NPSHa - disponivel:", f"{npsha:.4f}", "m")
    pdf.data_row("NPSHr - requerido:", f"{npshr:.4f}",  "m")
    pdf.data_row("Margem de NPSH:",    f"{margin:.4f}", "m")
    pdf.ln(1)

    bg_map = {"SEGURO": GREEN_BG, "ALERTA": AMBER_BG}
    bg     = bg_map.get(status, RED_BG)
    pdf.status_banner(f"STATUS: {status}  -  {msg}", bg)
    pdf.ln(2)

    # ══ SECTION 4: Selected Pump ═══════════════════════════════════════
    pdf.section_title("4. BOMBA SELECIONADA / RECOMENDADA")

    if best_pump and best_pump.get("Q_op") is not None:
        bp = best_pump
        pdf.data_row("Bomba:",                    _safe(bp.get("name", "-")),  "")
        pdf.data_row("Vazao operacional (Q_op):",  f"{bp['Q_op']:.2f}",        "m3/h")
        pdf.data_row("Head operacional (H_op):",   f"{bp['H_op']:.3f}",        "m")
        eff = bp.get("efficiency")
        if eff is not None:
            pdf.data_row("Eficiencia no p.o. (eta):", f"{eff:.1f}",            "%")
        p_h = bp.get("P_hyd")
        p_s = bp.get("P_shaft")
        if p_h is not None:
            pdf.data_row("Potencia hidraulica:",       f"{p_h:.3f}",           "kW")
        if p_s is not None:
            pdf.data_row("Potencia no eixo:",          f"{p_s:.3f}",           "kW")
        pdf.data_row("NPSHr da bomba:",            f"{bp.get('NPSHr', 0):.2f}", "m")
        cav = bp.get("cavitation", "N/D")
        bg2 = {"SEGURO": GREEN_BG, "ALERTA": AMBER_BG}.get(cav, RED_BG)
        pdf.ln(1)
        pdf.status_banner(f"Cavitacao: {cav}", bg2)
    else:
        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(0, 6, "  Nenhuma bomba selecionavel no ponto de operacao.", ln=True)
    pdf.ln(2)

    # ══ SECTION 5: Comparison Table ════════════════════════════════════
    if pump_table:
        pdf.section_title("5. COMPARACAO DE BOMBAS")
        col_w   = [52, 18, 16, 14, 20, 20, 20]
        headers = [
            "Bomba", "Q_op (m3/h)", "H_op (m)",
            "eta (%)", "P_hid (kW)", "P_eixo (kW)", "Cavitacao",
        ]

        pdf.set_fill_color(*BLUE_MID)
        pdf.set_text_color(*WHITE)
        pdf.set_font("Helvetica", "B", 7)
        for w, h in zip(col_w, headers):
            pdf.cell(w, 8, _safe(h), border=1, align="C", fill=True)
        pdf.ln()
        pdf.set_text_color(*BLACK)

        def _fmt(v, dec: int = 2) -> str:
            return f"{v:.{dec}f}" if v is not None else "-"

        for i, p in enumerate(pump_table):
            fill = i % 2 == 0
            if fill:
                pdf.set_fill_color(*GREY_LIGHT)
            pdf.set_font("Helvetica", "", 7.5)
            row_vals = [
                _safe(p.get("name", "-")),
                _fmt(p.get("Q_op")),
                _fmt(p.get("H_op")),
                _fmt(p.get("efficiency"), 1),
                _fmt(p.get("P_hyd")),
                _fmt(p.get("P_shaft")),
                _safe(p.get("cavitation", "-")),
            ]
            for w, val in zip(col_w, row_vals):
                pdf.cell(w, 6, val, border=1, fill=fill, align="C")
            pdf.ln()
        pdf.ln(3)

    # ══ SECTION 6: Chart ══════════════════════════════════════════════
    if chart_image_bytes:
        if pdf.get_y() > 170:
            pdf.add_page()

        pdf.section_title("6. CURVA DO SISTEMA E BOMBAS")
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
            tmp.write(chart_image_bytes)
            tmp_path = tmp.name
        try:
            pdf.image(tmp_path, x=18, w=210 - 36)
        except Exception:
            pdf.set_font("Helvetica", "I", 8)
            pdf.cell(0, 6, "[Grafico nao incorporado]", ln=True)
        finally:
            os.unlink(tmp_path)

    # ══ Equations reference ════════════════════════════════════════════
    if pdf.get_y() > 220:
        pdf.add_page()

    pdf.ln(4)
    pdf.divider()
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(0, 5, "EQUACOES APLICADAS", ln=True)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(*GREY_TEXT)
    eqs = [
        "Velocidade:          v = Q / A = 4Q / (pi * D^2)",
        "Reynolds:            Re = rho * v * D / mu",
        "Atrito laminar:      f = 64 / Re                              (Re < 2300)",
        "Swamee-Jain:         f = 0.25 / [log10(eps/3.7D + 5.74/Re^0.9)]^2  (Re >= 4000)",
        "Darcy-Weisbach:      hf = f * (L/D) * v^2 / (2g)",
        "Perdas localizadas:  hm = SumK * v^2 / (2g)",
        "Carga cinetica:      hv = v^2 / (2g)",
        "TDH:                 TDH = H_est + hf + hm + hv",
        "NPSHa:               NPSHa = P_atm/(rho*g) + z_s - hf_s - P_vapor/(rho*g)",
    ]
    for eq in eqs:
        pdf.cell(0, 4.5, f"  {eq}", ln=True)
    pdf.set_text_color(*BLACK)

    return bytes(pdf.output())
