"""
Pump curves, operating-point finding, power, and multi-pump comparison.
All flow rates in m³/h unless otherwise noted.
"""
from __future__ import annotations
import numpy as np
from scipy.interpolate import interp1d
from typing import Dict, List, Optional, Tuple

G = 9.81  # m/s²


# ---------------------------------------------------------------------------
# Curve fitting
# ---------------------------------------------------------------------------

def fit_pump_curve(Q_points: List[float], H_points: List[float], degree: int = 2) -> np.ndarray:
    """
    Fit a polynomial of the given degree to the Q-H data points.
    Returns coefficient array (highest power first) for np.polyval.
    """
    if len(Q_points) < 2:
        raise ValueError("São necessários pelo menos 2 pontos para ajustar a curva.")
    if len(Q_points) != len(H_points):
        raise ValueError("Número de pontos Q e H deve ser igual.")
    degree = min(degree, len(Q_points) - 1)
    return np.polyfit(Q_points, H_points, degree)


def pump_head(coeffs: np.ndarray, Q: float) -> float:
    """Evaluate fitted pump head at flow Q (m³/h). Clipped to ≥ 0."""
    return float(max(0.0, np.polyval(coeffs, Q)))


# ---------------------------------------------------------------------------
# Operating point
# ---------------------------------------------------------------------------

def find_operating_point(
    pump_coeffs: np.ndarray,
    Q_range: np.ndarray,
    H_system: np.ndarray,
) -> Optional[Tuple[float, float]]:
    """
    Find the intersection of the pump Q-H curve with the system curve by
    detecting sign changes in (H_pump − H_system) and linear interpolation.
    Returns (Q_op, H_op) in (m³/h, m) or None if no crossing is found.
    """
    H_pump = np.array([pump_head(pump_coeffs, q) for q in Q_range])
    diff   = H_pump - H_system
    sign_changes = np.where(np.diff(np.sign(diff)))[0]

    if len(sign_changes) == 0:
        return None

    idx = sign_changes[0]
    Q1, Q2 = float(Q_range[idx]), float(Q_range[idx + 1])
    d1, d2 = float(diff[idx]),    float(diff[idx + 1])

    # Avoid division by zero (parallel curves)
    if d2 == d1:
        return None

    Q_op = Q1 - d1 * (Q2 - Q1) / (d2 - d1)
    H_op = pump_head(pump_coeffs, Q_op)
    return Q_op, H_op


# ---------------------------------------------------------------------------
# Efficiency & power
# ---------------------------------------------------------------------------

def interpolate_efficiency(
    Q_points: List[float],
    eff_points: List[float],
    Q_op: float,
) -> float:
    """Linear interpolation of pump efficiency (%) at the operating flow."""
    if len(Q_points) < 2 or len(eff_points) < 2:
        return float(eff_points[0]) if eff_points else 0.0
    f = interp1d(Q_points, eff_points, kind="linear", fill_value="extrapolate")
    return float(np.clip(f(Q_op), 0.0, 100.0))


def hydraulic_power_kW(rho: float, Q_m3h: float, H: float) -> float:
    """Hydraulic (water) power in kW.  P_hyd = ρ g Q H"""
    Q_m3s = Q_m3h / 3600.0
    return rho * G * Q_m3s * H / 1000.0


def shaft_power_kW(P_hyd_kW: float, efficiency_pct: float) -> float:
    """Brake (shaft) power in kW.  P_shaft = P_hyd / η"""
    if efficiency_pct <= 0:
        return float("inf")
    return P_hyd_kW / (efficiency_pct / 100.0)


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

def compare_pumps(
    pumps: List[Dict],
    Q_range: np.ndarray,
    H_system: np.ndarray,
    rho: float,
    npsha: float,
) -> List[Dict]:
    """
    Evaluate every pump against the system curve and return a list of result
    dicts ready for display.  All Q values in m³/h.
    """
    results: List[Dict] = []

    for pump in pumps:
        name = pump.get("name", "—")
        NPSHr = float(pump.get("NPSHr", 0.0))

        try:
            coeffs = fit_pump_curve(pump["Q_points"], pump["H_points"])
            op     = find_operating_point(coeffs, Q_range, H_system)

            if op is None:
                results.append(_no_op_result(name, NPSHr, npsha))
                continue

            Q_op, H_op = op
            eff    = interpolate_efficiency(
                pump["Q_points"],
                pump.get("eff_points", [70.0] * len(pump["Q_points"])),
                Q_op,
            )
            P_hyd   = hydraulic_power_kW(rho, Q_op, H_op)
            P_shaft = shaft_power_kW(P_hyd, eff)
            margin  = npsha - NPSHr
            cav     = _cavitation_label(margin)

            results.append({
                "name":       name,
                "Q_op":       Q_op,
                "H_op":       H_op,
                "efficiency": eff,
                "P_hyd":      P_hyd,
                "P_shaft":    P_shaft,
                "NPSHr":      NPSHr,
                "NPSHa":      npsha,
                "npsh_margin": margin,
                "cavitation": cav,
                "status":     "OK",
            })

        except Exception as exc:
            results.append({
                "name":       name,
                "Q_op":       None,
                "H_op":       None,
                "efficiency": None,
                "P_hyd":      None,
                "P_shaft":    None,
                "NPSHr":      NPSHr,
                "NPSHa":      npsha,
                "npsh_margin": npsha - NPSHr,
                "cavitation": "ERRO",
                "status":     f"Erro: {exc}",
            })

    return results


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cavitation_label(margin: float) -> str:
    if margin >= 1.0:
        return "SEGURO"
    if margin >= 0.0:
        return "ALERTA"
    return "CAVITAÇÃO"


def _no_op_result(name: str, NPSHr: float, npsha: float) -> Dict:
    return {
        "name":       name,
        "Q_op":       None,
        "H_op":       None,
        "efficiency": None,
        "P_hyd":      None,
        "P_shaft":    None,
        "NPSHr":      NPSHr,
        "NPSHa":      npsha,
        "npsh_margin": npsha - NPSHr,
        "cavitation": "N/D",
        "status":     "Sem ponto operacional na faixa de vazão",
    }
