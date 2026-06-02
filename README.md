# HydroCalc Pro

> **Professional Hydraulic Pump System Calculator**  
> Built with Python · Streamlit · Plotly · fpdf2

---

## Overview

HydroCalc Pro is an industrial-grade web application for the hydraulic analysis
of pumping systems.  Engineers can specify a piping layout, define multiple pump
alternatives, and instantly obtain:

- Full hydraulic calculation (Darcy-Weisbach, Swamee-Jain friction model)
- Automatically generated system curve  H = f(Q)
- Pump operating points from Q-H curve intersections
- NPSH analysis and cavitation risk assessment
- Multi-pump comparative table with power and efficiency
- Downloadable PDF report with embedded system/pump chart

---

## Features

| Feature | Details |
|---|---|
| **Hydraulic model** | Darcy-Weisbach + Swamee-Jain (explicit Colebrook) |
| **Friction regimes** | Laminar · Transition · Turbulent |
| **System curve** | Quadratic fit  H = H_static + K·Q² |
| **Pump curve fitting** | Least-squares polynomial, any number of points |
| **Operating point** | Sign-change bisection on ΔH(Q) |
| **Power** | Hydraulic + shaft (brake) power, kW and HP |
| **NPSH** | NPSHa vs NPSHr with SAFE / ALERT / CAVITATION status |
| **Multi-pump** | Side-by-side comparison, best pump highlighted |
| **Units** | SI (m, m³/h, kPa) and Imperial (ft, GPM, psi) |
| **Fluid library** | Water auto-properties from 0–100 °C, or custom |
| **PDF report** | Full A4 report via fpdf2, downloadable |
| **Dark / Light** | Respects Streamlit theme; plotly charts adapt |

---

## Equations

### Velocity
```
v = Q / A = 4Q / (π D²)
```

### Reynolds Number
```
Re = ρ v D / μ
```

### Friction Factor
**Laminar** (Re < 2 300):
```
f = 64 / Re
```

**Turbulent** — Swamee-Jain (1976), Re > 4 000:
```
f = 0.25 / [log₁₀(ε/3.7D + 5.74/Re⁰·⁹)]²
```

### Darcy-Weisbach
```
hf = f · (L/D) · v²/(2g)
```

### Minor Losses
```
hm = ΣK · v²/(2g)
```

### Total Dynamic Head (TDH)
```
TDH = H_static + hf + hm + hv
```

### NPSHa
```
NPSHa = P_atm/(ρg) + z_s − hf_s − P_vapor/(ρg)
```

---

## Demo Values

| Parameter | Value |
|---|---|
| Fluid | Water at 20 °C |
| ρ | 998.2 kg/m³ |
| μ | 1.002 mPa·s |
| D | 154 mm (6") |
| L | 450 m |
| ε (commercial steel) | 0.045 mm |
| Q design | 150 m³/h |
| Elevation Δz | 35 m |
| ΣK | 5.0 |

---

## Project Structure

```
hydrocal_pro/
├── app.py            ← Streamlit entry point (UI, orchestration)
├── hydraulics.py     ← Pipe flow calculations (v, Re, f, hf, TDH, system curve)
├── pumps.py          ← Pump curve fitting, operating point, power, comparison
├── npsh.py           ← NPSHa formula + cavitation risk assessment
├── pdf_report.py     ← fpdf2-based PDF report generator
├── utils.py          ← Unit conversions, water properties, formatters
├── requirements.txt  ← Python dependencies
├── README.md         ← This file
└── context.md        ← Engineering reference (models, assumptions, references)
```

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-username/hydrocal-pro.git
cd hydrocal-pro

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate      # Linux/macOS
.venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The browser will open automatically at `http://localhost:8501`.

---

## Deploy to Streamlit Cloud

1. Push this repository to GitHub (public or private).
2. Log in at [share.streamlit.io](https://share.streamlit.io).
3. Click **New app** → select repository → branch → `app.py`.
4. Click **Deploy** — done in ≈ 60 seconds.

No additional configuration required (`requirements.txt` is auto-detected).

---

## Screenshots

> *(add screenshots here after first run)*

| Tab | Description |
|---|---|
| `Inputs & Bombas` | Parameter summary and pump management |
| `Resultados Hidráulicos` | KPIs, loss breakdown pie chart, equations |
| `Curvas do Sistema` | Interactive Plotly H-Q + efficiency chart |
| `Comparação de Bombas` | Table, NPSH cards, power vs efficiency bar chart |
| `Relatório PDF` | One-click report generation and download |

---

## Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Web UI framework |
| `numpy` | Numerical arrays |
| `scipy` | Interpolation (pump efficiency) |
| `pandas` | Tabular display |
| `plotly` | Interactive charts |
| `matplotlib` | Static chart for PDF embedding |
| `fpdf2` | PDF report generation |

---

## References

1. Swamee, P.K. & Jain, A.K. (1976). *Explicit equations for pipe-flow problems.*
   ASCE J. Hydraul. Div., **102**(5), 657–664.
2. Darcy, H. (1857). *Recherches expérimentales relatives au mouvement de l'eau
   dans les tuyaux.* Mallet-Bachelier, Paris.
3. White, F.M. (2016). *Fluid Mechanics*, 8th ed. McGraw-Hill.
4. Kaplan, N. et al. (2005). *Centrifugal and Axial Flow Pumps.* Krieger.
5. Hydraulic Institute Standards (2014). *ANSI/HI 9.6.1 — Rotodynamic Pumps.*

---

## License

MIT — free for academic, commercial, and industrial use.

---

*HydroCalc Pro v1.0 — Professional Hydraulic Pump System Calculator*
