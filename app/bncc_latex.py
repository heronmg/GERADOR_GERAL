# -*- coding: utf-8 -*-
import re
from typing import Dict, List


def sanitize_latex_text(text: str) -> str:
    """Corrige símbolos Unicode, caracteres especiais e expressões matemáticas soltas para pdflatex."""
    if not text:
        return ""
    s = str(text).strip()

    # 1. Protege valores monetários R$ antes de analisar blocos $...$
    s = re.sub(r"(?<!\\)R\s*\$", r"R\\$", s)

    # 2. Converte símbolos Unicode problemáticos para LaTeX antes do balanceamento de $
    unicode_map = {
        "×": r"\times ",
        "÷": r"\div ",
        "−": "-",
        "–": "--",
        "—": "---",
        "“": "``",
        "”": "''",
        "‘": "`",
        "’": "'",
        "…": r"\ldots ",
        "²": "^2",
        "³": "^3",
        "°": r"^\circ ",
        "≤": r"\leq ",
        "≥": r"\geq ",
        "≠": r"\neq ",
        "≈": r"\approx ",
        "π": r"\pi ",
        "→": r"\rightarrow ",
        "←": r"\leftarrow ",
        "↔": r"\leftrightarrow ",
        "⇒": r"\Rightarrow ",
        "•": "-",
        "€": "EUR ",
        # Símbolos fonéticos (IPA) usados em Português e Inglês
        "ʃ": "ch",
        "ʒ": "j",
        "ʎ": "lh",
        "ɲ": "nh",
        "ɾ": "r",
        "ʁ": "rr",
        "ɛ": "é",
        "ɔ": "ó",
        "ə": "e",
        "ɐ": "a",
        "ɪ": "i",
        "ʊ": "u",
        "æ": "ae",
        "ʌ": "a",
        "θ": "th",
        "ð": "dh",
        "ŋ": "ng",
        "ˈ": "'",
        "ˌ": ",",
        "ː": ":",
    }
    for ch, rep in unicode_map.items():
        s = s.replace(ch, rep)

    # Remove qualquer outro caractere Unicode fora do Latin-1 (ord > 255) para nunca travar o pdflatex
    s = "".join(c for c in s if ord(c) <= 255)

    # 3. Se houver quantidade ímpar de $ não escapados, remove o último $ solto
    dollars = list(re.finditer(r"(?<!\\)\$", s))
    if len(dollars) % 2 == 1:
        pos = dollars[-1].start()
        s = s[:pos] + s[pos + 1:]

    # 4. Divide preservando blocos matemáticos válidos ($...$ ou $$...$$)
    parts = re.split(r"(\$\$.*?\$\$|(?<!\\)\$.*?(?<!\\)\$)", s, flags=re.DOTALL)
    brace_arg = r"\{(?:[^{}]|\{[^{}]*\})*\}"
    opt_arg = r"(?:\s*\[[^\]]*\])?"
    math_token_re = re.compile(
        rf"(?:[A-Za-z0-9)\]]+(?:\s*\^\s*(?:{brace_arg}|\\[A-Za-z]+|[A-Za-z0-9+\-]+)|\s*_\s*(?:{brace_arg}|[0-9]+))+"
        rf"|\\(?:d?frac|sqrt|times|div|cdot|pi|pm|leq|geq|neq|approx|angle|triangle|overline|widehat|sin|cos|tan|text|rightarrow|leftarrow|leftrightarrow|Rightarrow){opt_arg}(?:\s*{brace_arg})*)"
    )

    def _blank_rule(m: re.Match) -> str:
        width = min(3.5, max(1.2, len(m.group(0)) * 0.25))
        return f"\\rule{{{width:.1f}cm}}{{0.4pt}}"

    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
        else:
            p = re.sub(r"(?<!\\)%", r"\\%", part)
            p = re.sub(r"(?<!\\)&", r"\\&", p)
            p = re.sub(r"(?<!\\)#", r"\\#", p)
            # Converte lacunas com 2 ou mais underscores (ex.: "_____") em linha de preenchimento
            p = re.sub(r"(?<!\\)_{2,}", _blank_rule, p)
            # Envolve tokens matemáticos legítimos em $...$
            p = math_token_re.sub(lambda m: f"${m.group(0)}$", p)
            # Escapa qualquer _ ou ^ solto que tenha ficado fora de modo matemático
            subparts = re.split(r"((?<!\\)\$.*?(?<!\\)\$)", p, flags=re.DOTALL)
            fixed_sub = []
            for sidx, sp in enumerate(subparts):
                if sidx % 2 == 1:
                    fixed_sub.append(sp)
                else:
                    sp = re.sub(r"(?<!\\)_", r"\\_", sp)
                    sp = re.sub(r"(?<!\\)\^", r"\\^{}", sp)
                    fixed_sub.append(sp)
            out.append("".join(fixed_sub))
    return "".join(out)


def clean_visual_latex(visual: str) -> str:
    v = (visual or "").strip()
    if not v:
        return ""
    v = re.sub(r"^\\begin\{center\}\s*", "", v)
    v = re.sub(r"\s*\\end\{center\}$", "", v)
    return v.strip()


def format_paragraphs_latex(text: str) -> str:
    """Converte quebras de linha em parágrafos LaTeX seguros."""
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n", text or "") if p.strip()]
    return "\n\n\\vspace{0.12cm}\n".join(sanitize_latex_text(p) for p in paras)


def build_config_cabecalho(
    escola_nome: str,
    logo_filename: str,
    professor_nome: str,
    ano_serie: str,
    disciplina: str,
    titulo_prova: str,
    instrucoes: str,
) -> str:
    tpl = r"""% Configuração gerada automaticamente
\newcommand{\escolaLogo}{__LOGO__}
\newcommand{\nomeEscola}{__ESCOLA__}
\newcommand{\nomeProfessor}{__PROF__}
\newcommand{\anoSerie}{__ANO__}
\newcommand{\nomeDisciplina}{__DISC__}
\newcommand{\tituloAvaliacao}{__TITULO__}
\newcommand{\textoInstrucoes}{__INSTR__}

\newcommand{\cabecalhoProva}{%
    \noindent
    \begin{minipage}{0.15\textwidth}
        \centering
        \IfFileExists{\escolaLogo}{\includegraphics[width=2.2cm,height=2.2cm,keepaspectratio]{\escolaLogo}}{%
            \begin{tikzpicture}
                \draw[thick] (0,0) rectangle (2.0,2.0);
                \node at (1.0,1.0) {\small LOGO};
            \end{tikzpicture}%
        }
    \end{minipage}%
    \begin{minipage}{0.85\textwidth}
        \begin{center}
            \textbf{\Large \tituloAvaliacao}
        \end{center}
        \vspace{0.15cm}

        \textbf{\nomeEscola} \hfill \textbf{Disciplina:} \nomeDisciplina \vspace{0.15cm}

        \textbf{Professor(a):} \nomeProfessor \hfill \textbf{Data:} \makebox[3cm]{\hrulefill} \\[0.15cm]
        \textbf{Aluno(a):} \makebox[8.0cm]{\hrulefill} \hfill \textbf{Turma: \anoSerie} \makebox[1.5cm]{\hrulefill}
    \end{minipage}

    \vspace{0.3cm}
    \hrule
    \vspace{0.28cm}
    \noindent\textbf{Instruções:} \textoInstrucoes
    \vspace{0.25cm}
}

\newcommand{\linhasResposta}[1]{%
    \par\vspace{0.12cm}%
    \foreach \n in {1,...,#1}{%
        \noindent\textcolor{gray!65}{\rule{\linewidth}{0.4pt}}\\[0.38cm]%
    }%
}

\newcommand{\caixaTextoRef}[5]{%
    \par\vspace{0.18cm}%
    \noindent\fcolorbox{gray!55}{gray!6}{%
        \begin{minipage}{\dimexpr\linewidth-2\fboxsep-2\fboxrule\relax}
            \vspace{0.08cm}
            \textbf{#1 --- #2} \hfill {\footnotesize\textit{#3}}\\[0.12cm]
            {\small #4}\\[0.12cm]
            \hfill {\scriptsize\textit{Fonte: #5}}
            \vspace{0.06cm}
        \end{minipage}%
    }%
    \par\vspace{0.22cm}%
}
"""
    return (
        tpl.replace("__LOGO__", logo_filename)
        .replace("__ESCOLA__", sanitize_latex_text(escola_nome))
        .replace("__PROF__", sanitize_latex_text(professor_nome))
        .replace("__ANO__", sanitize_latex_text(ano_serie))
        .replace("__DISC__", sanitize_latex_text(disciplina))
        .replace("__TITULO__", sanitize_latex_text(titulo_prova))
        .replace("__INSTR__", sanitize_latex_text(instrucoes))
    )

def _render_ref_box_call(ref: dict) -> str:
    rid = sanitize_latex_text(ref.get("id", "Texto de Apoio"))
    titulo = sanitize_latex_text(ref.get("titulo", "Leitura"))
    genero = sanitize_latex_text(ref.get("genero", "Texto"))
    conteudo = format_paragraphs_latex(ref.get("conteudo", ""))
    fonte = sanitize_latex_text(ref.get("fonte", "Elaborado para fins didáticos."))
    return f"\\caixaTextoRef{{{rid}}}{{{titulo}}}{{{genero}}}{{{conteudo}}}{{{fonte}}}"


def render_prova_tex(
    questions: List[dict],
    textos_base: List[dict],
    layout: str = "1col",
    estilo_dissertativa: str = "linhas",
    mostrar_bncc: bool = False,
) -> str:
    use_2col = layout == "2col"
    lines = [
        r"\documentclass[11pt,a4paper]{article}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage[portuguese]{babel}",
        r"\usepackage{amsmath, amssymb}",
        r"\usepackage{graphicx}",
        r"\usepackage{xcolor}",
        r"\usepackage{geometry}",
        r"\usepackage{multicol}",
        r"\usepackage{booktabs}",
        r"\usepackage{etoolbox}",
        r"\usepackage{tikz}",
        r"\usetikzlibrary{shapes.geometric, angles, quotes, calc, positioning, arrows.meta, patterns}",
        r"\usepackage{enumitem}",
        r"",
        r"\geometry{a4paper, top=1.0cm, bottom=1.2cm, left=1.2cm, right=1.2cm, footskip=0.5cm}",
        r"\input{config_cabecalho.tex}",
        r"",
        r"\begin{document}",
        r"",
        r"\cabecalhoProva",
        r"\vspace{0.15cm}",
    ]

    refs_by_id: Dict[str, dict] = {}
    for ref in (textos_base or []):
        rid = (ref.get("id") or "").strip()
        if rid:
            refs_by_id[rid] = ref

    shown_refs = set()

    # Se layout for 2 colunas, textos longos ficam melhores acima das colunas
    if use_2col and textos_base:
        for ref in textos_base:
            lines.append(_render_ref_box_call(ref))
            if ref.get("id"):
                shown_refs.add(ref.get("id").strip())

    if use_2col:
        lines.extend([
            r"\setlength{\columnseprule}{0.4pt}",
            r"\setlength{\columnsep}{0.6cm}",
            r"\begin{multicols}{2}",
        ])

    enum_open = False
    enum_started = False

    for idx, q in enumerate(questions, start=1):
        ref_id = (q.get("texto_ref_id") or "").strip()
        if (not use_2col) and ref_id and ref_id in refs_by_id and ref_id not in shown_refs:
            if enum_open:
                lines.append(r"\end{enumerate}")
                enum_open = False
            lines.append(_render_ref_box_call(refs_by_id[ref_id]))
            shown_refs.add(ref_id)

        if not enum_open:
            if enum_started:
                lines.append(r"\begin{enumerate}[resume, itemsep=0.3cm, leftmargin=*]")
            else:
                lines.append(r"\begin{enumerate}[itemsep=0.3cm, leftmargin=*]")
                enum_started = True
            enum_open = True

        tipo = q.get("tipo", "objetiva")
        hab = sanitize_latex_text(q.get("habilidade", ""))
        enun = sanitize_latex_text(q.get("enunciado", ""))
        visual = clean_visual_latex(q.get("visual_latex", ""))
        espaco = q.get("espaco_cm")
        linhas_resp = int(q.get("linhas_resposta") or 4)
        linhas_resp = max(2, min(linhas_resp, 10))

        prefix = f"\\textbf{{({hab})}} " if (mostrar_bncc and hab) else ""
        lines.append(f"    % --- Questão {idx} ({tipo}) ---")
        lines.append(f"    \\item {prefix}{enun}")

        if visual:
            lines.append(r"    \begin{center}")
            lines.append(visual)
            lines.append(r"    \end{center}")

        if tipo == "objetiva":
            alts = [sanitize_latex_text(x) for x in (q.get("alternativas") or ["", "", "", ""])[:4]]
            lines.append(r"    \begin{enumerate}[label=\alph*), leftmargin=0.5cm, itemsep=0.08cm]")
            for alt in alts:
                lines.append(f"        \\item {alt}")
            lines.append(r"    \end{enumerate}")
            lines.append(r"    \vspace{0.18cm}")

        elif tipo == "dissertativa_itens":
            subitens = [sanitize_latex_text(x) for x in (q.get("subitens") or []) if str(x).strip()]
            if estilo_dissertativa == "linhas":
                lines.append(r"    \begin{enumerate}[label=\alph*), leftmargin=0.5cm, itemsep=0.2cm]")
                for sub in subitens:
                    lines.append(f"        \\item {sub}")
                    lines.append(r"        \linhasResposta{2}")
                lines.append(r"    \end{enumerate}")
            else:
                sp = float(espaco) if espaco else 1.1
                sp = max(0.5, min(sp, 3.0))
                if subitens:
                    lines.append(f"    \\begin{{enumerate}}[label=\\alph*), leftmargin=0.5cm, itemsep={sp:.1f}cm]")
                    for sub in subitens:
                        lines.append(f"        \\item {sub}")
                    lines.append(r"    \end{enumerate}")
                lines.append(f"    \\vspace{{{sp:.1f}cm}}")

        else:  # dissertativa_unica
            if estilo_dissertativa == "linhas":
                lines.append(f"    \\linhasResposta{{{linhas_resp}}}")
            else:
                sp = float(espaco) if espaco else 1.8
                sp = max(0.8, min(sp, 4.5))
                lines.append(f"    \\vspace{{{sp:.1f}cm}}")

        lines.append("")

    if enum_open:
        lines.append(r"\end{enumerate}")
    if use_2col:
        lines.append(r"\end{multicols}")
    lines.append(r"\end{document}")
    return "\n".join(lines)


def render_gabarito_tex(questions: List[dict]) -> str:
    lines = [
        r"\documentclass[10pt,a4paper]{article}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage[portuguese]{babel}",
        r"\usepackage{amsmath, amssymb}",
        r"\usepackage{xcolor}",
        r"\usepackage{geometry}",
        r"\usepackage{booktabs}",
        r"\usepackage{enumitem}",
        r"\usepackage{tikz}",
        r"\geometry{a4paper, top=1.4cm, bottom=1.4cm, left=1.5cm, right=1.5cm}",
        r"\input{config_cabecalho.tex}",
        r"\begin{document}",
        r"\begin{center}",
        r"{\Large \textbf{Gabarito e Resoluções / Expectativas de Resposta}} \\[0.15cm]",
        r"{\large \tituloAvaliacao\ --- \nomeDisciplina\ (\anoSerie)} \\[0.1cm]",
        r"\small \nomeEscola\ --- Professor(a): \nomeProfessor",
        r"\end{center}",
        r"\vspace{0.2cm}\hrule\vspace{0.35cm}",
        r"\begin{enumerate}[itemsep=0.35cm, leftmargin=*]",
    ]

    tipo_labels = {
        "objetiva": "Objetiva",
        "dissertativa_itens": "Dissertativa (subitens)",
        "dissertativa_unica": "Dissertativa",
    }

    for q in questions:
        hab = sanitize_latex_text(q.get("habilidade", "BNCC"))
        nivel = sanitize_latex_text(q.get("nivel", "Média"))
        tipo_lbl = tipo_labels.get(q.get("tipo", "objetiva"), "Questão")
        gab = sanitize_latex_text(q.get("gabarito", ""))
        resol = sanitize_latex_text(q.get("resolucao", ""))
        lines.append(
            f"    \\item \\textbf{{[{hab} -- {tipo_lbl} -- {nivel}]}} "
            f"\\textbf{{Gabarito:}} {gab} \\\\[0.08cm]"
            f"    \\textit{{Comentário / Resolução:}} {resol}"
        )

    lines.extend([r"\end{enumerate}", r"\end{document}"])
    return "\n".join(lines)


def render_slides_tex(questions: List[dict]) -> str:
    lines = [
        r"\documentclass[aspectratio=169]{beamer}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage[brazil]{babel}",
        r"\usepackage{amsmath, amssymb}",
        r"\usepackage{booktabs}",
        r"\usepackage{tikz}",
        r"\usetikzlibrary{shapes.geometric, angles, quotes, calc, arrows.meta, positioning, patterns}",
        r"\usetheme{default}",
        r"\setbeamertemplate{navigation symbols}{}",
        r"\setbeamercolor{structure}{fg=blue!40!black}",
        r"\setbeamercolor{background canvas}{bg=white}",
        r"\setbeamertemplate{blocks}[rounded][shadow=false]",
        r"\setbeamercolor{block title}{bg=blue!10,fg=blue!50!black}",
        r"\setbeamercolor{block body}{bg=gray!5,fg=black}",
        r"\setbeamercolor{block title example}{bg=green!10,fg=green!40!black}",
        r"\setbeamercolor{block body example}{bg=green!2,fg=black}",
        r"\input{config_cabecalho.tex}",
        r"\title{\tituloAvaliacao}",
        r"\subtitle{Correção Comentada --- \nomeDisciplina\ (\anoSerie)}",
        r"\author{Professor(a): \nomeProfessor}",
        r"\date{}",
        r"\begin{document}",
        r"\begin{frame}\titlepage\end{frame}",
        "",
    ]

    for i, q in enumerate(questions, start=1):
        tipo = q.get("tipo", "objetiva")
        hab = sanitize_latex_text(q.get("habilidade", "BNCC"))
        nivel = sanitize_latex_text(q.get("nivel", "Média"))
        t_slide = sanitize_latex_text(q.get("titulo_slide") or f"Questão {i:02d}")
        enun = sanitize_latex_text(q.get("enunciado", ""))
        visual = clean_visual_latex(q.get("visual_latex", ""))
        gab = sanitize_latex_text(q.get("gabarito", ""))
        resol = sanitize_latex_text(q.get("resolucao", ""))

        lines.append(f"% Questão {i:02d}")
        lines.append(f"\\begin{{frame}}{{Questão {i:02d} -- {hab} ({nivel})}}")
        lines.append(f"\\begin{{block}}{{{t_slide}}}")
        lines.append(enun)
        lines.append(r"\end{block}")
        if visual:
            lines.append(r"\begin{center}\scalebox{0.78}{")
            lines.append(visual)
            lines.append(r"}\end{center}")
        if tipo == "objetiva":
            alts = [sanitize_latex_text(x) for x in (q.get("alternativas") or ["", "", "", ""])[:4]]
            lines.append(r"\vspace{0.18cm}\small")
            lines.append(f"a) {alts[0]} \\\\[0.06cm] b) {alts[1]} \\\\[0.06cm]")
            lines.append(f"c) {alts[2]} \\\\[0.06cm] d) {alts[3]}")
        elif tipo == "dissertativa_itens":
            subitens = [sanitize_latex_text(x) for x in (q.get("subitens") or []) if str(x).strip()]
            if subitens:
                lines.append(r"\vspace{0.12cm}\small\begin{enumerate}[a)]")
                for sub in subitens:
                    lines.append(f"    \\item {sub}")
                lines.append(r"\end{enumerate}")
        lines.append(r"\end{frame}")
        lines.append("")

        lines.append(f"\\begin{{frame}}{{Correção -- Questão {i:02d}}}")
        lines.append(f"\\begin{{exampleblock}}{{Gabarito / Resposta Esperada: {gab}}}")
        lines.append(r"\textbf{Comentário / Resolução:}\\[0.15cm]")
        lines.append(resol)
        lines.append(r"\end{exampleblock}")
        lines.append(r"\end{frame}")
        lines.append("")

    lines.append(r"\end{document}")
    return "\n".join(lines)
