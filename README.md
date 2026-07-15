# HydroCalc Pro

> **Industrial Hydraulic Pump System Calculator**  
> Built with Python · Streamlit · Plotly · Gemini API · fpdf2

**[Live demo](https://hydrocalc-pro-ntyrvzj9ztu8jqtym9bmz9.streamlit.app/)** · [GitHub](https://github.com/LucasOliverno/hydrocalc-pro)

---

## Overview

HydroCalc Pro is an industrial-grade web application for the hydraulic analysis
of pumping systems. Engineers describe a piping layout, register multiple pump
alternatives, and instantly get:

- Full hydraulic calculation (Darcy-Weisbach, Swamee-Jain friction model)
- Automatically generated system curve H = f(Q)
- Pump operating points from Q-H curve intersections
- NPSH analysis and cavitation risk assessment
- Multi-pump comparative table with power and efficiency
- Downloadable PDF report with embedded system/pump chart
- AI-generated technical report (Gemini) that interprets the results and flags issues

---

## Features

| Feature | Details |
|---|---|
| **Hydraulic model** | Darcy-Weisbach + Swamee-Jain (explicit Colebrook) |
| **Friction regimes** | Laminar · Transition · Turbulent |
| **System curve** | Quadratic fit H = H_static + K·Q² |
| **Pump curve fitting** | Least-squares polynomial, any number of points |
| **Operating point** | Sign-change bisection on ΔH(Q) |
| **Power** | Hydraulic + shaft (brake) power, kW and HP |
| **NPSH** | NPSHa vs NPSHr with SAFE / ALERT / CAVITATION status |
| **Multi-pump** | Add/remove pumps at runtime, side-by-side comparison, best pump highlighted |
| **Units** | SI (m, m³/h, kPa) and Imperial (ft, GPM, psi) |
| **Fluid library** | Water auto-properties from 0–100 °C, or custom fluid |
| **PDF report** | Full A4 report via fpdf2, downloadable |
| **AI report** | Gemini-generated technical write-up of the current results (Markdown/.txt export) |
| **Dark / Light** | Respects Streamlit theme; Plotly charts adapt |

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
hydrocalc-pro/
├── app.py                      ← Streamlit entry point (UI, tabs, orchestration)
├── hydraulics.py                ← Pipe flow calculations (v, Re, f, hf, TDH, system curve)
├── pumps.py                     ← Pump curve fitting, operating point, power, comparison
├── npsh.py                      ← NPSHa formula + cavitation risk assessment
├── pdf_report.py                 ← fpdf2-based PDF report generator
├── utils.py                     ← Unit conversions, water properties, formatters
├── services/
│   └── gemini_report.py          ← Gemini API client for the AI technical report
├── prompts/
│   └── report_prompt.py          ← Prompt template fed to Gemini
├── _test_integration.py          ← Lightweight smoke tests for the AI report wiring
├── .streamlit/config.toml       ← Streamlit theme/config
├── requirements.txt              ← Python dependencies
├── README.md                     ← This file
└── context.md                    ← Engineering reference (models, assumptions, references)
```

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/LucasOliverno/hydrocalc-pro.git
cd hydrocalc-pro

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate      # Linux/macOS
.venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) enable the AI report tab
#    Create a .env file in the project root:
echo "GEM_API=your_gemini_api_key" > .env

# 5. Run the app
streamlit run app.py
```

The browser will open automatically at `http://localhost:8501`.
Without a `GEM_API` key, every tab works normally except **Relatório IA**.

---

## Deploy to Streamlit Cloud

1. Push this repository to GitHub (public or private).
2. Log in at [share.streamlit.io](https://share.streamlit.io).
3. Click **New app** → select repository → branch → `app.py`.
4. Add `GEM_API` under **Settings → Secrets** if you want the AI report tab enabled.
5. Click **Deploy** — done in ≈ 60 seconds.

`requirements.txt` is auto-detected, no other configuration required.

---

## Screenshots

See the live app: **[hydrocalc-pro.streamlit.app](https://hydrocalc-pro-ntyrvzj9ztu8jqtym9bmz9.streamlit.app/)**

| Tab | Description |
|---|---|
| `Inputs & Bombas` | Parameter summary and pump management (add/remove pumps) |
| `Resultados` | KPIs, loss breakdown pie chart, equations, NPSH status |
| `Curvas` | Interactive Plotly H-Q + efficiency chart, operating points |
| `Comparação` | Comparative table, NPSH cards, power vs efficiency bar chart |
| `Relatório` | One-click PDF report generation and download |
| `Relatório IA` | Gemini-generated technical write-up, exportable as .txt / .md |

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
| `google-genai` | Gemini API client for the AI technical report |
| `python-dotenv` | Loads `GEM_API` from `.env` |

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
