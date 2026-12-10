# -*- coding: utf-8 -*-
import json
import re
from typing import List

from google import genai
from google.genai import types
from pydantic import BaseModel, Field


def repair_latex_json_escapes(text: str) -> str:
    """Repara comandos LaTeX corrompidos quando o JSON interpreta \\t, \\b, \\f, \\r, \\n como caracteres de controle."""
    if not text:
        return ""
    s = str(text)

    # Restaura \t -> \times, \text, \tan, \theta, \triangle, \to, \top
    s = re.sub(r"\t(imes|ext|an|heta|riangle|op|o\b)", r"\\t\1", s)
    # Restaura \b -> \begin, \big, \Big, \binom, \bar, \boldsymbol, \beta
    s = re.sub(r"\x08(egin|ig|inom|ar|oldsymbol|eta)", r"\\b\1", s)
    # Restaura \f -> \frac, \forall
    s = re.sub(r"\x0c(rac|orall)", r"\\f\1", s)
    # Restaura \r -> \right, \rho, \rm
    s = re.sub(r"\r(ight|ho|m\b)", r"\\r\1", s)
    # Restaura \n -> \neq, \not
    s = re.sub(r"\n(eq\b|ot\b)", r"\\n\1", s)

    # Também repara casos onde espaços/caracteres substituíram \times ou \big/ (ex.: "  imes ", " ig/ ")
    s = re.sub(r"(?<![A-Za-z\\])\bimes\b", r"\\times", s)
    s = re.sub(r"(?<![A-Za-z\\])\big/", r"\\div ", s)
    s = re.sub(r"\\big/", r"\\div ", s)
    s = re.sub(r"(?<![A-Za-z\\])\brac\{", r"\\frac{", s)
    s = re.sub(r"(?<![A-Za-z\\])\bdfrac\{", r"\\dfrac{", s)

    # Remove quaisquer caracteres de controle remanescentes (exceto quebra de linha)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", s)
    return s.strip()


class FixacaoItem(BaseModel):
    enunciado: str = Field(
        description=(
            "Exercício ultracondensado pronto para lista de fixação repetitiva em múltiplas colunas. "
            "Para Matemática/Física use $...$ com símbolos simples (use × ou \\\\times, ÷ ou \\\\div, \\\\dfrac{a}{b}, "
            "\\\\begin{cases} ... \\\\end{cases}). Em JSON SEMPRE duplique a barra invertida (\\\\times, \\\\div, \\\\dfrac). "
            "Para outras disciplinas use frase/comando curtíssimo de 1 linha com lacuna '____' quando aplicável."
        )
    )
    gabarito: str = Field(
        description="Resposta curta e direta do exercício (ex.: 'x = 7', '(5, 3)', '12', 'porque', 'Célula vegetal')."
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

    if disciplina in ("Matemática", "Ciências"):
        math_rules = (
            "- Em operações básicas, prefira usar os símbolos Unicode × (multiplicação) e ÷ (divisão) dentro de $...$ "
            "(ex.: `$(15 + 3) × 4 =$`, `$40 - 10 ÷ 2 =$`), pois eles nunca quebram no JSON e o compilador converte automaticamente para \\times e \\div!\n"
            "- Quando precisar de comandos LaTeX (como frações, raízes, potências ou sistemas), SEMPRE escape a barra invertida no JSON usando DUAS barras: `\\\\dfrac{3}{4}`, `\\\\sqrt{25}`, `\\\\begin{cases} x + y = 8 \\\\\\\\ x - y = 2 \\\\end{cases}`. NUNCA use `\\big/` para divisão.\n"
            "- Prefira números inteiros e resultados exatos/limpos para treino fluido de fixação.\n"
            "- Em Geometria, dê as medidas diretamente de forma ultracondensada (ex.: 'Retângulo de base $8\\text{ cm}$ e altura $5\\text{ cm}$. Área = ?', 'Triângulo retângulo com catetos $6$ e $8$. Hipotenusa = ?').\n"
            "- NÃO repita o comando geral em todos os itens — coloque a instrução UMA vez em 'instrucoes_sugeridas'.\n"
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
    cleaned_ex = []
    for item in data.get("exercicios", []):
        cleaned_ex.append({
            "enunciado": repair_latex_json_escapes(item.get("enunciado", "")),
            "gabarito": repair_latex_json_escapes(item.get("gabarito", "")),
        })

    return {
        "instrucoes_sugeridas": repair_latex_json_escapes(data.get("instrucoes_sugeridas", "")),
        "exercicios": cleaned_ex,
    }
