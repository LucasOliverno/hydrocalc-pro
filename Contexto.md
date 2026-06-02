# Calculadora Industrial de Sistemas de Bombeamento

## Visão Geral

Este projeto consiste em uma ferramenta hidráulica voltada para sistemas industriais de bombeamento.

O objetivo é fornecer uma aplicação de engenharia capaz de realizar:

- Cálculos hidráulicos em tubulações
- Geração de curva do sistema
- Comparação de bombas
- Verificação de NPSH
- Análise de cavitação
- Geração de relatórios PDF

A ferramenta possui finalidade educacional, técnica e demonstrativa.

---

# Escopo de Engenharia

A aplicação modela escoamento incompressível de fluidos Newtonianos em tubulações utilizando equações clássicas da mecânica dos fluidos.

Premissas adotadas:

- Regime permanente
- Escoamento monofásico
- Fluido incompressível
- Escoamento totalmente desenvolvido
- Propriedades constantes

---

# Equações Hidráulicas

## Equação da Continuidade

v = Q / A

Onde:
- v = velocidade
- Q = vazão volumétrica
- A = área da seção transversal

---

## Número de Reynolds

Re = (rho * v * D) / mu

Classificação:
- Laminar: Re < 2300
- Transição: 2300–4000
- Turbulento: Re > 4000

---

## Fator de Atrito

Laminar:
f = 64/Re

Turbulento:
Equação de Swamee-Jain:

f = 0.25 / [log10((e/(3.7D)) + (5.74/Re^0.9))]^2

---

## Equação de Darcy-Weisbach

hf = f * (L/D) * (v²/(2g))

Onde:
- hf = perda de carga
- f = fator de atrito
- L = comprimento
- D = diâmetro

---

## Carga Cinética

hv = v²/(2g)

---

## Altura Manométrica Total

TDH =
Carga Estática
+ Perdas por Atrito
+ Perdas Localizadas
+ Carga Cinética

---

# Curva do Sistema

A curva do sistema segue:

Hsistema = Hestática + KQ²

A aplicação gera automaticamente a curva do sistema a partir dos dados do usuário.

---

# Análise de NPSH

NPSH disponível:

NPSHa =
(Patm/(rho*g))
+ elevação de sucção
- perdas na sucção
- carga da pressão de vapor

A aplicação compara:
- NPSHa
- NPSHr

Para identificar risco de cavitação.

---

# Comparação de Bombas

Múltiplas bombas podem ser comparadas simultaneamente.

Critérios avaliados:
- Ponto operacional
- Eficiência
- Consumo energético
- Segurança contra cavitação

---

# Público-Alvo

- Engenheiros químicos
- Engenheiros mecânicos
- Engenheiros de processo
- Engenheiros de mineração
- Engenheiros hidráulicos
- Estudantes de engenharia

---

# Melhorias Futuras

Possíveis expansões:
- Reologia de polpas minerais
- Fluidos não Newtonianos
- Leis de afinidade
- Estimativa de custos
- Otimização energética
- Redes hidráulicas
- Banco de dados de bombas comerciais
- Integração API
- Importação/exportação Excel

---

# Referências Técnicas

Principais referências:
- Crane TP-410
- Fox & McDonald
- Perry's Chemical Engineers' Handbook
- Munson Fundamentals of Fluid Mechanics
- Hydraulic Institute Standards

---

# Deploy

Deploy recomendado:
- Streamlit Cloud

Estrutura:
- Backend modular em Python
- Frontend Streamlit
- Gráficos Plotly
- Relatórios PDF