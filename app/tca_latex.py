# -*- coding: utf-8 -*-
from typing import List
from .adaptado_latex import clean_visual_latex, sanitize_latex_text
from .fixacao_latex import repair_latex_json_escapes


def _s(text: str) -> str:
    return sanitize_latex_text(repair_latex_json_escapes(text or ""))


def render_tca_tex(
    escola_nome: str,
    logo_filename: str,
    professor_nome: str,
    disciplina: str,
    ano_serie: str,
    turmas_str: str,
    bimestre: str,
    periodo_tipo: str,
    tema_resumido: str,
    instrucoes_atividade: str,
    paginas_trabalho: List[dict],
    questoes: List[dict],
) -> str:
    n_pag = len(paginas_trabalho)
    n_q = len(questoes)
    pag_label = "1 página" if n_pag == 1 else f"{n_pag} páginas"

    bim_val = _s(bimestre) if bimestre.strip() else r"\makebox[2.5cm]{\hrulefill}"
    turma_display = (
        f"{_s(ano_serie)} {_s(turmas_str)}"
        if turmas_str.strip()
        else f"{_s(ano_serie)} (\\quad) A \\ (\\quad) B"
    )

    # Diretrizes página a página
    pag_blocks = []
    for idx, p in enumerate(paginas_trabalho, 1):
        num = p.get("numero_pagina") or idx
        tit = _s(p.get("titulo_pagina", ""))
        subs = p.get("subtopicos") or []
        sub_lines = "\n".join(f"        \\item {_s(st)}" for st in subs if st)
        pag_blocks.append(
            f"    \\item \\textbf{{Página {num} -- {tit}:}}\n"
            f"    \\begin{{itemize}}[label=$\\circ$, itemsep=0.02cm]\n"
            f"{sub_lines}\n"
            f"    \\end{{itemize}}"
        )
    diretrizes_body = "\n".join(pag_blocks)

    # Lista de exercícios (Parte 2)
    q_blocks = []
    for q in questoes:
        tipo = q.get("tipo", "dissertativa_unica")
        enunc = _s(q.get("enunciado", ""))
        visual = clean_visual_latex(repair_latex_json_escapes(q.get("visual_latex", "")))
        subs = q.get("subitens") or []
        esp = max(0.6, min(4.0, float(q.get("espaco_cm") or 2.0)))

        lines = [f"    \\item {enunc}"]
        if visual:
            lines.append("    \\begin{center}")
            lines.append(f"    {visual}")
            lines.append("    \\end{center}")

        if tipo == "vf" and subs:
            lines.append(r"    \begin{enumerate}[label=\alph*), itemsep=0.15cm]")
            for af in subs:
                lines.append(f"        \\item ( \\quad ) {_s(af)}")
            lines.append(r"    \end{enumerate}")
        elif tipo == "dissertativa_itens" and subs:
            sub_esp = max(0.7, min(2.2, esp * 0.75))
            if q.get("duas_colunas_subitens") and len(subs) >= 2:
                lines.append(r"    \begin{multicols}{2}")
                lines.append(r"    \begin{enumerate}[label=\alph*)]")
                for si in subs:
                    lines.append(f"        \\item {_s(si)} \\vspace{{{sub_esp:.1f}cm}}")
                lines.append(r"    \end{enumerate}")
                lines.append(r"    \end{multicols}")
                lines.append(r"    \vspace{0.15cm}")
            else:
                lines.append(r"    \begin{enumerate}[label=\alph*), itemsep=0.2cm]")
                for si in subs:
                    lines.append(f"        \\item {_s(si)} \\vspace{{{sub_esp:.1f}cm}}")
                lines.append(r"    \end{enumerate}")
        else:
            lines.append(f"    \\vspace{{{esp:.1f}cm}}")

        q_blocks.append("\n".join(lines))

    questoes_body = "\n\n".join(q_blocks)

    tpl = r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[portuguese]{babel}
\usepackage{amsmath, amssymb}
\usepackage{graphicx}
\usepackage{geometry}
\usepackage{multicol}
\usepackage{booktabs}
\usepackage{etoolbox}
\usepackage{tikz}
\usepackage{enumitem}

\geometry{a4paper, top=1.0cm, bottom=1.2cm, left=1.0cm, right=1.0cm, footskip=0.5cm}

% --- CABEÇALHO DO ROTEIRO ---
\newcommand{\cabecalhoRoteiro}{%
    \noindent
    \begin{minipage}{0.15\textwidth}
        \IfFileExists{__LOGO__}{\includegraphics[width=2.1cm,height=2.1cm,keepaspectratio]{__LOGO__}}{%
            \framebox[2.1cm]{\vbox to 2.1cm{\vfill\hfill Logo\hfill\vfill}}
        }
    \end{minipage}%
    \begin{minipage}{0.85\textwidth}
        \begin{center}
            \textbf{\Large Roteiro de Trabalho de Compensação de Ausência (TCA) -- __PERIODO__}
        \end{center}
        \vspace{0.08cm}
        \textbf{__ESCOLA__} \vspace{0.1cm}\\
        \textbf{Professor(a):} __PROF__ \hfill \textbf{Bimestre:} __BIMESTRE__ \\[0.1cm]
        \textbf{Disciplina:} __DISC__ \hfill \textbf{Turma:} __TURMA__ \\[0.1cm]
        \textbf{Aluno(a):} \makebox[6.5cm]{\hrulefill} \hfill \textbf{Período:} __PERIODO__
    \end{minipage}

    \vspace{0.15cm}
    \hrule
    \vspace{0.15cm}
}

% --- CABEÇALHO DA ATIVIDADE PRÁTICA ---
\newcommand{\cabecalhoAtividade}{%
    \noindent
    \begin{minipage}{0.15\textwidth}
        \IfFileExists{__LOGO__}{\includegraphics[width=2.1cm,height=2.1cm,keepaspectratio]{__LOGO__}}{%
            \framebox[2.1cm]{\vbox to 2.1cm{\vfill\hfill Logo\hfill\vfill}}
        }
    \end{minipage}%
    \begin{minipage}{0.85\textwidth}
        \begin{center}
            \textbf{\Large Atividade Prática de __DISC__: __TEMA__}
        \end{center}
        \vspace{0.08cm}
        \textbf{__ESCOLA__} \vspace{0.1cm}\\
        \textbf{Professor(a):} __PROF__ \hfill \textbf{Data de Entrega:} \makebox[2.5cm]{\hrulefill} \\[0.1cm]
        \textbf{Aluno(a):} \makebox[6.5cm]{\hrulefill} \hfill \textbf{Turma:} __TURMA__
    \end{minipage}

    \vspace{0.18cm}
    \hrule
    \vspace{0.18cm}
    \noindent\textbf{Instruções:} __INSTR__
    \vspace{0.1cm}
}

\begin{document}

% ==================== PARTE 1: ROTEIRO DE ESTUDOS E COMANDOS ====================
\cabecalhoRoteiro

\section*{Orientações do Plano de __PERIODO__}
\vspace{-0.2cm}
Prezado(a) aluno(a),

Para a recomposição de sua carga horária e notas na disciplina de \textbf{__DISC__} (Conteúdo: \textbf{__TEMA__}), você deverá cumprir duas etapas obrigatórias:

\begin{enumerate}[label=\textbf{\arabic*.}, leftmargin=*, itemsep=0.05cm]
    \item \textbf{Trabalho Escrito Manuscrito (Pesquisa e Síntese Teórica):} Elaborar um trabalho manuscrito individual de próprio punho com exatamente \textbf{__PAG_LABEL__ (em folha de almaço ou sulfite pautada)} contendo os conceitos fundamentais e exemplos práticos conforme o roteiro abaixo.
    \item \textbf{Lista de Exercícios Práticos:} Responder às \textbf{__NQ__ questões} anexas neste roteiro com o devido registro de todos os cálculos, raciocínios e respostas.
\end{enumerate}

\vspace{-0.1cm}
\hrule
\vspace{0.15cm}

\section*{Diretrizes para a Produção do Trabalho Escrito (__PAG_LABEL__)}
\vspace{-0.15cm}

O trabalho deve ser manuscrito (feito à mão), limpo e organizado, estruturado da seguinte forma:

\begin{itemize}[leftmargin=*, itemsep=0.04cm]
__DIRETRIZES__
\end{itemize}

\vspace{0.25cm}
% --- COMPROVANTE DE RECEBIMENTO (DESTACÁVEL) ---
\noindent
\begin{center}
\begin{tikzpicture}
    \draw[dashed, line width=0.8pt] (0,0) -- (18.5,0);
    \node[fill=white, inner sep=3pt] at (9.25,0) {\small \scshape \quad Comprovante de Recebimento do Roteiro de Compensação \quad};
\end{tikzpicture}
\end{center}

\vspace{0.1cm}
\noindent
\begin{minipage}{\textwidth}
    \small
    \textbf{Escola:} __ESCOLA__ \hfill \textbf{Disciplina:} __DISC__ \\
    \textbf{Aluno(a):} \makebox[6.5cm]{\hrulefill} \hfill \textbf{Turma:} __TURMA__ \\
    \textbf{Conteúdo:} __TEMA__ \hfill \textbf{Data de Entrega:} \makebox[2.5cm]{\hrulefill} \\[0.25cm]
    Declaramos que o(a) aluno(a) acima recebeu o Roteiro de Compensação de Ausência (__PERIODO__) contendo as orientações para o trabalho manuscrito de __PAG_LABEL__ e a lista com __NQ__ exercícios de __DISC__. \\[0.35cm]
    \makebox[8cm]{\hrulefill} \hfill \makebox[8cm]{\hrulefill} \\
    \hspace*{1.5cm} Assinatura do Aluno(a) \hfill Assinatura do Professor / Coordenação \hspace*{1.5cm}
\end{minipage}

\newpage

% ==================== PARTE 2: ATIVIDADE PRÁTICA (__NQ__ EXERCÍCIOS) ====================
\cabecalhoAtividade

\begin{enumerate}[itemsep=0.35cm]
__QUESTOES__
\end{enumerate}

\end{document}
"""
    replacements = {
        "__LOGO__": logo_filename,
        "__ESCOLA__": _s(escola_nome),
        "__PROF__": _s(professor_nome),
        "__DISC__": _s(disciplina),
        "__BIMESTRE__": bim_val,
        "__TURMA__": turma_display,
        "__PERIODO__": _s(periodo_tipo or "Compensação Bimestral"),
        "__TEMA__": _s(tema_resumido),
        "__INSTR__": _s(instrucoes_atividade or "Leia cada questão com atenção. Deixe todos os cálculos, raciocínios e etapas de resolução devidamente registrados."),
        "__PAG_LABEL__": pag_label,
        "__NQ__": str(n_q),
        "__DIRETRIZES__": diretrizes_body,
        "__QUESTOES__": questoes_body,
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl


def render_gabarito_tca_tex(
    disciplina: str,
    ano_serie: str,
    tema_resumido: str,
    questoes: List[dict],
) -> str:
    items = []
    for idx, q in enumerate(questoes, 1):
        gab = _s(q.get("gabarito", ""))
        items.append(f"  \\item \\textbf{{Questão {idx}:}} {gab}")

    return (
        r"\documentclass[11pt,a4paper]{article}" + "\n"
        r"\usepackage[utf8]{inputenc}" + "\n"
        r"\usepackage[T1]{fontenc}" + "\n"
        r"\usepackage{lmodern}" + "\n"
        r"\usepackage[portuguese]{babel}" + "\n"
        r"\usepackage{amsmath, amssymb}" + "\n"
        r"\usepackage{geometry}" + "\n"
        r"\usepackage{enumitem}" + "\n"
        r"\geometry{a4paper, margin=1.4cm}" + "\n"
        r"\begin{document}" + "\n"
        f"\\begin{{center}}\\textbf{{\\Large Gabarito TCA --- {_s(disciplina)} ({_s(ano_serie)})}}\\\\[4pt]{{\\normalsize {_s(tema_resumido)}}}\\end{{center}}\n"
        r"\vspace{0.25cm}\hrule\vspace{0.35cm}" + "\n"
        r"\begin{enumerate}[label=\textbf{\arabic*.}, leftmargin=*, itemsep=0.3cm]" + "\n"
        + "\n".join(items)
        + "\n"
        r"\end{enumerate}" + "\n"
        r"\end{document}" + "\n"
    )
