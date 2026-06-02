"""
Hydraulic calculations module for pipe flow systems.
Implements Darcy-Weisbach, Swamee-Jain, Reynolds, TDH, and system curve.
"""
from __future__ import annotations
import math
import numpy as np
from typing import Dict

G = 9.81  # m/s²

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
# Primitive calculations
# ---------------------------------------------------------------------------

def pipe_area(D: float) -> float:
    """Cross-sectional area of a circular pipe (m²)."""
    return math.pi * D ** 2 / 4.0


def flow_velocity(Q_m3s: float, D: float) -> float:
    """Mean flow velocity (m/s).  v = Q / A"""
    A = pipe_area(D)
    if A == 0:
        raise ValueError("Diâmetro não pode ser zero.")
    return Q_m3s / A


def reynolds_number(rho: float, v: float, D: float, mu: float) -> float:
    """Dimensionless Reynolds number.  Re = ρ v D / μ"""
    if mu <= 0:
        raise ValueError("Viscosidade dinâmica deve ser positiva.")
    return rho * v * D / mu


def swamee_jain(Re: float, epsilon: float, D: float) -> float:
    """
    Swamee-Jain explicit approximation for the Darcy friction factor.
    Valid for 5e-6 ≤ ε/D ≤ 5e-2 and 5e3 ≤ Re ≤ 1e8.
    f = 0.25 / [log10(ε/3.7D + 5.74/Re⁰·⁹)]²
    """
    relative_roughness = epsilon / D
    arg = relative_roughness / 3.7 + 5.74 / (Re ** 0.9)
    if arg <= 0:
        raise ValueError("Argumento do logaritmo inválido no Swamee-Jain.")
    return 0.25 / (math.log10(arg) ** 2)


def friction_factor(Re: float, epsilon: float, D: float) -> float:
    """
    Darcy-Weisbach friction factor:
      - Laminar  (Re < 2300):   f = 64 / Re
      - Transition (2300–4000): linear interpolation
      - Turbulent (Re > 4000):  Swamee-Jain
    """
    if Re <= 0:
        raise ValueError("Reynolds deve ser positivo.")
    if Re < 2300:
        return 64.0 / Re
    if Re > 4000:
        return swamee_jain(Re, epsilon, D)
    # Linear interpolation through transition zone
    f_lam  = 64.0 / 2300
    f_turb = swamee_jain(4000, epsilon, D)
    t = (Re - 2300) / (4000 - 2300)
    return f_lam + t * (f_turb - f_lam)


def darcy_weisbach(f: float, L: float, D: float, v: float) -> float:
    """Head loss due to pipe friction (m).  hf = f (L/D) (v²/2g)"""
    return f * (L / D) * (v ** 2 / (2.0 * G))


def kinetic_head(v: float) -> float:
    """Velocity (kinetic) head (m).  hv = v² / 2g"""
    return v ** 2 / (2.0 * G)


def minor_losses(K: float, v: float) -> float:
    """Localised (minor) head losses (m).  hm = K v² / 2g"""
    return K * v ** 2 / (2.0 * G)


def total_dynamic_head(H_static: float, hf: float, hm: float, hv: float) -> float:
    """Total Dynamic Head (m).  TDH = H_static + hf + hm + hv"""
    return H_static + hf + hm + hv


# ---------------------------------------------------------------------------
# System curve
# ---------------------------------------------------------------------------

def system_curve(
    Q_range: np.ndarray,
    Q_design: float,
    H_static: float,
    hf_design: float,
    hm_design: float,
    hv_design: float,
) -> np.ndarray:
    """
    Quadratic system curve H = H_static + K_sys · Q²
    K_sys is determined from design-point losses (all resistances ∝ Q²).
    Q_range and Q_design must share the same unit (typically m³/h).
    """
    if Q_design == 0:
        return np.full_like(Q_range, H_static, dtype=float)
    K_sys = (hf_design + hm_design + hv_design) / (Q_design ** 2)
    return H_static + K_sys * Q_range ** 2


# ---------------------------------------------------------------------------
# Full calculation wrapper
# ---------------------------------------------------------------------------

def calculate_all(
    Q_m3h: float,
    D: float,
    L: float,
    epsilon: float,
    K_minor: float,
    rho: float,
    mu: float,
    H_static: float,
) -> Dict:
    """
    Complete hydraulic calculation for a single-pipe pumping system.
    Returns a dict with all intermediate and final results (SI units).
    """
    if Q_m3h <= 0:
        raise ValueError("Vazão deve ser positiva.")
    if D <= 0:
        raise ValueError("Diâmetro deve ser positivo.")
    if L <= 0:
        raise ValueError("Comprimento deve ser positivo.")
    if epsilon < 0:
        raise ValueError("Rugosidade não pode ser negativa.")
    if rho <= 0:
        raise ValueError("Densidade deve ser positiva.")
    if mu <= 0:
        raise ValueError("Viscosidade deve ser positiva.")

    Q_m3s = Q_m3h / 3600.0
    A     = pipe_area(D)
    v     = flow_velocity(Q_m3s, D)
    Re    = reynolds_number(rho, v, D, mu)
    f     = friction_factor(Re, epsilon, D)
    hf    = darcy_weisbach(f, L, D, v)
    hv    = kinetic_head(v)
    hm    = minor_losses(K_minor, v)
    TDH   = total_dynamic_head(H_static, hf, hm, hv)

    regime = (
        "Laminar" if Re < 2300
        else ("Transição" if Re < 4000 else "Turbulento")
    )

    return {
        # Flow
        "Q_m3s":   Q_m3s,
        "Q_m3h":   Q_m3h,
        "A":       A,
        "v":       v,
        # Reynolds & friction
        "Re":      Re,
        "regime":  regime,
        "f":       f,
        # Losses
        "hf":      hf,
        "hv":      hv,
        "hm":      hm,
        "H_static": H_static,
        "TDH":     TDH,
        # Inputs (for report)
        "D":       D,
        "L":       L,
        "epsilon": epsilon,
        "K_minor": K_minor,
        "rho":     rho,
        "mu":      mu,
    }
