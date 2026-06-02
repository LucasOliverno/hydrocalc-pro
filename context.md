# HydroCalc Pro — Engineering Context

## Scope
Calculates hydraulic performance of single-pipeline pumping systems with
multiple pump alternatives.  All internal calculations use SI units.

---

## Physical Models

### 1. Pipe Flow — Continuity
```
v = Q / A       A = π D² / 4
```

### 2. Reynolds Number
```
Re = ρ v D / μ
```
| Range | Regime |
|---|---|
| Re < 2 300 | Laminar |
| 2 300 ≤ Re < 4 000 | Transition |
| Re ≥ 4 000 | Turbulent |

### 3. Friction Factor

**Laminar** (Hagen-Poiseuille):
```
f = 64 / Re
```

**Turbulent** (Swamee & Jain, 1976 — explicit approximation of Colebrook-White):
```
f = 0.25 / [log₁₀(ε/3.7D + 5.74/Re⁰·⁹)]²
```
Valid: 10⁻⁶ ≤ ε/D ≤ 10⁻², 5×10³ ≤ Re ≤ 10⁸.
Mean error ≤ 3% compared to Colebrook-White.

**Transition zone**: linear interpolation between f_lam(2 300) and f_turb(4 000).

### 4. Darcy-Weisbach Head Loss
```
hf = f · (L/D) · v²/(2g)
```

### 5. Minor (Localised) Losses
```
hm = ΣK · v²/(2g)
```
ΣK is user-supplied; typical values:
- Gate valve (fully open): K = 0.1
- Globe valve: K = 10
- 90° elbow: K = 0.9
- Check valve: K = 2

### 6. Kinetic (Velocity) Head
```
hv = v²/(2g)
```

### 7. Total Dynamic Head
```
TDH = H_static + hf + hm + hv
```
H_static accounts for geometric elevation AND differential tank pressures:
```
H_static = Δz + (P_discharge − P_suction) / (ρ g)
```

### 8. System Curve
Quadratic fit through the origin (resistance proportional to Q²):
```
H_sys(Q) = H_static + K_sys · Q²
K_sys = (hf + hm + hv)_design / Q_design²
```

### 9. NPSHa
```
NPSHa = P_atm/(ρg) + z_s − hf_s − P_vapor/(ρg)
```
- z_s positive → reservoir surface above pump (favourable)
- Recommend NPSHa ≥ NPSHr + 1 m

---

## Water Property Correlations

| Property | Correlation | Source |
|---|---|---|
| Density ρ | 5th-order polynomial in T | NIST / Kell (1975) |
| Viscosity μ | Vogel equation | Vogel (1921) |
| Vapour pressure Pv | Buck equation | Buck (1981) |

---

## Pump Curve Fitting
Least-squares polynomial (degree 2) fitted to user-supplied Q-H data.
Operating point found by bisection on (H_pump − H_system).

---

## Assumptions & Limitations
1. Steady-state, incompressible, single-phase flow.
2. Uniform pipe diameter along the entire route.
3. Pump curves valid only within the tabulated Q range.
4. No fluid phase-change except via NPSH check.
5. Swamee-Jain formula loses accuracy below Re = 5 000; the code uses it
   from Re = 4 000 with a transition blend — expect ~5% error in that zone.

---

## References
- Swamee, P.K. & Jain, A.K. (1976). *Explicit equations for pipe-flow problems.*
  ASCE J. Hydraul. Div., 102(5), 657–664.
- Darcy, H. (1857). *Recherches expérimentales relatives au mouvement de l'eau
  dans les tuyaux.*
- White, F.M. (2016). *Fluid Mechanics*, 8th ed. McGraw-Hill.
- Kaplan, N. et al. (2005). *Centrifugal and Axial Flow Pumps.* Krieger.
- Kell, G.S. (1975). Density, thermal expansivity, and compressibility of
  liquid water. J. Chem. Eng. Data, 20(1), 97–105.
