import re

def repair_latex_json_escapes(text: str) -> str:
    """Repara comandos LaTeX corrompidos quando o JSON interpreta \\t, \\b, \\f, \\r, \\n como caracteres de controle."""
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"\t(imes|ext|an|heta|riangle|op|o\b)", r"\\t\1", s)
    s = re.sub(r"\x08(egin|ig|inom|ar|oldsymbol|eta)", r"\\b\1", s)
    s = re.sub(r"\x0c(rac|orall)", r"\\f\1", s)
    s = re.sub(r"\r(ight|ho|m\b)", r"\\r\1", s)
    s = re.sub(r"\n(eq\b|ot\b)", r"\\n\1", s)
    s = re.sub(r"(?<![A-Za-z\\])\bimes\b", r"\\times", s)
    s = re.sub(r"(?<![A-Za-z\\])\big/", r"\\div ", s)
    s = re.sub(r"\\big/", r"\\div ", s)
    s = re.sub(r"(?<![A-Za-z\\])\brac\{", r"\\frac{", s)
    s = re.sub(r"(?<![A-Za-z\\])\bdfrac\{", r"\\dfrac{", s)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", s)
    return s.strip()

# -*- coding: utf-8 -*-
from typing import List
from .adaptado_latex import sanitize_latex_text


def render_fixacao_tex(
    escola_nome: str,
    logo_filename: str,
    professor_nome: str,
    disciplina: str,
    turma: str,
    titulo: str,
    instrucoes: str,
    exercicios: List[dict],
    duas_por_folha: bool = True,
    colunas: int = 3,
    espacamento: str = "medio",
    tamanho_fonte: str = "11pt",
) -> str:
    doc_size = "10pt" if tamanho_fonte == "10pt" else "11pt"
    cols = max(1, min(4, int(colunas)))

    itemsep_map = {
        "compacto": "0.28cm",
        "medio": "0.58cm",
        "amplo": "0.95cm",
    }
    itemsep = itemsep_map.get(espacamento, "0.58cm")

    pgf_block = (
        r"\usepackage{pgfpages}" + "\n"
        r"\pgfpagesuselayout{2 on 1}[a4paper, landscape]" + "\n"
        if duas_por_folha
        else ""
    )

    turma_clean = sanitize_latex_text(turma.strip()) if turma and turma.strip() else ""
    turma_field = (
        f"\\textbf{{Turma: {turma_clean}}} \\makebox[1.2cm]{{\\hrulefill}}"
        if turma_clean
        else r"\textbf{Turma:} \makebox[2.2cm]{\hrulefill}"
    )

    items_lines = []
    for ex in exercicios:
        enunc = sanitize_latex_text(repair_latex_json_escapes(ex.get("enunciado", "")))
        if enunc:
            items_lines.append(f"        \\item {enunc}")

    if cols > 1:
        body_list = (
            f"    \\setlength{{\\columnseprule}}{{0.4pt}}\n"
            f"    \\begin{{multicols}}{{{cols}}}\n"
            f"    \\begin{{enumerate}}[label=\\arabic*), leftmargin=0.55cm, itemsep={itemsep}]\n"
            + "\n".join(items_lines)
            + "\n    \\end{enumerate}\n"
            f"    \\end{{multicols}}\n"
        )
    else:
        body_list = (
            f"    \\begin{{enumerate}}[label=\\arabic*), leftmargin=0.65cm, itemsep={itemsep}]\n"
            + "\n".join(items_lines)
            + "\n    \\end{enumerate}\n"
        )

    doc_calls = (
        r"\conteudoAtividade" + "\n" + r"\clearpage" + "\n" + r"\conteudoAtividade"
        if duas_por_folha
        else r"\conteudoAtividade"
    )

    tpl = r"""\documentclass[__SIZE__,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[portuguese]{babel}
\usepackage{amsmath, amssymb}
\usepackage{graphicx}
\usepackage{geometry}
\usepackage{multicol}
\usepackage{booktabs}
\usepackage{enumitem}
__PGF_BLOCK__
\geometry{a4paper, top=0.8cm, bottom=0.8cm, left=0.8cm, right=0.8cm, footskip=0.4cm}
\pagestyle{empty}

\newcommand{\cabecalhoFixacao}{%
    \noindent
    \begin{minipage}{0.15\textwidth}
        \IfFileExists{__LOGO__}{\includegraphics[width=1.85cm,height=1.85cm,keepaspectratio]{__LOGO__}}{%
            \fbox{\parbox[c][1.6cm][c]{1.6cm}{\centering \tiny ESCOLA}}%
        }
    \end{minipage}%
    \begin{minipage}{0.85\textwidth}
        \begin{center}
            \textbf{\large __TITULO__}
        \end{center}
        \vspace{0.08cm}
        \textbf{__ESCOLA__}\\[0.12cm]
        \textbf{Professor(a):} __PROF__ \hfill \textbf{Data:} \makebox[2.4cm]{\hrulefill}\\[0.12cm]
        \textbf{Aluno(a):} \makebox[6.2cm]{\hrulefill} \hfill __TURMA_FIELD__
    \end{minipage}

    \vspace{0.22cm}
    \hrule
    \vspace{0.16cm}
    \noindent\textbf{\small Instruções:} {\small __INSTRUCOES__}
    \vspace{0.12cm}
}

\newcommand{\conteudoAtividade}{%
    \cabecalhoFixacao
    \vspace{0.08cm}
__BODY_LIST__
}

\begin{document}
__DOC_CALLS__
\end{document}
"""
    replacements = {
        "__SIZE__": doc_size,
        "__PGF_BLOCK__": pgf_block,
        "__LOGO__": logo_filename,
        "__TITULO__": sanitize_latex_text(titulo or f"Atividade de Fixação - {disciplina}"),
        "__ESCOLA__": sanitize_latex_text(escola_nome),
        "__PROF__": sanitize_latex_text(professor_nome),
        "__TURMA_FIELD__": turma_field,
        "__INSTRUCOES__": sanitize_latex_text(instrucoes),
        "__BODY_LIST__": body_list,
        "__DOC_CALLS__": doc_calls,
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl


def render_gabarito_fixacao_tex(
    titulo: str,
    disciplina: str,
    exercicios: List[dict],
) -> str:
    items = []
    for ex in exercicios:
        gab = sanitize_latex_text(repair_latex_json_escapes(ex.get("gabarito", "")))
        items.append(f"  \\item {gab}")

    return (
        r"\documentclass[11pt,a4paper]{article}" + "\n"
        r"\usepackage[utf8]{inputenc}" + "\n"
        r"\usepackage[T1]{fontenc}" + "\n"
        r"\usepackage{lmodern}" + "\n"
        r"\usepackage[portuguese]{babel}" + "\n"
        r"\usepackage{amsmath, amssymb}" + "\n"
        r"\usepackage{geometry}" + "\n"
        r"\usepackage{multicol}" + "\n"
        r"\usepackage{enumitem}" + "\n"
        r"\geometry{a4paper, margin=1.4cm}" + "\n"
        r"\begin{document}" + "\n"
        f"\\begin{{center}}\\textbf{{\\Large Gabarito --- {sanitize_latex_text(titulo or disciplina)}}}\\end{{center}}\n"
        r"\vspace{0.3cm}\hrule\vspace{0.35cm}" + "\n"
        r"\setlength{\columnseprule}{0.4pt}" + "\n"
        r"\begin{multicols}{3}" + "\n"
        r"\begin{enumerate}[label=\textbf{\arabic*)}, leftmargin=0.65cm, itemsep=0.22cm]" + "\n"
        + "\n".join(items)
        + "\n"
        r"\end{enumerate}" + "\n"
        r"\end{multicols}" + "\n"
        r"\end{document}" + "\n"
    )
