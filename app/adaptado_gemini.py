# -*- coding: utf-8 -*-
import json
from typing import List, Literal, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from .bncc_catalogo import DISCIPLINA_PROFILES, get_disciplina_context
from .perfis_inclusao import NIVEIS_APOIO, PERFIS_DEFICIENCIA


class AdaptedReferenceText(BaseModel):
    id: str = Field(description="Identificador curto, ex.: 'Texto I', 'Texto II'")
    titulo: str = Field(description="Título curto e claro do texto de apoio")
    genero: str = Field(description="Gênero textual simples, ex.: 'Texto Informativo', 'História Curta', 'Diálogo'")
    conteudo: str = Field(description="Texto bem curto (1 a 2 parágrafos curtos, linguagem acessível e adaptada ao perfil)")
    fonte: str = Field(description="Crédito curto, ex.: 'Texto adaptado para fins didáticos.'")


class MatchPair(BaseModel):
    esquerda: str = Field(description="Item curto da coluna da esquerda (conceito, palavra, exemplo ou pergunta curta)")
    direita: str = Field(description="Correspondente correto da coluna da direita (definição curta, resultado ou par)")


class VFStatement(BaseModel):
    afirmacao: str = Field(description="Afirmação curta, literal e direta sobre o tema essencial")
    correta: bool = Field(description="True se a afirmação for Verdadeira, False se for Falsa")


class AdaptedQuestionItem(BaseModel):
    habilidade: str = Field(description="Código da habilidade BNCC (ex.: EF06MA01, EF07CI02, EF08HI05)")
    tipo: Literal[
        "objetiva_adaptada",
        "ligar_colunas",
        "completar_banco",
        "vf_visual",
        "ordenar_passos",
        "aberta_guiada",
    ] = Field(
        description=(
            "'objetiva_adaptada': múltipla escolha simplificada (2 ou 3 alternativas); "
            "'ligar_colunas': associar/ligar coluna A com coluna B; "
            "'completar_banco': completar frases curtas usando um banco de palavras; "
            "'vf_visual': marcar Verdadeiro ou Falso em afirmações curtas; "
            "'ordenar_passos': numerar etapas/fatos em ordem (1, 2, 3...); "
            "'aberta_guiada': resposta curta guiada (ou espaço para desenho/cálculo)."
        )
    )
    comando_curto: str = Field(
        description="Rótulo curto de orientação visual (ex.: 'Marque a resposta certa', 'Ligue os pares', 'Complete com o banco de palavras')"
    )
    enunciado: str = Field(description="Enunciado claro, curto e adaptado ao perfil de deficiência")
    dica: Optional[str] = Field(
        default="",
        description="Dica amigável ou exemplo resolvido curto para apoiar o estudante (vazio se não aplicável)",
    )
    texto_ref_id: Optional[str] = Field(
        default="",
        description="Se a questão usar um texto de 'textos_base', informe o id exato (ex.: 'Texto I'). Caso contrário, vazio.",
    )
    visual_latex: Optional[str] = Field(
        default="",
        description=(
            "Opcional: tabela simples (\\begin{tabular}{|l|l|}...\\end{tabular}) ou esquema TikZ muito limpo "
            "(\\begin{tikzpicture}[scale=0.8]...\\end{tikzpicture}) sem \\begin{center}. Deixe vazio se não precisar."
        ),
    )
    alternativas: List[str] = Field(
        default_factory=list,
        description="Usado APENAS em 'objetiva_adaptada': lista com exatamente num_alternativas opções curtas, sem prefixo 'a)'.",
    )
    pares_ligar: List[MatchPair] = Field(
        default_factory=list,
        description="Usado APENAS em 'ligar_colunas': lista com 3 a 4 pares (esquerda -> direita correta).",
    )
    banco_palavras: List[str] = Field(
        default_factory=list,
        description="Usado APENAS em 'completar_banco': lista de 3 a 4 palavras/expressões curtas (em ordem embaralhada) para preencher as lacunas.",
    )
    frases_lacunas: List[str] = Field(
        default_factory=list,
        description="Usado APENAS em 'completar_banco': lista de 2 a 4 frases curtas contendo '____' exatamente onde entra a palavra do banco.",
    )
    afirmacoes_vf: List[VFStatement] = Field(
        default_factory=list,
        description="Usado APENAS em 'vf_visual': lista de 3 a 4 afirmações curtas com booleano 'correta'.",
    )
    passos_ordenar: List[str] = Field(
        default_factory=list,
        description="Usado APENAS em 'ordenar_passos': lista de 3 a 4 etapas/fatos curtos JÁ EM ORDEM EMBARALHADA para o aluno numerar 1, 2, 3...",
    )
    linhas_resposta: int = Field(
        default=3,
        description="Usado em 'aberta_guiada': número de linhas altas para resposta (1 a 4).",
    )
    espaco_desenho_cm: float = Field(
        default=0.0,
        description="Usado em 'aberta_guiada': se pedir desenho, esquema ou cálculo, informe 3.0 a 4.0; caso contrário 0.0.",
    )
    gabarito: str = Field(description="Resposta correta completa e clara para o professor (incluindo pares, ordem ou palavras preenchidas)")
    mediacao_professor: str = Field(
        description="Sugestão prática de 1 a 2 frases sobre como mediar/aplicar esta questão com o estudante"
    )


class AdaptedExamResponse(BaseModel):
    orientacoes_mediacao_geral: List[str] = Field(
        description="Lista de 3 a 4 orientações práticas para o professor ou mediador AEE aplicar esta atividade."
    )
    textos_base: List[AdaptedReferenceText] = Field(
        default_factory=list,
        description="Lista de textos curtos de apoio (vazia se qtd_textos_base == 0).",
    )
    questoes: List[AdaptedQuestionItem]


def generate_adapted_activity(
    api_key: str,
    disciplina: str,
    ano_serie: str,
    habilidades: str,
    perfil_id: str = "DI",
    nivel_apoio_id: str = "apoio_moderado",
    num_alternativas: int = 3,
    qtd_objetivas: int = 2,
    qtd_ligar: int = 1,
    qtd_completar: int = 1,
    qtd_vf: int = 1,
    qtd_ordenar: int = 0,
    qtd_abertas: int = 1,
    qtd_textos_base: int = 1,
    incluir_dicas: bool = True,
    incluir_visuais: bool = True,
    observacoes: str = "",
    modo_avaliacao_1folha: bool = False,
) -> dict:
    client = genai.Client(api_key=api_key)

    perfil = PERFIS_DEFICIENCIA.get(perfil_id, PERFIS_DEFICIENCIA["DI"])
    nivel = NIVEIS_APOIO.get(nivel_apoio_id, NIVEIS_APOIO["apoio_moderado"])
    disc_profile = DISCIPLINA_PROFILES.get(disciplina, DISCIPLINA_PROFILES["Matemática"])
    num_alt = 2 if num_alternativas <= 2 else (4 if num_alternativas >= 4 else 3)

    dist_lines = []
    if qtd_objetivas > 0:
        dist_lines.append(
            f"- {qtd_objetivas} questão(ões) do tipo 'objetiva_adaptada' com EXATAMENTE {num_alt} alternativas curtas e bem distintas em 'alternativas'."
        )
    if qtd_ligar > 0:
        dist_lines.append(
            f"- {qtd_ligar} questão(ões) do tipo 'ligar_colunas' com 3 a 4 pares claros e curtos em 'pares_ligar' (cada item com 'esquerda' e sua 'direita' correta; o sistema embaralha a direita automaticamente)."
        )
    if qtd_completar > 0:
        dist_lines.append(
            f"- {qtd_completar} questão(ões) do tipo 'completar_banco' com 3 a 4 palavras em 'banco_palavras' e 3 a 4 frases curtas em 'frases_lacunas' contendo '____' na lacuna."
        )
    if qtd_vf > 0:
        dist_lines.append(
            f"- {qtd_vf} questão(ões) do tipo 'vf_visual' com 3 a 4 afirmações curtas e literais em 'afirmacoes_vf' (misture verdadeiras e falsas)."
        )
    if qtd_ordenar > 0:
        dist_lines.append(
            f"- {qtd_ordenar} questão(ões) do tipo 'ordenar_passos' com 3 a 4 etapas curtas em 'passos_ordenar' JÁ EMBARALHADAS para o aluno numerar 1, 2, 3... (informe a ordem correta em 'gabarito')."
        )
    if qtd_abertas > 0:
        dist_lines.append(
            f"- {qtd_abertas} questão(ões) do tipo 'aberta_guiada' pedindo resposta curta, simples e direta (2 a 3 linhas; use 'espaco_desenho_cm': 3.5 se pedir desenho/esquema/cálculo)."
        )

    total = qtd_objetivas + qtd_ligar + qtd_completar + qtd_vf + qtd_ordenar + qtd_abertas

    if qtd_textos_base > 0:
        texto_instr = (
            f"Gere exatamente {qtd_textos_base} texto(s) de apoio MUITO CURTO(S) em 'textos_base' ('Texto I'...), "
            f"com linguagem adaptada ao perfil {perfil['nome']} e diretamente ligado(s) às questões via 'texto_ref_id'. "
            + (
                "Como a disciplina é Língua Inglesa, use um texto curtíssimo em inglês com vocabulário básico/transparente e enunciados em português."
                if disciplina == "Língua Inglesa"
                else ""
            )
        )
    else:
        texto_instr = "Deixe 'textos_base' como lista vazia []."

    dica_instr = (
        "Inclua uma 'dica' curta, acolhedora e útil (ou um mini-exemplo resolvido) nas questões em que apoiar o entendimento sem entregar a resposta pronta."
        if incluir_dicas
        else "Deixe o campo 'dica' vazio em todas as questões."
    )

    visual_instr = (
        f"Quando ajudar a compreensão concreta em {disciplina} ({disc_profile['dica_visual']}), inclua uma tabela simples "
        "(\\begin{tabular}{|l|l|}...\\end{tabular}) ou um esquema TikZ bem limpo e espaçado "
        "(\\begin{tikzpicture}[scale=0.8]...\\end{tikzpicture}) em 'visual_latex' sem \\begin{center} e sem \\includegraphics."
        if incluir_visuais
        else "Deixe 'visual_latex' vazio em todas as questões."
    )

    disc_ctx = get_disciplina_context(disciplina, ano_serie, habilidades)
    ctx_block = ""
    if disc_ctx:
        ctx_block = (
            f"\n\n{disc_ctx}\n"
            "Use essa referência do livro didático PNLD 2024 apenas para extrair o NÚCLEO ESSENCIAL do conteúdo da série, "
            "simplificando radicalmente a linguagem e a carga cognitiva conforme o perfil de inclusão."
        )

    compact_block = ""
    if modo_avaliacao_1folha:
        compact_block = (
            "\n\nMODO AVALIAÇÃO ADAPTADA EM 1 FOLHA A4 (REGRA ESTRITA DE BREVIDADE):\n"
            "- Esta é uma AVALIAÇÃO FORMAL ADAPTADA projetada para caber inteira em UMA ÚNICA FOLHA A4 (frente única).\n"
            "- Enunciados devem ter no máximo 1 a 2 frases bem curtas e diretas (sem contextualizações longas).\n"
            "- Em 'objetiva_adaptada', escreva alternativas curtíssimas (preferencialmente 1 a 6 palavras por alternativa).\n"
            "- Em 'ligar_colunas', use EXATAMENTE 3 pares bem curtos (1 a 4 palavras por item).\n"
            "- Em 'completar_banco', use EXATAMENTE 3 palavras no banco e 3 frases bem curtas (1 linha cada).\n"
            "- Em 'vf_visual', use EXATAMENTE 3 afirmações curtas (máximo 1 linha cada).\n"
            "- Em 'ordenar_passos', use EXATAMENTE 3 etapas curtas.\n"
            "- Em 'aberta_guiada', peça resposta curta de 1 a 2 linhas ('linhas_resposta': 2 e 'espaco_desenho_cm': 0.0).\n"
            "- Se houver texto de apoio em 'textos_base', escreva um microtexto de NO MÁXIMO 3 a 4 linhas.\n"
            "- Se 'dica' estiver ativa, use no máximo 1 frase curtíssima (até 12 palavras).\n"
        )

    obs_block = ""
    if observacoes.strip():
        obs_block = f"\n\nOBSERVAÇÕES ESPECÍFICAS DO PROFESSOR / PEI:\n{observacoes[:6000]}"

    prompt = f"""Você é um especialista em Educação Inclusiva (AEE / PEI) e professor de {disciplina} do Ensino Fundamental II (BNCC).
Elabore uma atividade/avaliação ADAPTADA focada APENAS NO ESSENCIAL de cada habilidade para:
- Disciplina: {disciplina}
- Ano/Série: {ano_serie}
- Habilidades BNCC / Temas: {habilidades}
- Perfil do estudante: {perfil['nome']}

{perfil['orientacoes_prompt']}

{nivel['prompt']}

Distribuição OBRIGATÓRIA de questões (total = {total}):
{chr(10).join(dist_lines)}

Textos de apoio:
- {texto_instr}

Dicas e apoio visual:
- {dica_instr}
- {visual_instr}

Regras obrigatórias de qualidade e segurança LaTeX:
1. Escreva em português do Brasil claro e respeitoso (nunca infantilize de forma pejorativa — adapte a acessibilidade mantendo a dignidade de um estudante do {ano_serie}).
2. Preencha apenas os campos correspondentes ao 'tipo' de cada questão (deixe as listas dos outros tipos vazias []).
3. Em 'objetiva_adaptada', NÃO coloque 'a)', 'b)', 'c)' no início das opções em 'alternativas'.
4. Se usar fórmulas matemáticas, potências ou frações, envolva-as em $...$ (ex.: $2 + 3 = 5$, $\\dfrac{{1}}{{2}}$, $90^\\circ$). Use R\\$ para reais e \\% para porcentagem.
5. Em 'completar_banco', use '____' (4 underscores) nas frases de 'frases_lacunas' para indicar cada lacuna.
6. Para TDAH (ou quando útil para destaque), pode usar **palavra** para colocar palavras-chave em negrito.
7. Preencha 'orientacoes_mediacao_geral', 'gabarito' e 'mediacao_professor' com orientações realmente práticas para o docente/mediador.{compact_block}{ctx_block}{obs_block}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=AdaptedExamResponse,
            temperature=0.55,
        ),
    )

    data = json.loads(response.text)
    return {
        "orientacoes_mediacao_geral": data.get("orientacoes_mediacao_geral", []),
        "textos_base": data.get("textos_base", []),
        "questoes": data.get("questoes", []),
    }
