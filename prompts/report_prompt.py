"""
Template do prompt enviado ao Gemini para geração de relatório técnico hidráulico.
Separado do serviço para facilitar ajuste fino sem tocar na lógica de API.
"""
from __future__ import annotations
from typing import Optional


def _velocity_assessment(v: float) -> str:
    if v < 0.5:
        return "ABAIXO DO MÍNIMO — risco de deposição de sólidos e crescimento biológico"
    if v < 1.0:
        return "Abaixo do recomendado para linhas industriais (faixa ideal: 1,0–3,0 m/s)"
    if v <= 3.0:
        return "Dentro da faixa recomendada para tubulações industriais (1,0–3,0 m/s)"
    if v <= 5.0:
        return "Elevada — monitorar desgaste por erosão e geração de ruído"
    return "EXCESSIVA — alto risco de erosão acelerada, ruído e golpe de aríete"


def _regime_description(re: float) -> str:
    if re < 2300:
        return f"Laminar (Re = {re:,.0f} < 2.300) — escoamento em camadas paralelas, viscosidade dominante, f = 64/Re"
    if re < 4000:
        return (
            f"Transição (Re = {re:,.0f}, 2.300–4.000) — regime instável, oscilações "
            f"intermitentes entre laminar e turbulento"
        )
    return (
        f"Turbulento (Re = {re:,.0f} ≥ 4.000) — escoamento caótico, fator de atrito "
        f"calculado por Swamee-Jain (aproximação Colebrook-White)"
    )


def _npsh_assessment(margin: float) -> str:
    if margin >= 3.0:
        return f"EXCELENTE ({margin:+.3f} m) — margem ampla, operação segura sem restrições"
    if margin >= 1.0:
        return f"ADEQUADA ({margin:+.3f} m) — atende à recomendação mínima de 1,0 m (HI 9.6.1)"
    if margin >= 0.0:
        return f"CRÍTICA ({margin:+.3f} m) — abaixo de 1,0 m; monitoramento contínuo obrigatório"
    return f"NEGATIVA ({margin:+.3f} m) — RISCO IMINENTE DE CAVITAÇÃO; operação inadmissível"


def _build_pumps_block(
    pump_results: list[dict],
    best_pump: Optional[dict],
) -> str:
    if not pump_results:
        return "  Nenhuma bomba configurada no sistema."

    lines: list[str] = []
    for p in pump_results:
        q_op  = p.get("Q_op")
        h_op  = p.get("H_op")
        eff   = p.get("efficiency")
        p_hyd = p.get("P_hyd")
        p_sh  = p.get("P_shaft")
        npshr = p.get("NPSHr", 0.0)
        npshr_a = p.get("NPSHa", 0.0)
        margin  = npshr_a - npshr
        cav   = p.get("cavitation", "N/D")
        is_best = best_pump and p["name"] == best_pump.get("name", "")

        tag = " ★ RECOMENDADA" if is_best else ""
        line = f"  • {p['name']}{tag}"
        if q_op is not None:
            line += f"\n      Ponto operacional: Q = {q_op:.2f} m³/h  |  H = {h_op:.3f} m"
        if eff is not None:
            line += f"\n      Eficiência no p.o.: η = {eff:.1f}%"
        if p_hyd is not None:
            line += f"\n      Potência hidráulica: P_hid = {p_hyd:.3f} kW"
        if p_sh is not None:
            line += f"\n      Potência no eixo:    P_eixo = {p_sh:.3f} kW"
        line += (
            f"\n      NPSH: NPSHr = {npshr:.2f} m  |  NPSHa = {npshr_a:.3f} m  |  "
            f"Margem = {margin:+.3f} m"
        )
        line += f"\n      Cavitação: {cav}"
        lines.append(line)

    return "\n\n".join(lines)


def build_report_prompt(
    hydraulic_results: dict,
    npsha: float,
    best_pump: Optional[dict],
    pump_results: list[dict],
    operating_params: dict,
) -> str:
    r  = hydraulic_results
    op = operating_params

    tdh = r.get("TDH", 1.0) or 1.0
    pct_est  = r.get("H_static", 0) / tdh * 100
    pct_hf   = r.get("hf", 0)       / tdh * 100
    pct_hm   = r.get("hm", 0)       / tdh * 100
    pct_hv   = r.get("hv", 0)       / tdh * 100

    v         = r.get("v", 0.0)
    re        = r.get("Re", 0.0)
    npshr_ref = best_pump.get("NPSHr", 0.0) if best_pump else 0.0
    npsh_mgn  = npsha - npshr_ref

    v_comment     = _velocity_assessment(v)
    regime_desc   = _regime_description(re)
    npsh_comment  = _npsh_assessment(npsh_mgn)
    pumps_block   = _build_pumps_block(pump_results, best_pump)

    temp_str = (
        f"{op.get('T_celsius')} °C"
        if op.get("T_celsius") is not None
        else "Personalizado (não especificado)"
    )

    # Energia consumida estimada para bomba recomendada
    energy_block = ""
    if best_pump and best_pump.get("P_shaft") and best_pump.get("P_shaft", 0) > 0:
        p_sh   = best_pump["P_shaft"]
        kwh_d  = p_sh * 24
        kwh_m  = kwh_d * 30
        energy_block = (
            f"  - Potência no eixo (bomba recomendada): {p_sh:.3f} kW\n"
            f"  - Consumo estimado:  {kwh_d:.1f} kWh/dia  |  {kwh_m:.0f} kWh/mês (30 dias)\n"
            f"  - Eficiência no ponto operacional: {best_pump.get('efficiency', 0):.1f}%"
        )
    else:
        energy_block = "  - Dados de potência não disponíveis para a bomba recomendada."

    prompt = f"""\
Você é um engenheiro hidráulico sênior com 20 anos de experiência em sistemas industriais \
de bombeamento. Sua especialidade inclui análise de desempenho, eficiência energética, \
diagnóstico de falhas e conformidade com normas (HI, ISO 9906, API 610, ANSI/ASME).

Gere um **relatório técnico formal** em **português brasileiro (PT-BR)** com base \
exclusivamente nos dados abaixo. NÃO invente valores. Cite os números fornecidos.

O relatório deve parecer escrito por um engenheiro experiente: objetivo, quantitativo, \
com análise crítica e recomendações acionáveis.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DADOS DO SISTEMA — HydroCalc Pro v1.0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

▌ TUBULAÇÃO
  - Diâmetro interno (D):       {op.get('D_mm', 0):.1f} mm  ({op.get('D_mm', 0) / 25.4:.3f} pol.)
  - Comprimento total (L):      {op.get('L_m', 0):.1f} m
  - Material:                   {op.get('material', 'N/D')}
  - Rugosidade absoluta (ε):    {op.get('epsilon_mm', 0):.5f} mm
  - Rugosidade relativa (ε/D):  {r.get('epsilon', 0.045e-3) / r.get('D', 0.154):.2e}
  - Perdas localizadas (ΣK):    {op.get('K_minor', 0):.2f}  (soma dos coeficientes K)

▌ FLUIDO
  - Tipo:                       Água
  - Temperatura:                {temp_str}
  - Densidade (ρ):              {op.get('rho_kgm3', 0):.2f} kg/m³
  - Viscosidade dinâmica (μ):   {op.get('mu_mPas', 0):.4f} mPa·s
  - Pressão de vapor (Pv):      {op.get('P_v_Pa', 0):.1f} Pa

▌ CONDIÇÕES OPERACIONAIS
  - Vazão de projeto (Q):       {op.get('Q_m3h', 0):.2f} m³/h  ({op.get('Q_m3h', 0) / 3.6:.5f} m³/s)
  - Elevação geométrica (Δz):   {op.get('H_static_raw_m', 0):.3f} m
  - Altura estática total:      {op.get('H_static_m', 0):.3f} m  (inclui diferencial de pressão)
  - Pressão atmosférica:        {op.get('P_atm_Pa', 0) / 1000:.3f} kPa
  - Elevação de sucção (z_s):   {op.get('z_suc_m', 0):.2f} m  (positivo = tanque acima da bomba)
  - Perdas na linha de sucção:  {op.get('hf_suc_m', 0):.2f} m

▌ RESULTADOS HIDRÁULICOS CALCULADOS
  - Área da seção (A):          {r.get('A', 0) * 1e4:.2f} cm²
  - Velocidade média (v):       {v:.4f} m/s  → {v_comment}
  - Número de Reynolds (Re):    {re:,.0f}
  - Regime de escoamento:       {regime_desc}
  - Fator de atrito Darcy (f):  {r.get('f', 0):.6f}

▌ DECOMPOSIÇÃO DO TDH
  - Altura estática:            {r.get('H_static', 0):.4f} m  ({pct_est:.1f}% do TDH)
  - Perda friccional (hf):      {r.get('hf', 0):.4f} m  ({pct_hf:.1f}% do TDH)
  - Perdas localizadas (hm):    {r.get('hm', 0):.4f} m  ({pct_hm:.1f}% do TDH)
  - Carga cinética (hv):        {r.get('hv', 0):.5f} m  ({pct_hv:.1f}% do TDH)
  - TDH TOTAL:                  {r.get('TDH', 0):.4f} m

▌ ANÁLISE DE NPSH
  - NPSHa (disponível):         {npsha:.4f} m
  - NPSHr (bomba recomendada):  {npshr_ref:.2f} m
  - Margem de NPSH:             {npsh_mgn:+.4f} m  → {npsh_comment}

▌ BALANÇO ENERGÉTICO
{energy_block}

▌ BOMBAS CADASTRADAS NO SISTEMA
{pumps_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ESTRUTURA OBRIGATÓRIA DO RELATÓRIO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Gere o relatório com EXATAMENTE as seções a seguir, em markdown:

# RELATÓRIO TÉCNICO — SISTEMA DE BOMBEAMENTO INDUSTRIAL
**Projeto:** Análise de Sistema de Bombeamento
**Ferramenta:** HydroCalc Pro v1.0 (Darcy-Weisbach · Swamee-Jain · NPSH)
**Emitido por:** [Engenheiro de Processo — Análise Automática]

---

## 1. Resumo Executivo
Sintetize o estado geral do sistema em 2 a 3 parágrafos. Mencione os pontos mais críticos \
e a conclusão principal sobre a adequação do sistema para a condição de projeto.

## 2. Dados Operacionais
Apresente os principais parâmetros em formato de tabela markdown organizada. \
Inclua tubulação, fluido, operação e bomba selecionada.

## 3. Análise Hidráulica
Analise detalhadamente: velocidade do escoamento, número de Reynolds, fator de atrito \
(comente a equação utilizada e sua validade no regime calculado), decomposição percentual \
do TDH, e o significado físico de cada componente de perda.

## 4. Diagnóstico de Eficiência
Avalie a eficiência energética do sistema e das bombas. Compare as bombas disponíveis. \
Calcule o consumo energético estimado. Identifique onde há desperdício.

## 5. Possíveis Problemas
Liste todos os riscos e problemas identificados, com subtítulos por categoria. \
Avalie: risco de cavitação, regime de escoamento inadequado, velocidade fora da faixa, \
perdas excessivas, eficiência abaixo do ideal, golpe de aríete, vibração, etc.

## 6. Recomendações Técnicas
Lista priorizada de ações concretas. Inclua referências a normas quando aplicável \
(HI 9.6.1, ISO 9906, API 610, ANSI/ASME B31.3). Seja específico e quantitativo.

## 7. Conclusão
Parágrafo final de síntese técnica com veredicto sobre a aptidão do sistema para \
operação contínua e indicação da próxima revisão recomendada.

---

INSTRUÇÕES FINAIS:
- Use markdown com tabelas, negrito e listas estruturadas.
- Cite os valores numéricos exatos dos dados fornecidos.
- Linguagem formal de engenharia, PT-BR.
- Não mencione que você é uma IA. Escreva como um engenheiro.
- Não repita os dados brutos sem análise — interprete cada valor.
"""
    return prompt
