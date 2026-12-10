# -*- coding: utf-8 -*-
"""Perfis de Educação Inclusiva (DI, TEA, TDAH, Deficiência Múltipla e Geral) e Níveis de Apoio."""

PERFIS_DEFICIENCIA = {
    "DI": {
        "id": "DI",
        "nome": "Deficiência Intelectual (DI)",
        "sigla": "DI",
        "cor_hex": "#2563EB",
        "resumo": "Linguagem concreta e direta, frases curtas (ordem direta), núcleo essencial da habilidade, menos alternativas e pistas visuais.",
        "fonte_padrao": "sans",
        "tamanho_padrao": "14pt",
        "caixa_padrao": "caixa_alta",
        "espacamento_padrao": "amplo",
        "num_alternativas_padrao": 3,
        "mostrar_checklist_padrao": True,
        "incluir_dica_padrao": True,
        "instrucoes_padrao": "Leia com calma. Faça uma questão de cada vez. Você pode pedir ajuda ao professor quando precisar.",
        "orientacoes_prompt": (
            "ADAPTAÇÃO PARA DEFICIÊNCIA INTELECTUAL (DI):\n"
            "- Foque ESTRITAMENTE no conceito central/essencial da habilidade BNCC, eliminando detalhes periféricos e cálculos ou textos longos.\n"
            "- Use frases muito curtas, vocabulário cotidiano e ordem direta (sujeito + verbo + complemento).\n"
            "- NUNCA use dupla negação, pegadinhas, ironias ou alternativas muito parecidas entre si.\n"
            "- Dê UM comando claro por questão. Sempre que útil, inclua uma dica concreta ou pequeno exemplo-modelo em 'dica'.\n"
            "- Prefira situações concretas do dia a dia do estudante."
        ),
    },
    "TEA": {
        "id": "TEA",
        "nome": "Autismo (TEA)",
        "sigla": "TEA",
        "cor_hex": "#0D9488",
        "resumo": "Linguagem 100% literal (sem ironias ou metáforas), alta previsibilidade, passo a passo explícito e layout limpo sem ruído visual.",
        "fonte_padrao": "sans",
        "tamanho_padrao": "12pt",
        "caixa_padrao": "normal",
        "espacamento_padrao": "amplo",
        "num_alternativas_padrao": 3,
        "mostrar_checklist_padrao": True,
        "incluir_dica_padrao": True,
        "instrucoes_padrao": "Siga a ordem das atividades: 1. Leia. 2. Observe o exemplo. 3. Responda. Marque o quadradinho ao terminar cada atividade.",
        "orientacoes_prompt": (
            "ADAPTAÇÃO PARA TRANSTORNO DO ESPECTRO AUTISTA (TEA):\n"
            "- Use linguagem 100% LITERAL, objetiva e explícita. NUNCA use metáforas obscuras, sentidos figurados sem explicação, ironias ou ambiguidades.\n"
            "- Estruture cada comando com previsibilidade clara (ex.: '1. Leia a frase. 2. Marque a resposta certa.').\n"
            "- Mantenha foco direto no núcleo essencial da habilidade BNCC, com instruções exatas sobre o que fazer.\n"
            "- Evite enunciados longos ou abertos demais; em questões abertas, indique claramente o formato esperado da resposta.\n"
            "- Use a caixa 'dica' como modelo ou referência estruturada para reduzir ansiedade diante da tarefa."
        ),
    },
    "TDAH": {
        "id": "TDAH",
        "nome": "TDAH",
        "sigla": "TDAH",
        "cor_hex": "#D97706",
        "resumo": "Blocos curtos e fracionados, palavras-chave em **negrito**, um comando por vez, textos breves e checklist de foco por questão.",
        "fonte_padrao": "sans",
        "tamanho_padrao": "12pt",
        "caixa_padrao": "normal",
        "espacamento_padrao": "amplo",
        "num_alternativas_padrao": 3,
        "mostrar_checklist_padrao": True,
        "incluir_dica_padrao": True,
        "instrucoes_padrao": "Foque em uma questão por vez! Leia as palavras em negrito e marque a caixinha ao terminar cada atividade.",
        "orientacoes_prompt": (
            "ADAPTAÇÃO PARA TDAH (DÉFICIT DE ATENÇÃO E HIPERATIVIDADE):\n"
            "- Fracione a atividade em blocos bem curtos e objetivos para evitar sobrecarga e perda de foco.\n"
            "- Destaque as 2 ou 3 palavras-chave essenciais de cada enunciado usando **negrito** (ex.: 'Marque a **soma** dos números abaixo').\n"
            "- Dê APENAS UM comando direto por questão (nunca empilhe duas perguntas no mesmo enunciado).\n"
            "- Textos de apoio devem ser muito breves (3 a 5 linhas no máximo) e ir direto ao ponto.\n"
            "- Reduza alternativas distrativas desnecessárias e concentre-se no essencial da habilidade BNCC."
        ),
    },
    "MULTIPLA": {
        "id": "MULTIPLA",
        "nome": "Deficiência Múltipla",
        "sigla": "Múltipla",
        "cor_hex": "#7C3AED",
        "resumo": "Acessibilidade máxima: texto ultracondensado no essencial funcional, 2–3 opções curtas, fonte ampliada, caixa alta e comandos concretos.",
        "fonte_padrao": "espacada",
        "tamanho_padrao": "17pt",
        "caixa_padrao": "caixa_alta",
        "espacamento_padrao": "amplo",
        "num_alternativas_padrao": 2,
        "mostrar_checklist_padrao": True,
        "incluir_dica_padrao": True,
        "instrucoes_padrao": "FAÇA NO SEU TEMPO, COM APOIO DO PROFESSOR. MARQUE, LIGUE OU APONTE A RESPOSTA CERTA.",
        "orientacoes_prompt": (
            "ADAPTAÇÃO PARA DEFICIÊNCIA MÚLTIPLA (ACESSIBILIDADE MÁXIMA):\n"
            "- Extraia apenas o NÚCLEO ESSENCIAL E FUNCIONAL da habilidade BNCC (o conceito mínimo indispensável).\n"
            "- Escreva frases curtíssimas (máximo 10 a 14 palavras por frase), extremamente concretas e fáceis de ler ou ouvir com mediação.\n"
            "- Nas alternativas, banco de palavras e colunas de ligar, use palavras ou expressões muito curtas e bem distintas entre si.\n"
            "- Privilegie reconhecimento visual, associação direta, escolhas simples e respostas curtas (que também possam ser apontadas ou oralizadas com mediador).\n"
            "- Inclua orientações práticas de mediação (como uso de apoio oral, apontamento ou material concreto) em 'mediacao_professor'."
        ),
    },
    "GERAL": {
        "id": "GERAL",
        "nome": "Adaptação Curricular Geral (PEI / AEE)",
        "sigla": "Geral",
        "cor_hex": "#0F766E",
        "resumo": "Flexibilização equilibrada no essencial da BNCC, com linguagem acessível, formatos variados e apoio pedagógico.",
        "fonte_padrao": "sans",
        "tamanho_padrao": "12pt",
        "caixa_padrao": "normal",
        "espacamento_padrao": "amplo",
        "num_alternativas_padrao": 3,
        "mostrar_checklist_padrao": True,
        "incluir_dica_padrao": True,
        "instrucoes_padrao": "Leia cada atividade com atenção e faça no seu ritmo. Em caso de dúvida, peça orientação ao professor.",
        "orientacoes_prompt": (
            "ADAPTAÇÃO CURRICULAR GERAL (FLEXIBILIZAÇÃO PEI / AEE):\n"
            "- Foque nos conceitos essenciais da habilidade BNCC com linguagem clara, direta e acolhedora.\n"
            "- Evite enunciados longos, vocabulário rebuscado ou pegadinhas.\n"
            "- Mantenha alternativas bem distintas e instruções objetivas."
        ),
    },
}


NIVEIS_APOIO = {
    "apoio_maximo": {
        "id": "apoio_maximo",
        "nome": "Nível 1 – Apoio Máximo (Essencial Mínimo)",
        "descricao": "Frases ultracurtas, foco no conceito mínimo da habilidade, dicas explícitas e itens bem simples.",
        "prompt": (
            "NÍVEL DE DIFICULDADE / APOIO: NÍVEL 1 — APOIO MÁXIMO (ESSENCIAL MÍNIMO).\n"
            "- Reduza cada questão ao elemento mais básico e concreto da habilidade BNCC.\n"
            "- Use vocabulário simples, números pequenos (se for Matemática/Ciências) e textos de no máximo 3 a 4 linhas.\n"
            "- Em todas as questões, forneça uma 'dica' bem objetiva que ajude o estudante a iniciar o raciocínio sem dar a resposta pronta."
        ),
    },
    "apoio_moderado": {
        "id": "apoio_moderado",
        "nome": "Nível 2 – Apoio Moderado (Essencial Guiado)",
        "descricao": "Conceito essencial da habilidade com linguagem acessível, pistas leves e desafio equilibrado.",
        "prompt": (
            "NÍVEL DE DIFICULDADE / APOIO: NÍVEL 2 — APOIO MODERADO (ESSENCIAL GUIADO).\n"
            "- Trabalhe o núcleo essencial da habilidade BNCC com complexidade reduzida e comandos claros.\n"
            "- Mantenha frases curtas, mas permita pequenas relações de causa-efeito ou interpretação direta.\n"
            "- Inclua dicas curtas nas questões que exigirem maior atenção."
        ),
    },
    "apoio_leve": {
        "id": "apoio_leve",
        "nome": "Nível 3 – Apoio Leve (Autonomia Assistida)",
        "descricao": "Essencial da habilidade BNCC com enunciados objetivos, organização clara e menor dependência de dicas.",
        "prompt": (
            "NÍVEL DE DIFICULDADE / APOIO: NÍVEL 3 — APOIO LEVE (AUTONOMIA ASSISTIDA).\n"
            "- Cubra o essencial da habilidade BNCC mantendo acessibilidade linguística, estrutura limpa e ausência de pegadinhas.\n"
            "- Estimule a autonomia do estudante com questões claras, diretas e bem organizadas."
        ),
    },
}
