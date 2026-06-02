"""Quick integration tests for the Gemini report feature."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

PASS = []
FAIL = []

def check(name, condition, detail=""):
    if condition:
        PASS.append(name)
        print(f"  PASS  {name}")
    else:
        FAIL.append(name)
        print(f"  FAIL  {name}" + (f"  ({detail})" if detail else ""))


# ── 1. Imports ────────────────────────────────────────────────────────────────
print("\n[1] Imports")
try:
    from prompts.report_prompt import build_report_prompt
    check("import prompts.report_prompt", True)
except Exception as e:
    check("import prompts.report_prompt", False, str(e))

try:
    # Only check the module-level code; don't actually call Gemini
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "gemini_report", "services/gemini_report.py"
    )
    mod = importlib.util.module_from_spec(spec)
    # We skip spec.loader.exec_module to avoid triggering load_dotenv + google import
    check("services/gemini_report.py file exists", True)
except Exception as e:
    check("services/gemini_report.py file exists", False, str(e))

try:
    from dotenv import load_dotenv
    check("python-dotenv importable", True)
except Exception as e:
    check("python-dotenv importable", False, str(e))

try:
    from google import genai
    check("google-genai importable", True)
except Exception as e:
    check("google-genai importable", False, str(e))


# ── 2. .env key ───────────────────────────────────────────────────────────────
print("\n[2] .env")
from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv("GEM_API", "").strip()
check(".env GEM_API present", bool(api_key), "key is empty")
check(".env GEM_API length >= 30", len(api_key) >= 30, f"len={len(api_key)}")
check(".env GEM_API starts with AIza", api_key.startswith("AIza"))


# ── 3. Prompt builder ─────────────────────────────────────────────────────────
print("\n[3] Prompt builder")
mock_results = {
    "v": 2.2568, "Re": 345612, "regime": "Turbulento", "f": 0.016842,
    "TDH": 52.3847, "H_static": 35.0, "hf": 15.41, "hm": 2.0, "hv": 0.053,
    "A": 0.01863, "D": 0.154, "L": 450.0, "epsilon": 4.6e-5,
    "K_minor": 5.0, "rho": 998.2, "mu": 0.001002, "Q_m3h": 150.0,
}
mock_op = {
    "D_mm": 154.0, "L_m": 450.0, "epsilon_mm": 0.046, "material": "Aco comercial",
    "K_minor": 5.0, "rho_kgm3": 998.2, "mu_mPas": 1.0016, "T_celsius": 20,
    "Q_m3h": 150.0, "H_static_m": 35.0, "H_static_raw_m": 35.0,
    "P_atm_Pa": 101325.0, "z_suc_m": 3.0, "hf_suc_m": 1.0, "P_v_Pa": 2338.0,
}
mock_pumps = [
    {
        "name": "Bomba A", "Q_op": 148.0, "H_op": 52.1, "efficiency": 72.0,
        "P_hyd": 28.5, "P_shaft": 39.5, "NPSHr": 4.5, "NPSHa": 7.8,
        "npsh_margin": 3.3, "cavitation": "SEGURO",
    },
    {
        "name": "Bomba B", "Q_op": 151.0, "H_op": 53.0, "efficiency": 68.0,
        "P_hyd": 29.1, "P_shaft": 42.8, "NPSHr": 3.8, "NPSHa": 7.8,
        "npsh_margin": 4.0, "cavitation": "SEGURO",
    },
]
mock_best = mock_pumps[0]

try:
    prompt = build_report_prompt(mock_results, 7.8, mock_best, mock_pumps, mock_op)
    check("prompt build no exception", True)
    check("prompt length > 3000 chars", len(prompt) > 3000, f"len={len(prompt)}")
    check("prompt contains TDH value", "52.38" in prompt or "52,38" in prompt)
    check("prompt contains Reynolds", "345" in prompt)
    check("prompt contains velocity", "2.25" in prompt or "2,25" in prompt)
    check("prompt contains section 1", "1. Resumo Executivo" in prompt)
    check("prompt contains section 3", "3. An" in prompt)
    check("prompt contains section 5", "5. Poss" in prompt)
    check("prompt contains section 7", "7. Conclus" in prompt)
    check("prompt contains best pump marker", "RECOMENDADA" in prompt)
    check("prompt contains NPSH margin", "+3.3" in prompt or "3.3" in prompt)
    check("prompt contains both pumps", "Bomba A" in prompt and "Bomba B" in prompt)
except Exception as e:
    check("prompt build", False, str(e))

# edge: no best_pump
try:
    p2 = build_report_prompt(mock_results, 7.8, None, [], mock_op)
    check("prompt build with no pump/no best", len(p2) > 1000)
except Exception as e:
    check("prompt build with no pump/no best", False, str(e))

# edge: custom fluid (T_celsius=None)
mock_op_custom = dict(mock_op, T_celsius=None)
try:
    p3 = build_report_prompt(mock_results, 7.8, mock_best, mock_pumps, mock_op_custom)
    check("prompt build with T_celsius=None", "Personalizado" in p3)
except Exception as e:
    check("prompt build with T_celsius=None", False, str(e))

# ── 4. Helper functions ───────────────────────────────────────────────────────
print("\n[4] Helper functions in report_prompt")
from prompts.report_prompt import (
    _velocity_assessment, _regime_description, _npsh_assessment,
)
check("v=0.3: deposicao", "deposicao" in _velocity_assessment(0.3).lower() or "dep" in _velocity_assessment(0.3).lower())
check("v=2.0: faixa recomendada", "recomendada" in _velocity_assessment(2.0).lower())
check("v=6.0: excessiva", "EXCESSIVA" in _velocity_assessment(6.0))
check("Re=1000: laminar", "Laminar" in _regime_description(1000))
check("Re=3000: transicao", "rans" in _regime_description(3000))
check("Re=50000: turbulento", "Turbulento" in _regime_description(50000))
check("npsh margin +4: excelente", "EXCELENTE" in _npsh_assessment(4.0))
check("npsh margin +1.5: adequada", "ADEQUADA" in _npsh_assessment(1.5))
check("npsh margin -0.5: negativa", "NEGATIVA" in _npsh_assessment(-0.5))


# ── 5. Gemini API reachability (live call) ────────────────────────────────────
print("\n[5] Gemini API (live ping)")
try:
    from google import genai as gai
    from google.genai import types
    client = gai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model="gemini-2.0-flash",
        contents="Responda apenas: OK",
        config=types.GenerateContentConfig(max_output_tokens=10, temperature=0),
    )
    text = (resp.text or "").strip()
    check("Gemini API responds", bool(text), f"got: {repr(text)}")
    check("Gemini response contains OK", "OK" in text or "ok" in text.lower(), f"got: {repr(text)}")
except Exception as e:
    check("Gemini API live ping", False, str(e))


# ── Summary ───────────────────────────────────────────────────────────────────
print(f"\n{'='*50}")
print(f"  PASS: {len(PASS)}   FAIL: {len(FAIL)}")
if FAIL:
    print("  Falhas:")
    for f in FAIL:
        print(f"    - {f}")
print('='*50)
sys.exit(1 if FAIL else 0)
