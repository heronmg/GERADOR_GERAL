# -*- coding: utf-8 -*-
import json
from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from .bncc_catalogo import DISCIPLINA_PROFILES, get_disciplina_context


class ReferenceText(BaseModel):
    id: str = Field(description="Identificador curto, ex.: 'Texto I', 'Texto II', 'Documento I'")
    titulo: str = Field(description="Título do texto de referência")
    genero: str = Field(description="Gênero textual (ex.: Crônica, Notícia, Fonte Histórica, Artigo Científico, Short Story)")
    conteudo: str = Field(description="Corpo completo do texto de referência (2 a 4 parágrafos bem escritos e adequados à série)")
    fonte: str = Field(description="Fonte ou crédito (ex.: 'Texto elaborado para fins didáticos.' ou referência adaptada)")


class QuestionItem(BaseModel):
    habilidade: str = Field(description="Código da habilidade BNCC (ex.: EF06LP04, EF08CI02, EF09HI13, EF07MA18)")
    tipo: Literal["objetiva", "dissertativa_itens", "dissertativa_unica"] = Field(
        description=(
            "'objetiva' para múltipla escolha (4 alternativas a–d); "
            "'dissertativa_itens' para questão aberta com subitens a), b), c); "
            "'dissertativa_unica' para questão aberta de resposta única."
        )
    )
    nivel: str = Field(description="Fácil, Média ou Difícil")
    titulo_slide: str = Field(description="Título curto do tópico para o slide de correção")
    texto_ref_id: Optional[str] = Field(
        default="",
        description="Se a questão se basear em um texto de 'textos_base', informe o id exato (ex.: 'Texto I'). Caso contrário, vazio.",
    )
    enunciado: str = Field(description="Enunciado claro e completo da questão")
    visual_latex: Optional[str] = Field(
        default="",
        description=(
            "Opcional: código LaTeX compacto de tabela (\\begin{tabular}{|c|c|}...\\end{tabular}) "
            "ou esquema/diagrama TikZ (\\begin{tikzpicture}[scale=0.7]...\\end{tikzpicture}) sem \\begin{center}. "
            "Use quando enriquecer a questão; deixe vazio se não precisar."
        ),
    )
    alternativas: List[str] = Field(
        default_factory=list,
        description="Se tipo=='objetiva', exatamente 4 alternativas sem prefixo 'a)'. Caso contrário, lista vazia.",
    )
    subitens: List[str] = Field(
        default_factory=list,
        description="Se tipo=='dissertativa_itens', de 2 a 3 subitens sem prefixo 'a)'. Caso contrário, lista vazia.",
    )
    espaco_cm: float = Field(default=1.1, description="Espaço em cm para cálculos (usado em Matemática)")
    linhas_resposta: int = Field(default=4, description="Quantidade de linhas pautadas (2 a 6) para dissertativa_unica")
    gabarito: str = Field(description="Resposta final ou síntese esperada para o gabarito")
    resolucao: str = Field(description="Explicação comentada / expectativa de resposta para o professor e slides")


class ExamResponse(BaseModel):
    textos_base: List[ReferenceText] = Field(
        default_factory=list,
        description="Lista de textos de referência para leitura e interpretação (vazia se qtd_textos_base == 0).",
    )
    questoes: List[QuestionItem]


def generate_multidisciplinary_exam(
    api_key: str,
    disciplina: str,
    ano_serie: str,
    habilidades: str,
    qtd_objetivas: int,
    qtd_dissertativas_itens: int,
    qtd_dissertativas_unicas: int,
    qtd_textos_base: int,
    dificuldade: str,
    observacoes: str = "",
    incluir_visuais: bool = True,
) -> dict:
    client = genai.Client(api_key=api_key)
    total = qtd_objetivas + qtd_dissertativas_itens + qtd_dissertativas_unicas
    profile = DISCIPLINA_PROFILES.get(disciplina, DISCIPLINA_PROFILES["Matemática"])
    dica_visual = profile["dica_visual"]

    if qtd_textos_base > 0:
        texto_instr = (
            f"Gere exatamente {qtd_textos_base} texto(s) de referência em 'textos_base' ('Texto I', 'Texto II'...), "
            f"ricos, coerentes com {disciplina} do {ano_serie} e diretamente explorados pelas questões (vincule via 'texto_ref_id'). "
            + (
                "Como a disciplina é Língua Inglesa, escreva os textos de referência em inglês adequado ao nível escolar e formule os enunciados em português (ou bilíngue simples)."
                if disciplina == "Língua Inglesa"
                else ""
            )
        )
    else:
        texto_instr = "Deixe 'textos_base' como lista vazia []."

    visual_instr = (
        f"Sempre que fizer sentido pedagógico em {disciplina} ({dica_visual}), inclua uma tabela "
        "\\begin{tabular}{|l|l|}...\\end{tabular} ou um diagrama/esquema TikZ simples e válido "
        "(\\begin{tikzpicture}[scale=0.75]...\\end{tikzpicture}) em 'visual_latex' usando apenas bibliotecas padrão "
        "(shapes.geometric, angles, quotes, calc, positioning, arrows.meta). Nunca use comandos externos ou \\includegraphics no TikZ."
        if incluir_visuais
        else "Deixe 'visual_latex' vazio em todas as questões."
    )

    mat_block = ""
    disc_ctx = get_disciplina_context(disciplina, ano_serie, habilidades)
    if disc_ctx:
        mat_block = f"\n\n{disc_ctx}\nUse essas referências apenas para calibrar nível, abordagem temática, estilo de questão e distratores realistas (crie questões originais, sem copiar literalmente)."

    obs_block = ""
    if observacoes.strip():
        obs_block = f"\n\nORIENTAÇÕES EXTRAS DO PROFESSOR:\n{observacoes[:6000]}"

    prompt = f"""Você é um professor especialista em {disciplina} do Ensino Fundamental II (BNCC) elaborando uma prova bimestral completa.
Crie uma avaliação para:
- Disciplina: {disciplina}
- Ano/Série: {ano_serie}
- Habilidades BNCC / Temas: {habilidades}
- Perfil de dificuldade: {dificuldade}

Distribuição obrigatória de questões (total = {total}):
- {qtd_objetivas} questão(ões) 'objetiva' (4 alternativas a–d).
- {qtd_dissertativas_itens} questão(ões) 'dissertativa_itens' (com 2 a 3 subitens a, b, c).
- {qtd_dissertativas_unicas} questão(ões) 'dissertativa_unica' (resposta aberta única).

Textos de referência:
- {texto_instr}

Esquemas visuais e tabelas:
- {visual_instr}

Regras obrigatórias de qualidade e LaTeX:
1. Escreva em português do Brasil claro e adequado ao {ano_serie} (exceto trechos em inglês na disciplina de Língua Inglesa).
2. Caso use expressões matemáticas, potências, frações, fórmulas químicas/físicas ou símbolos, envolva-os em $...$ (ex.: $H_2O$, $10^3$, $\\dfrac{{1}}{{2}}$, $90^\\circ$). Use R\\$ para reais e \\% para porcentagem.
3. NÃO coloque 'a)', 'b)', 'c)', 'd)' no início dos itens de 'alternativas' nem de 'subitens'.
4. Em 'gabarito' e 'resolucao', forneça respostas corretas, objetivas e úteis para a correção pelo professor.{mat_block}{obs_block}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExamResponse,
            temperature=0.65,
        ),
    )

    data = json.loads(response.text)
    return {
        "textos_base": data.get("textos_base", []),
        "questoes": data.get("questoes", []),
    }
