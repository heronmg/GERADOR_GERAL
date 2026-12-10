# -*- coding: utf-8 -*-
import json
from typing import List

from google import genai
from google.genai import types
from pydantic import BaseModel, Field


class FixacaoItem(BaseModel):
    enunciado: str = Field(
        description=(
            "Exercício ultracondensado pronto para lista de fixação repetitiva em múltiplas colunas. "
            "Para Matemática/Física use notação LaTeX limpa entre $...$ (ex.: '$3x - 5 = 16$', "
            "'$\\begin{cases} x + y = 8 \\\\ x - y = 2 \\end{cases}$', '$\\dfrac{2}{3} + \\dfrac{1}{6} =$'). "
            "Para outras disciplinas use frase/comando curtíssimo de 1 linha com lacuna '____' quando aplicável."
        )
    )
    gabarito: str = Field(
        description="Resposta curta e direta do exercício (ex.: '$x = 7$', '$(5, 3)$', 'porque', 'Célula vegetal')."
    )


class FixacaoResponse(BaseModel):
    instrucoes_sugeridas: str = Field(
        description="Instrução breve de 1 a 2 linhas para o cabeçalho da folha explicando como resolver os exercícios."
    )
    exercicios: List[FixacaoItem]


def generate_fixacao_list(
    api_key: str,
    disciplina: str,
    topicos: str,
    qtd_exercicios: int = 30,
    nivel: str = "Progressivo (do básico ao intermediário)",
    observacoes: str = "",
) -> dict:
    client = genai.Client(api_key=api_key)
    qtd = max(5, min(50, int(qtd_exercicios)))

    obs_block = f"\nOBSERVAÇÕES ESPECÍFICAS DO PROFESSOR:\n{observacoes[:4000]}\n" if observacoes.strip() else ""

    math_rules = ""
    if disciplina in ("Matemática", "Ciências"):
        math_rules = (
            "- Em cálculos, equações, frações, potências e sistemas, use LaTeX limpo entre $...$ "
            "(ex.: `$2x + 4 = 10$`, `$\\dfrac{3}{4} + \\dfrac{1}{2} =$`, `$\\begin{cases} x + y = 8 \\\\ x - y = 2 \\end{cases}$`).\n"
            "- Prefira números inteiros e resultados exatos/limpos para treino fluido de fixação.\n"
            "- NÃO escreva texto longo antes de cada conta (ex.: evite repetir 'Resolva a equação:' em todos os 30 itens — coloque a instrução UMA vez em 'instrucoes_sugeridas' e deixe cada item apenas com a expressão/exercício puro!).\n"
        )
    else:
        math_rules = (
            "- Mantenha cada exercício ULTRACONDENSADO (1 linha curta, máximo ~12 palavras) para caber em 2 ou 3 colunas em meia folha A4.\n"
            "- Coloque o comando geral UMA ÚNICA VEZ em 'instrucoes_sugeridas' e não repita o mesmo comando em todos os itens.\n"
            "- Use '____' (4 underscores) quando houver lacuna para preencher.\n"
        )

    prompt = f"""Você é um professor especialista em elaboração de listas de exercícios de fixação e recuperação rápida para o Ensino Fundamental II.
Gere EXATAMENTE {qtd} exercícios repetitivos e bem graduados de fixação básica sobre:
- Disciplina: {disciplina}
- Conteúdo(s) / Tópico(s): {topicos}
- Nível / Progressão: {nivel}

Regras obrigatórias:
1. Gere EXATAMENTE {qtd} itens distintos em 'exercicios' (sem repetir exercícios idênticos).
2. Organize do mais simples para o ligeiramente mais trabalhoso dentro do conteúdo básico (treino por repetição estruturada).
{math_rules}
3. Use português do Brasil claro. Use R\\$ para reais e \\% para porcentagem.
4. Garanta que TODOS os gabaritos estejam 100% corretos e revisados matematicamente/conceitualmente.
5. Nunca numere o início do campo 'enunciado' (o LaTeX numera automaticamente com 1), 2), 3)...).{obs_block}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=FixacaoResponse,
            temperature=0.45,
            max_output_tokens=8192,
        ),
    )

    data = json.loads(response.text)
    return {
        "instrucoes_sugeridas": data.get("instrucoes_sugeridas", ""),
        "exercicios": data.get("exercicios", []),
    }
