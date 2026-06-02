"""
Utility functions: unit conversions, fluid property look-ups, formatters.
"""
from __future__ import annotations
import math
from typing import Dict


# ---------------------------------------------------------------------------
# Material roughness database (metres)
# ---------------------------------------------------------------------------

MATERIAL_ROUGHNESS: Dict[str, float | None] = {
    "Aço comercial":        0.000045,
    "Aço galvanizado":      0.000150,
    "Ferro fundido":        0.000260,
    "PVC / Plástico liso":  0.0000015,
    "Cobre / Latão":        0.0000015,
    "Aço inoxidável":       0.000015,
    "Concreto liso":        0.000300,
    "Concreto rugoso":      0.003000,
    "Personalizado":        None,
}


# ---------------------------------------------------------------------------
# Flow rate conversions
# ---------------------------------------------------------------------------

def m3h_to_m3s(Q: float) -> float:
    return Q / 3600.0

def m3s_to_m3h(Q: float) -> float:
    return Q * 3600.0

def gpm_to_m3h(Q: float) -> float:
    """US gallons per minute → m³/h"""
    return Q * 0.22712

def m3h_to_gpm(Q: float) -> float:
    return Q / 0.22712

def lps_to_m3h(Q: float) -> float:
    """Litres per second → m³/h"""
    return Q * 3.6

def m3h_to_lps(Q: float) -> float:
    return Q / 3.6


# ---------------------------------------------------------------------------
# Length / head conversions
# ---------------------------------------------------------------------------

def mm_to_m(v: float) -> float:
    return v / 1000.0

def m_to_mm(v: float) -> float:
    return v * 1000.0

def inch_to_m(v: float) -> float:
    return v * 0.0254

def m_to_inch(v: float) -> float:
    return v / 0.0254

def ft_to_m(v: float) -> float:
    return v * 0.3048

def m_to_ft(v: float) -> float:
    return v / 0.3048


# ---------------------------------------------------------------------------
# Pressure conversions
# ---------------------------------------------------------------------------

def pa_to_bar(v: float) -> float:
    return v / 1.0e5

def bar_to_pa(v: float) -> float:
    return v * 1.0e5

def pa_to_kpa(v: float) -> float:
    return v / 1000.0

def kpa_to_pa(v: float) -> float:
    return v * 1000.0

def psi_to_pa(v: float) -> float:
    return v * 6894.757

def pa_to_psi(v: float) -> float:
    return v / 6894.757


# ---------------------------------------------------------------------------
# Water properties (0 – 100 °C at atmospheric pressure)
# ---------------------------------------------------------------------------

def water_properties(T_celsius: float) -> Dict[str, float]:
    """
    Returns approximate water properties at temperature T (°C):
      rho     – density (kg/m³)
      mu      – dynamic viscosity (Pa·s)
      P_vapor – saturated vapour pressure (Pa)

    Correlations:
    • Density:      polynomial fit (NIST data)
    • Viscosity:    Vogel equation
    • Vapour pres.: Magnus / Antoine form
    """
    T = float(T_celsius)
    T = max(0.0, min(100.0, T))  # clamp to valid range

    # Density – cubic fit valid 0-100 °C (kg/m³)
    rho = (
        999.842594
        + 6.793952e-2  * T
        - 9.095290e-3  * T ** 2
        + 1.001685e-4  * T ** 3
        - 1.120083e-6  * T ** 4
        + 6.536332e-9  * T ** 5
    )

    # Dynamic viscosity – Vogel equation (Pa·s)
    mu = 2.414e-5 * 10 ** (247.8 / (T + 133.15))

    # Saturated vapour pressure – Buck equation (Pa)
    P_vapor = 611.21 * math.exp((18.678 - T / 234.5) * T / (257.14 + T))

    return {
        "rho":     float(rho),
        "mu":      float(mu),
        "P_vapor": float(P_vapor),
    }


# ---------------------------------------------------------------------------
# Formatters
# ---------------------------------------------------------------------------

def fmt(value: float, decimals: int = 3, unit: str = "") -> str:
    """Format a float with optional unit string."""
    try:
        s = f"{value:.{decimals}f}"
    except (TypeError, ValueError):
        s = "—"
    return f"{s} {unit}".strip() if unit else s


def fmt_sci(value: float, decimals: int = 3) -> str:
    """Scientific notation string."""
    try:
        return f"{value:.{decimals}e}"
    except (TypeError, ValueError):
        return "—"
