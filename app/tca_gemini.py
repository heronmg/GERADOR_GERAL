# -*- coding: utf-8 -*-
import json
from typing import List, Literal, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .bncc_catalogo import DISCIPLINA_PROFILES, get_disciplina_context
from .fixacao_latex import repair_latex_json_escapes


class PaginaRoteiroTCA(BaseModel):
    numero_pagina: int = Field(description="Número sequencial da página do trabalho escrito (1, 2, 3...)")
    titulo_pagina: str = Field(description="Título claro do foco desta página (ex.: 'O que é uma Equação e os Princípios da Igualdade')")
    subtopicos: List[str] = Field(
        description=(
            "Lista de 3 a 4 diretrizes específicas do que o aluno deve pesquisar, explicar, desenhar ou exemplificar "
            "nesta página manuscrita. Pode usar **Negrito:** no início de cada item (ex.: '**Conceito:** Definir...')."
        )
    )


class QuestaoTCA(BaseModel):
    tipo: Literal["dissertativa_itens", "dissertativa_unica", "vf"] = Field(
        description=(
            "'dissertativa_itens': questão com subitens a), b), c)... para o aluno resolver; "
            "'dissertativa_unica': questão contextualizada, problema ou pergunta dissertativa única; "
            "'vf': questão de classificar afirmativas como Verdadeiras (V) ou Falsas (F)."
        )
    )
    enunciado: str = Field(description="Enunciado claro e completo da questão (sem numerar o início).")
    subitens: List[str] = Field(
        default_factory=list,
        description="Usado em 'dissertativa_itens' (2 a 4 itens curtos sem 'a)') ou em 'vf' (4 afirmativas sem '( )' nem 'a)'). Vazio em 'dissertativa_unica'.",
    )
    duas_colunas_subitens: bool = Field(
        default=False,
        description="True apenas em 'dissertativa_itens' quando os subitens forem curtos (ex.: equações/contas) e ficarem melhores em 2 colunas.",
    )
    visual_latex: Optional[str] = Field(
        default="",
        description="Opcional: esquema TikZ simples (\\begin{tikzpicture}[scale=0.8]...\\end{tikzpicture}) ou tabela curta, sem \\begin{center}. Vazio se não precisar.",
    )
    espaco_cm: float = Field(
        default=2.0,
        description="Espaço vertical em cm para resolução do aluno (ex.: 0.9 para subitens curtos, 1.8 a 2.5 para problemas).",
    )
    gabarito: str = Field(description="Resposta correta completa e passo a passo resumido para o professor corrigir.")


class TCAResponse(BaseModel):
    tema_resumido: str = Field(description="Título curto do conteúdo/tema do TCA (ex.: 'Equações do 1º Grau, Princípios da Igualdade e Problemas')")
    paginas_trabalho: List[PaginaRoteiroTCA] = Field(
        description="Lista com EXATAMENTE qtd_paginas elementos estruturando o trabalho escrito manuscrito página por página."
    )
    questoes: List[QuestaoTCA] = Field(
        description="Lista com EXATAMENTE qtd_questoes exercícios práticos progressivos sobre o tema."
    )


def generate_tca(
    api_key: str,
    disciplina: str,
    ano_serie: str,
    habilidades: str,
    qtd_paginas: int = 2,
    qtd_questoes: int = 10,
    periodo_tipo: str = "Compensação Bimestral",
    incluir_visuais: bool = True,
    observacoes: str = "",
) -> dict:
    client = genai.Client(api_key=api_key)
    n_pag = max(1, min(6, int(qtd_paginas)))
    n_q = max(4, min(20, int(qtd_questoes)))

    disc_profile = DISCIPLINA_PROFILES.get(disciplina, DISCIPLINA_PROFILES["Matemática"])
    disc_ctx = get_disciplina_context(disciplina, ano_serie, habilidades)
    ctx_block = f"\n\n{disc_ctx}\nUse o contexto do livro didático PNLD 2024 como referência conceitual fiel à série." if disc_ctx else ""
    obs_block = f"\n\nOBSERVAÇÕES DO PROFESSOR:\n{observacoes[:5000]}" if observacoes.strip() else ""

    visual_rule = (
        f"Em 1 ou 2 questões em que ajudar muito ({disc_profile['dica_visual']}), inclua um esquema TikZ simples "
        "(\\begin{tikzpicture}[scale=0.8]...\\end{tikzpicture}) ou tabela curta em 'visual_latex' (sem \\begin{center} e sem \\includegraphics)."
        if incluir_visuais
        else "Deixe 'visual_latex' vazio em todas as questões."
    )

    prompt = f"""Você é um professor especialista em {disciplina} do Ensino Fundamental II (BNCC) elaborando um **Roteiro de Trabalho de Compensação de Ausência (TCA)** completo, organizado e rigoroso.

Dados do TCA:
- Disciplina: {disciplina}
- Ano/Série: {ano_serie}
- Período: {periodo_tipo}
- Habilidades BNCC / Conteúdos: {habilidades}

ETAPA 1 — TRABALHO ESCRITO MANUSCRITO (EXATAMENTE {n_pag} PÁGINA(S)):
- Estruture 'paginas_trabalho' com EXATAMENTE {n_pag} página(s) numeradas de 1 até {n_pag}.
- Cada página deve ter um 'titulo_pagina' claro e 3 a 4 'subtopicos' objetivos orientando o que o aluno deve pesquisar, definir, desenhar/esquematizar e exemplificar à mão em folha de almaço ou sulfite pautada.
- Comece cada subtópico com **Rótulo em negrito:** seguido da explicação prática (ex.: '**Conceito:** Definir o que é...').

ETAPA 2 — LISTA DE EXERCÍCIOS PRÁTICOS (EXATAMENTE {n_q} QUESTÕES):
- Gere EXATAMENTE {n_q} questões bem graduadas (do básico ao aplicado/contextualizado) cobrindo os conteúdos do trabalho escrito.
- Misture de forma equilibrada:
  * Questões 'dissertativa_itens' (com 2 a 4 subitens progressivos a), b), c)...),
  * Questões 'dissertativa_unica' (problemas contextualizados ou perguntas reflexivas/aplicadas),
  * E finalize com 1 questão do tipo 'vf' (4 afirmativas conceituais para classificar em Verdadeiro ou Falso).
- {visual_rule}

Regras obrigatórias de segurança LaTeX / JSON:
1. Escreva em português do Brasil claro e formal-didático.
2. Em expressões matemáticas, use $...$ com × e ÷ (ou comandos LaTeX com barra DUPLICADA no JSON: \\\\dfrac{{a}}{{b}}, \\\\times, \\\\div, \\\\sqrt{{x}}). Use R\\$ para reais e \\% para porcentagem.
3. NÃO coloque '1.', 'a)', '( )' no início dos textos de 'enunciado' ou 'subitens' (o LaTeX numera automaticamente).
4. Revise todos os cálculos e forneça um 'gabarito' completo e correto para cada questão.{ctx_block}{obs_block}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TCAResponse,
            temperature=0.5,
            max_output_tokens=8192,
        ),
    )

    data = json.loads(response.text)
    paginas_clean = []
    for p in data.get("paginas_trabalho", []):
        paginas_clean.append({
            "numero_pagina": p.get("numero_pagina", len(paginas_clean) + 1),
            "titulo_pagina": repair_latex_json_escapes(p.get("titulo_pagina", "")),
            "subtopicos": [repair_latex_json_escapes(st) for st in (p.get("subtopicos") or [])],
        })

    questoes_clean = []
    for q in data.get("questoes", []):
        questoes_clean.append({
            "tipo": q.get("tipo", "dissertativa_unica"),
            "enunciado": repair_latex_json_escapes(q.get("enunciado", "")),
            "subitens": [repair_latex_json_escapes(si) for si in (q.get("subitens") or [])],
            "duas_colunas_subitens": bool(q.get("duas_colunas_subitens", False)),
            "visual_latex": repair_latex_json_escapes(q.get("visual_latex", "") or ""),
            "espaco_cm": float(q.get("espaco_cm") or 2.0),
            "gabarito": repair_latex_json_escapes(q.get("gabarito", "")),
        })

    return {
        "tema_resumido": repair_latex_json_escapes(data.get("tema_resumido", "")),
        "paginas_trabalho": paginas_clean,
        "questoes": questoes_clean,
    }
