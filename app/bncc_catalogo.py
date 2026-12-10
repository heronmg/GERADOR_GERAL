import json
import os
import re

# -*- coding: utf-8 -*-
"""Perfis de estilo por disciplina e catálogo BNCC (6º ao 9º Ano) para todas as matérias."""

DISCIPLINA_PROFILES = {
    "Matemática": {
        "layout_padrao": "2col",
        "estilo_dissertativa": "espaco_calculo",
        "textos_base_padrao": 0,
        "instrucoes_padrao": "Leia cada questão com atenção. Deixe todos os cálculos registrados na prova. Boa prova!",
        "dica_visual": "figuras geométricas, planos cartesianos, gráficos e tabelas numéricas",
    },
    "Língua Portuguesa": {
        "layout_padrao": "1col",
        "estilo_dissertativa": "linhas",
        "textos_base_padrao": 2,
        "instrucoes_padrao": "Leia atentamente os textos de apoio antes de responder. Utilize letra legível e revise ortografia e pontuação. Boa prova!",
        "dica_visual": "quadros comparativos de gêneros textuais ou esquemas de estrutura textual",
    },
    "Ciências": {
        "layout_padrao": "1col",
        "estilo_dissertativa": "linhas",
        "textos_base_padrao": 1,
        "instrucoes_padrao": "Leia os textos, observe os esquemas e tabelas com atenção e justifique suas respostas dissertativas com base científica. Boa prova!",
        "dica_visual": "esquemas didáticos (cadeia alimentar, ciclos naturais, sistemas do corpo, circuitos), fluxogramas e tabelas de experimentos",
    },
    "História": {
        "layout_padrao": "1col",
        "estilo_dissertativa": "linhas",
        "textos_base_padrao": 2,
        "instrucoes_padrao": "Analise cuidadosamente os documentos e textos históricos apresentados. Fundamente suas respostas dissertativas com argumentos claros. Boa prova!",
        "dica_visual": "linhas do tempo em TikZ, organogramas sociais e quadros comparativos de períodos históricos",
    },
    "Geografia": {
        "layout_padrao": "1col",
        "estilo_dissertativa": "linhas",
        "textos_base_padrao": 1,
        "instrucoes_padrao": "Leia os textos e analise tabelas, gráficos e esquemas com atenção antes de responder. Boa prova!",
        "dica_visual": "tabelas demográficas/climáticas, gráficos de barras em TikZ, rosa dos ventos e esquemas de relevo/camadas",
    },
    "Língua Inglesa": {
        "layout_padrao": "1col",
        "estilo_dissertativa": "linhas",
        "textos_base_padrao": 2,
        "instrucoes_padrao": "Read the reference texts carefully before answering. / Leia os textos de apoio com atenção antes de responder. Good luck!",
        "dica_visual": "quadros de vocabulário, diálogos curtos ou tabelas gramaticais",
    },
    "Arte": {
        "layout_padrao": "1col",
        "estilo_dissertativa": "linhas",
        "textos_base_padrao": 1,
        "instrucoes_padrao": "Leia os textos de contextualização artística com atenção e desenvolva suas análises com clareza e criatividade. Boa prova!",
        "dica_visual": "quadros comparativos de movimentos artísticos, esquemas de cores/composição ou espaço delimitado para esboço",
    },
    "Educação Física": {
        "layout_padrao": "1col",
        "estilo_dissertativa": "linhas",
        "textos_base_padrao": 1,
        "instrucoes_padrao": "Leia atentamente os textos sobre práticas corporais, regras e saúde antes de responder às questões. Boa prova!",
        "dica_visual": "esquemas simples de quadra/posicionamento ou tabelas comparativas de modalidades e capacidades físicas",
    },
}

_BASE_DIR = os.path.dirname(__file__)

with open(os.path.join(_BASE_DIR, "bncc_completo.json"), "r", encoding="utf-8") as _f:
    BNCC_CATALOGO = json.load(_f)

_BANCO_MAT_PATH = os.path.join(_BASE_DIR, "banco_matematica.json")
if os.path.isfile(_BANCO_MAT_PATH):
    with open(_BANCO_MAT_PATH, "r", encoding="utf-8") as _fm:
        BANCO_MATEMATICA = json.load(_fm)
else:
    BANCO_MATEMATICA = {"anos": {}}

_BANCO_DISC_PATH = os.path.join(_BASE_DIR, "banco_disciplinas.json")
if os.path.isfile(_BANCO_DISC_PATH):
    with open(_BANCO_DISC_PATH, "r", encoding="utf-8") as _fd:
        BANCO_DISCIPLINAS = json.load(_fd)
else:
    BANCO_DISCIPLINAS = {}


def _match_ano_key(anos_dict: dict, ano_serie: str):
    if ano_serie in anos_dict:
        return anos_dict[ano_serie]
    norm = ano_serie.lower().replace("º", "o").strip()
    for k, v in anos_dict.items():
        if k.lower().replace("º", "o").strip() == norm:
            return v
    return None


def get_matematica_context(ano_serie: str, habilidades_text: str) -> str:
    """Retorna contexto didático leve do Araribá Conecta para as habilidades/temas selecionados."""
    ano_data = _match_ano_key(BANCO_MATEMATICA.get("anos", {}), ano_serie)
    if not ano_data:
        return ""

    hab_dict = ano_data.get("habilidades", {})
    caps_dict = ano_data.get("capitulos", {})

    codes = re.findall(r"EF0[6-9]MA\d{2}", habilidades_text.upper())
    seen_codes = []
    for c in codes:
        if c in hab_dict and c not in seen_codes:
            seen_codes.append(c)

    if not seen_codes and habilidades_text.strip():
        terms = [t.lower() for t in re.split(r"[,;\s]+", habilidades_text) if len(t) >= 4]
        for code, info in hab_dict.items():
            hay = (info.get("descricao", "") + " " + info.get("unidade_tematica", "")).lower()
            if any(t in hay for t in terms):
                seen_codes.append(code)
            if len(seen_codes) >= 4:
                break

    if not seen_codes:
        return ""

    lines = ["REFERÊNCIA CURRICULAR E MODELOS (Araribá Conecta – Moderna PNLD 2024):"]
    referenced_caps = []
    for code in seen_codes[:6]:
        info = hab_dict[code]
        caps_str = ", ".join(f"Cap. {c}" for c in info.get("capitulos", []))
        lines.append(f"- {code} ({info.get('unidade_tematica', '')} | {caps_str}): {info.get('descricao', '')}")
        for c in info.get("capitulos", []):
            if str(c) not in referenced_caps:
                referenced_caps.append(str(c))

    if referenced_caps:
        lines.append("\nModelos de avaliação formativa e distratores comuns dos capítulos relacionados:")
        for c_str in referenced_caps[:4]:
            c_info = caps_dict.get(c_str, {})
            titulo = c_info.get("titulo", "")
            resumo = c_info.get("banco_formativo_resumo", "")
            if resumo:
                lines.append(f"* Cap. {c_str} ({titulo}): {resumo[:650]}")

    return "\n".join(lines)


def get_disciplina_context(disciplina: str, ano_serie: str, habilidades_text: str) -> str:
    """Retorna contexto curricular leve do livro didático (quando disponível) e da BNCC para qualquer disciplina."""
    if disciplina == "Matemática":
        return get_matematica_context(ano_serie, habilidades_text)

    lines = []
    codes = re.findall(r"EF\d{2}[A-Z]{2}\d{2}", habilidades_text.upper())
    terms = [t.lower() for t in re.split(r"[,;\s]+", habilidades_text) if len(t) >= 4]

    # 1. Contexto específico do livro didático PNLD 2024 (6º ao 9º Ano, todas as disciplinas)
    disc_bank = BANCO_DISCIPLINAS.get(disciplina, {})
    if disc_bank:
        ano_bank = _match_ano_key(disc_bank.get("anos", {}), ano_serie)
        if ano_bank:
            unidades = ano_bank.get("unidades", [])
            matched_units = []
            for u in unidades:
                u_codes = u.get("habilidades", [])
                hay = (u.get("titulo", "") + " " + u.get("resumo", "") + " " + u.get("generos", "")).lower()
                if any(c in u_codes for c in codes) or (terms and any(t in hay for t in terms)):
                    matched_units.append(u)
            if not matched_units and not habilidades_text.strip():
                matched_units = unidades[:3]
            if matched_units:
                lines.append(f"REFERÊNCIA CURRICULAR DO LIVRO DIDÁTICO ({disc_bank.get('fonte', '')}):")
                for u in matched_units[:4]:
                    gen = f" | Gêneros: {u['generos']}" if u.get("generos") else ""
                    habs_str = ", ".join(u.get("habilidades", [])[:6])
                    lines.append(f"- {u.get('unidade', '')} – {u.get('titulo', '')}{gen} (BNCC: {habs_str})")
                    lines.append(f"  Abordagem: {u.get('resumo', '')}")

    # 2. Habilidades oficiais da BNCC (para todas as disciplinas)
    bncc_ano = _match_ano_key(BNCC_CATALOGO.get(disciplina, {}), ano_serie)
    if bncc_ano:
        matched_habs = []
        for unidade_tematica, hab_list in bncc_ano.items():
            for item in hab_list:
                if isinstance(item, (list, tuple)) and len(item) >= 2:
                    code, desc = item[0], item[1]
                elif isinstance(item, dict):
                    code, desc = item.get("codigo", ""), item.get("descricao", "")
                else:
                    continue
                hay = f"{code} {unidade_tematica} {desc}".lower()
                if (codes and code in codes) or (not codes and terms and any(t in hay for t in terms)):
                    matched_habs.append((code, unidade_tematica, desc))
                if len(matched_habs) >= 6:
                    break
            if len(matched_habs) >= 6:
                break

        if matched_habs:
            lines.append(f"\nHABILIDADES BNCC RELACIONADAS ({disciplina} – {ano_serie}):")
            for code, ut, desc in matched_habs:
                lines.append(f"- {code} ({ut}): {desc}")

    return "\n".join(lines)
