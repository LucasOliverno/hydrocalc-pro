"""
Gemini AI service for technical hydraulic report generation.
Uses the google-genai SDK (Google AI Python SDK — unified, replaces google-generativeai).
"""
from __future__ import annotations
import os
from typing import Optional

from dotenv import load_dotenv
from google import genai
from google.genai import types

from prompts.report_prompt import build_report_prompt

load_dotenv()

_MODEL = "gemini-2.0-flash"

_GENERATION_CONFIG = types.GenerateContentConfig(
    temperature=0.25,
    max_output_tokens=4096,
    candidate_count=1,
)


def _build_client() -> genai.Client:
    api_key = os.getenv("GEM_API", "").strip()
    if not api_key:
        raise EnvironmentError(
            "Chave de API não encontrada.\n"
            "Verifique se o arquivo .env contém: GEM_API=sua_chave_aqui"
        )
    return genai.Client(api_key=api_key)


def generate_technical_report(
    hydraulic_results: dict,
    npsha: float,
    best_pump: Optional[dict],
    pump_results: list[dict],
    operating_params: dict,
) -> str:
    """
    Send hydraulic data to Gemini and return the generated technical report as markdown.

    Parameters
    ----------
    hydraulic_results : Output dict from hydraulics.calculate_all()
    npsha             : NPSHa value in metres
    best_pump         : Best pump result dict (or None)
    pump_results      : Full list of pump comparison result dicts
    operating_params  : Flat dict of input parameters collected from the sidebar

    Returns
    -------
    str — Markdown-formatted technical report

    Raises
    ------
    EnvironmentError : GEM_API key missing from .env
    Exception        : Any Gemini API error (quota, network, content block, etc.)
    """
    client = _build_client()

    prompt = build_report_prompt(
        hydraulic_results=hydraulic_results,
        npsha=npsha,
        best_pump=best_pump,
        pump_results=pump_results,
        operating_params=operating_params,
    )

    response = client.models.generate_content(
        model=_MODEL,
        contents=prompt,
        config=_GENERATION_CONFIG,
    )

    text = response.text
    if not text or not text.strip():
        raise ValueError(
            "A API retornou uma resposta vazia. "
            "Verifique os dados de entrada ou tente novamente."
        )
    return text
