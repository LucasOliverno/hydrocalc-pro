"""
NPSH (Net Positive Suction Head) calculations and cavitation risk assessment.
"""
from __future__ import annotations

G = 9.81  # m/s²


def calculate_npsha(
    P_atm: float,
    rho: float,
    z_suction: float,
    hf_suction: float,
    P_vapor: float,
) -> float:
    """
    Net Positive Suction Head Available (m).

    NPSHa = (P_atm / ρg)  +  z_s  −  hf_s  −  (P_vapor / ρg)

    Parameters
    ----------
    P_atm     : Absolute pressure at the suction reservoir surface (Pa).
    rho       : Fluid density (kg/m³).
    z_suction : Elevation of the suction reservoir surface above the pump
                centre-line (m).  Positive = reservoir above pump.
    hf_suction: Total head loss in the suction piping (m).
    P_vapor   : Saturated vapour pressure of the fluid at operating
                temperature (Pa).

    Returns
    -------
    NPSHa in metres.
    """
    if rho <= 0:
        raise ValueError("Density must be positive.")
    P_atm_head  = P_atm   / (rho * G)
    P_vapor_head = P_vapor / (rho * G)
    return P_atm_head + z_suction - hf_suction - P_vapor_head


def cavitation_status(npsha: float, npshr: float) -> dict:
    """
    Evaluate cavitation risk and return a structured result dict.

    Keys: status, color, icon, margin, message
    """
    margin = npsha - npshr

    if margin >= 1.0:
        return {
            "status":  "SEGURO",
            "color":   "green",
            "icon":    "✅",
            "margin":  margin,
            "message": (
                f"NPSHa excede NPSHr por {margin:.2f} m. "
                "Sistema operando com margem segura."
            ),
        }
    elif margin >= 0.0:
        return {
            "status":  "ALERTA",
            "color":   "orange",
            "icon":    "⚠️",
            "margin":  margin,
            "message": (
                f"Margem insuficiente ({margin:.2f} m). "
                "Recomenda-se margem mínima de 1,0 m acima do NPSHr."
            ),
        }
    else:
        return {
            "status":  "RISCO DE CAVITAÇÃO",
            "color":   "red",
            "icon":    "🚨",
            "margin":  margin,
            "message": (
                f"NPSHa ({npsha:.2f} m) < NPSHr ({npshr:.2f} m). "
                "Risco iminente de cavitação — revise o projeto de sucção."
            ),
        }
