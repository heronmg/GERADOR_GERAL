# -*- coding: utf-8 -*-
import base64
import json
import os
import tempfile
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from .bncc_catalogo import BNCC_CATALOGO, DISCIPLINA_PROFILES
from .perfis_inclusao import NIVEIS_APOIO, PERFIS_DEFICIENCIA
from .latex_utils import PRESET_SCHOOLS, prepare_logo, run_pdflatex

from .bncc_gemini import generate_multidisciplinary_exam
from .bncc_latex import (
    build_config_cabecalho as bncc_build_cabecalho,
    render_gabarito_tex as bncc_render_gabarito,
    render_prova_tex as bncc_render_prova,
    render_slides_tex as bncc_render_slides,
)

from .saeb_gemini import (
    SAEB_BANCO_BASE,
    SAEB_CATALOGO,
    generate_questions_with_gemini as saeb_generate_questions,
)
from .saeb_latex import (
    build_config_cabecalho as saeb_build_cabecalho,
    render_gabarito_tex as saeb_render_gabarito,
    render_prova_tex as saeb_render_prova,
    render_slides_tex as saeb_render_slides,
)

from .adaptado_gemini import generate_adapted_activity
from .tca_gemini import generate_tca
from .tca_latex import render_gabarito_tca_tex, render_tca_tex

from .fixacao_catalogo import FIXACAO_CATALOGO
from .fixacao_gemini import generate_fixacao_list
from .fixacao_latex import render_fixacao_tex, render_gabarito_fixacao_tex

from .adaptado_latex import (
    build_config_cabecalho as adapt_build_cabecalho,
    build_config_cabecalho_avaliacao_1folha,
    render_atividade_tex,
    render_avaliacao_1folha_tex,
    render_gabarito_mediacao_tex,
)

app = FastAPI(title="Central de Geradores Educacionais — BNCC, SAEB e Inclusão")

BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, "static")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def _resolve_api_key(api_key: Optional[str]) -> str:
    key = (api_key or "").strip() or os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise HTTPException(
            status_code=400,
            detail="Informe sua chave da Gemini API (Google AI Studio) ou configure GEMINI_API_KEY no servidor.",
        )
    return key


def _serve_html(filename: str) -> str:
    with open(os.path.join(STATIC_DIR, filename), "r", encoding="utf-8") as f:
        return f.read()


# ==============================================================================
# PÁGINAS & RECURSOS COMPARTILHADOS
# ==============================================================================

@app.get("/", response_class=HTMLResponse)
def index():
    return _serve_html("index.html")


@app.get("/tab/bncc", response_class=HTMLResponse)
def tab_bncc():
    return _serve_html("bncc.html")


@app.get("/tab/saeb", response_class=HTMLResponse)
def tab_saeb():
    return _serve_html("saeb.html")


@app.get("/tab/adaptado", response_class=HTMLResponse)
def tab_adaptado():
    return _serve_html("adaptado.html")


@app.get("/tab/aval-adaptada", response_class=HTMLResponse)
def tab_aval_adaptada():
    return _serve_html("aval_adaptada.html")


@app.get("/tab/fixacao", response_class=HTMLResponse)
def tab_fixacao():
    return _serve_html("fixacao.html")


@app.get("/tab/tca", response_class=HTMLResponse)
def tab_tca():
    return _serve_html("tca.html")


@app.get("/api/health")
def health():
    has_server_key = bool(os.environ.get("GEMINI_API_KEY", "").strip())
    return {"status": "ok", "has_server_key": has_server_key}




@app.get("/static/{filename}")
def get_static_file(filename: str):
    safe_name = os.path.basename(filename)
    path = os.path.join(STATIC_DIR, safe_name)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Arquivo estático não encontrado.")
    return FileResponse(path)


@app.get("/assets/{filename}")
def get_asset(filename: str):
    safe_name = os.path.basename(filename)
    path = os.path.join(ASSETS_DIR, safe_name)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return FileResponse(path)


# ==============================================================================
# ABA 1: PROVAS BNCC (6º ao 9º Ano)
# ==============================================================================

@app.get("/api/bncc/catalogo")
def bncc_get_catalogo():
    return {"profiles": DISCIPLINA_PROFILES, "bncc": BNCC_CATALOGO}


@app.post("/api/bncc/generate-exam")
async def bncc_api_generate_exam(
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    habilidades: str = Form(...),
    qtd_objetivas: int = Form(4),
    qtd_dissertativas_itens: int = Form(2),
    qtd_dissertativas_unicas: int = Form(2),
    qtd_textos_base: int = Form(1),
    dificuldade: str = Form("Equilibrada (Fácil, Média e Difícil)"),
    observacoes: str = Form(""),
    incluir_visuais: bool = Form(True),
    api_key: Optional[str] = Form(None),
):
    key = _resolve_api_key(api_key)
    total = qtd_objetivas + qtd_dissertativas_itens + qtd_dissertativas_unicas
    if not (1 <= total <= 25):
        raise HTTPException(status_code=400, detail="O total de questões deve ficar entre 1 e 25.")
    try:
        return generate_multidisciplinary_exam(
            api_key=key,
            disciplina=disciplina,
            ano_serie=ano_serie,
            habilidades=habilidades,
            qtd_objetivas=qtd_objetivas,
            qtd_dissertativas_itens=qtd_dissertativas_itens,
            qtd_dissertativas_unicas=qtd_dissertativas_unicas,
            qtd_textos_base=qtd_textos_base,
            dificuldade=dificuldade,
            observacoes=observacoes,
            incluir_visuais=incluir_visuais,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar prova com Gemini: {str(e)}")


@app.post("/api/bncc/compile-pdfs")
async def bncc_api_compile_pdfs(
    escola_preset: str = Form("HELO"),
    escola_nome: str = Form("EMEF Profª Heloisa de Castro Encarnação Pinto Barboza"),
    professor_nome: str = Form("Prof. Heron Gonzalez"),
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    titulo_prova: str = Form("Prova Bimestral"),
    instrucoes: str = Form("Leia cada questão com atenção. Boa prova!"),
    layout: str = Form("1col"),
    estilo_dissertativa: str = Form("linhas"),
    mostrar_bncc: bool = Form(False),
    incluir_slides: bool = Form(False),
    incluir_latex: bool = Form(False),
    textos_json: str = Form("[]"),
    questoes_json: str = Form(...),
    logo_file: Optional[UploadFile] = File(None),
):
    try:
        questoes = json.loads(questoes_json)
        textos_base = json.loads(textos_json or "[]")
    except Exception:
        raise HTTPException(status_code=400, detail="JSON de questões ou textos inválido.")
    if not questoes:
        raise HTTPException(status_code=400, detail="Adicione pelo menos uma questão.")

    with tempfile.TemporaryDirectory(prefix="bncc_multi_pdf_") as tmpdir:
        logo_filename = await prepare_logo(tmpdir, ASSETS_DIR, escola_preset, logo_file)
        config_tex = bncc_build_cabecalho(
            escola_nome=escola_nome,
            logo_filename=logo_filename,
            professor_nome=professor_nome,
            ano_serie=ano_serie,
            disciplina=disciplina,
            titulo_prova=titulo_prova,
            instrucoes=instrucoes,
        )
        prova_tex = bncc_render_prova(
            questions=questoes,
            textos_base=textos_base,
            layout=layout,
            estilo_dissertativa=estilo_dissertativa,
            mostrar_bncc=mostrar_bncc,
        )
        gab_tex = bncc_render_gabarito(questoes)

        files_to_write = {
            "config_cabecalho.tex": config_tex,
            "Prova.tex": prova_tex,
            "Gabarito_Resolucao.tex": gab_tex,
        }
        pdfs_to_build = ["Prova.tex", "Gabarito_Resolucao.tex"]
        if incluir_slides:
            files_to_write["Slides_Correcao.tex"] = bncc_render_slides(questoes)
            pdfs_to_build.append("Slides_Correcao.tex")

        for fname, content in files_to_write.items():
            with open(os.path.join(tmpdir, fname), "w", encoding="utf-8") as f:
                f.write(content)

        try:
            for tex_name in pdfs_to_build:
                run_pdflatex(tmpdir, tex_name)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        output_files = []
        for tex_name in pdfs_to_build:
            pdf_name = tex_name.replace(".tex", ".pdf")
            with open(os.path.join(tmpdir, pdf_name), "rb") as pf:
                output_files.append({
                    "filename": pdf_name,
                    "mime": "application/pdf",
                    "b64": base64.b64encode(pf.read()).decode("ascii"),
                })
        if incluir_latex:
            for tex_name in files_to_write:
                with open(os.path.join(tmpdir, tex_name), "rb") as tf:
                    output_files.append({
                        "filename": tex_name,
                        "mime": "text/plain;charset=utf-8",
                        "b64": base64.b64encode(tf.read()).decode("ascii"),
                    })
        return JSONResponse({"files": output_files})


# ==============================================================================
# ABA 2: SIMULADOS SAEB (5º e 9º Ano)
# ==============================================================================

@app.get("/api/saeb/catalogo")
def saeb_get_catalogo():
    stats = {}
    for disc, anos in SAEB_BANCO_BASE.items():
        stats[disc] = {}
        for ano, descs in anos.items():
            total_itens = sum(len(v) for v in descs.values())
            bancas = sorted({it["banca"] for v in descs.values() for it in v})
            stats[disc][ano] = {
                "descritores_banco": len(descs),
                "total_itens": total_itens,
                "bancas": bancas[:12],
            }
    return {"catalogo": SAEB_CATALOGO, "banco_stats": stats}


@app.post("/api/saeb/generate-questions")
async def saeb_api_generate_questions(
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("9º Ano"),
    descritores_codes_json: str = Form("[]"),
    descritores: str = Form(""),
    qtd_questoes: int = Form(10),
    dificuldade: str = Form("Equilibrada (Fácil, Média e Difícil)"),
    banco_referencia: str = Form(""),
    incluir_tikz: bool = Form(True),
    usar_banco_base: bool = Form(True),
    api_key: Optional[str] = Form(None),
):
    key = _resolve_api_key(api_key)
    if not (1 <= qtd_questoes <= 30):
        raise HTTPException(status_code=400, detail="A quantidade de questões deve estar entre 1 e 30.")
    try:
        codes = json.loads(descritores_codes_json) if descritores_codes_json else []
    except Exception:
        codes = []
    try:
        questoes = saeb_generate_questions(
            api_key=key,
            disciplina=disciplina,
            ano_serie=ano_serie,
            descritores_codes=codes,
            descritores_texto_livre=descritores,
            qtd_questoes=qtd_questoes,
            dificuldade=dificuldade,
            banco_referencia=banco_referencia,
            incluir_tikz=incluir_tikz,
            usar_banco_base=usar_banco_base,
        )
        return {"questoes": questoes}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar questões SAEB com Gemini: {str(e)}")


@app.post("/api/saeb/compile-pdfs")
async def saeb_api_compile_pdfs(
    escola_preset: str = Form("FPS"),
    escola_nome: str = Form("EMEF Prof. Francisco de Paula Santos"),
    professor_nome: str = Form("Heron Gonzalez"),
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("9º Ano"),
    tipo_avaliacao: str = Form("Simulado Diagnóstico - SAEB"),
    titulo_prova: str = Form("Simulado de Matemática"),
    descritores_str: str = Form("Geral"),
    questoes_json: str = Form(...),
    incluir_prova: bool = Form(True),
    incluir_gabarito: bool = Form(True),
    incluir_slides: bool = Form(False),
    incluir_cartao_resposta: bool = Form(True),
    layout_colunas: str = Form("auto"),
    logo_file: Optional[UploadFile] = File(None),
):
    try:
        questoes = json.loads(questoes_json)
    except Exception:
        raise HTTPException(status_code=400, detail="JSON de questões inválido.")
    if not questoes:
        raise HTTPException(status_code=400, detail="Nenhuma questão informada para compilar.")

    if layout_colunas == "1":
        colunas = 1
    elif layout_colunas == "2":
        colunas = 2
    else:
        colunas = 1 if disciplina == "Língua Portuguesa" else 2

    with tempfile.TemporaryDirectory(prefix="saeb_pdf_") as tmpdir:
        logo_filename = await prepare_logo(tmpdir, ASSETS_DIR, escola_preset, logo_file, "LOGO_ESCOLA.png")
        config_tex = saeb_build_cabecalho(escola_nome, logo_filename, professor_nome, ano_serie)
        with open(os.path.join(tmpdir, "config_cabecalho.tex"), "w", encoding="utf-8") as f:
            f.write(config_tex)

        outputs = []
        try:
            if incluir_prova:
                with open(os.path.join(tmpdir, "Prova.tex"), "w", encoding="utf-8") as f:
                    f.write(
                        saeb_render_prova(
                            tipo_avaliacao,
                            titulo_prova,
                            descritores_str,
                            questoes,
                            colunas=colunas,
                            incluir_cartao_resposta=incluir_cartao_resposta,
                        )
                    )
                run_pdflatex(tmpdir, "Prova.tex")
                outputs.append(("Prova.pdf", "Prova.pdf"))
            if incluir_gabarito:
                with open(os.path.join(tmpdir, "Gabarito.tex"), "w", encoding="utf-8") as f:
                    f.write(saeb_render_gabarito(titulo_prova, questoes))
                run_pdflatex(tmpdir, "Gabarito.tex")
                outputs.append(("Gabarito.pdf", "Gabarito.pdf"))
            if incluir_slides:
                with open(os.path.join(tmpdir, "Slides_Correcao.tex"), "w", encoding="utf-8") as f:
                    f.write(
                        saeb_render_slides(
                            titulo_prova,
                            f"{disciplina} — {ano_serie} ({tipo_avaliacao})",
                            questoes,
                        )
                    )
                run_pdflatex(tmpdir, "Slides_Correcao.tex")
                outputs.append(("Slides_Correcao.pdf", "Slides_Correcao.pdf"))
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        if not outputs:
            raise HTTPException(status_code=400, detail="Selecione ao menos um PDF para compilar.")

        files_payload = []
        for out_name, path_name in outputs:
            with open(os.path.join(tmpdir, path_name), "rb") as pf:
                b64 = base64.b64encode(pf.read()).decode("ascii")
            files_payload.append({"filename": out_name, "content_base64": b64})
        return {"files": files_payload}


# ==============================================================================
# ABA 3: ATIVIDADES ADAPTADAS E INCLUSIVAS
# ==============================================================================

@app.get("/api/adaptado/catalogo")
def adaptado_get_catalogo():
    return {
        "profiles": DISCIPLINA_PROFILES,
        "bncc": BNCC_CATALOGO,
        "perfis_deficiencia": PERFIS_DEFICIENCIA,
        "niveis_apoio": NIVEIS_APOIO,
    }


@app.post("/api/adaptado/generate-adapted")
async def adaptado_api_generate(
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    habilidades: str = Form(...),
    perfil_id: str = Form("DI"),
    nivel_apoio_id: str = Form("apoio_moderado"),
    num_alternativas: int = Form(3),
    qtd_objetivas: int = Form(2),
    qtd_ligar: int = Form(1),
    qtd_completar: int = Form(1),
    qtd_vf: int = Form(1),
    qtd_ordenar: int = Form(0),
    qtd_abertas: int = Form(1),
    qtd_textos_base: int = Form(1),
    incluir_dicas: bool = Form(True),
    incluir_visuais: bool = Form(True),
    observacoes: str = Form(""),
    api_key: Optional[str] = Form(None),
):
    key = _resolve_api_key(api_key)
    total = qtd_objetivas + qtd_ligar + qtd_completar + qtd_vf + qtd_ordenar + qtd_abertas
    if not (1 <= total <= 20):
        raise HTTPException(status_code=400, detail="O total de atividades deve ficar entre 1 e 20.")
    try:
        return generate_adapted_activity(
            api_key=key,
            disciplina=disciplina,
            ano_serie=ano_serie,
            habilidades=habilidades,
            perfil_id=perfil_id,
            nivel_apoio_id=nivel_apoio_id,
            num_alternativas=num_alternativas,
            qtd_objetivas=qtd_objetivas,
            qtd_ligar=qtd_ligar,
            qtd_completar=qtd_completar,
            qtd_vf=qtd_vf,
            qtd_ordenar=qtd_ordenar,
            qtd_abertas=qtd_abertas,
            qtd_textos_base=qtd_textos_base,
            incluir_dicas=incluir_dicas,
            incluir_visuais=incluir_visuais,
            observacoes=observacoes,
            modo_avaliacao_1folha=False,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar atividade adaptada: {str(e)}")


@app.post("/api/adaptado/compile-pdfs")
async def adaptado_api_compile_pdfs(
    escola_preset: str = Form("HELO"),
    escola_nome: str = Form("EMEF Profª Heloisa de Castro Encarnação Pinto Barboza"),
    professor_nome: str = Form("Prof. Heron Gonzalez"),
    estudante_nome: str = Form(""),
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    titulo_atividade: str = Form("Atividade Adaptada"),
    instrucoes: str = Form("Leia com calma. Faça uma atividade por vez."),
    perfil_id: str = Form("DI"),
    nivel_apoio_id: str = Form("apoio_moderado"),
    tamanho_fonte: str = Form("14pt"),
    tipo_fonte: str = Form("sans"),
    caixa_alta: bool = Form(False),
    espacamento: str = Form("amplo"),
    mostrar_bncc: bool = Form(False),
    mostrar_checklist: bool = Form(True),
    incluir_latex: bool = Form(False),
    orientacoes_mediacao_json: str = Form("[]"),
    textos_json: str = Form("[]"),
    questoes_json: str = Form(...),
    logo_file: Optional[UploadFile] = File(None),
):
    try:
        questoes = json.loads(questoes_json)
        textos_base = json.loads(textos_json or "[]")
        orientacoes_mediacao = json.loads(orientacoes_mediacao_json or "[]")
    except Exception:
        raise HTTPException(status_code=400, detail="JSON inválido.")
    if not questoes:
        raise HTTPException(status_code=400, detail="Adicione pelo menos uma atividade.")

    perfil_nome = PERFIS_DEFICIENCIA.get(perfil_id, PERFIS_DEFICIENCIA["DI"])["nome"]
    nivel_nome = NIVEIS_APOIO.get(nivel_apoio_id, NIVEIS_APOIO["apoio_moderado"])["nome"]

    with tempfile.TemporaryDirectory(prefix="bncc_adapt_pdf_") as tmpdir:
        logo_filename = await prepare_logo(tmpdir, ASSETS_DIR, escola_preset, logo_file)
        config_tex = adapt_build_cabecalho(
            escola_nome=escola_nome,
            logo_filename=logo_filename,
            professor_nome=professor_nome,
            ano_serie=ano_serie,
            disciplina=disciplina,
            titulo_atividade=titulo_atividade,
            instrucoes=instrucoes,
            estudante_nome=estudante_nome,
            caixa_alta=caixa_alta,
        )
        ativ_tex = render_atividade_tex(
            questions=questoes,
            textos_base=textos_base,
            tamanho_fonte=tamanho_fonte,
            tipo_fonte=tipo_fonte,
            caixa_alta=caixa_alta,
            espacamento=espacamento,
            mostrar_bncc=mostrar_bncc,
            mostrar_checklist=mostrar_checklist,
        )
        gab_tex = render_gabarito_mediacao_tex(
            questions=questoes,
            orientacoes_mediacao_geral=orientacoes_mediacao,
            perfil_nome=perfil_nome,
            nivel_nome=nivel_nome,
            disciplina=disciplina,
            ano_serie=ano_serie,
            titulo_atividade=titulo_atividade,
        )

        files_to_write = {
            "config_cabecalho.tex": config_tex,
            "Atividade_Adaptada.tex": ativ_tex,
            "Gabarito_Guia_Professor.tex": gab_tex,
        }
        pdfs_to_build = ["Atividade_Adaptada.tex", "Gabarito_Guia_Professor.tex"]
        for fname, content in files_to_write.items():
            with open(os.path.join(tmpdir, fname), "w", encoding="utf-8") as f:
                f.write(content)
        try:
            for tex_name in pdfs_to_build:
                run_pdflatex(tmpdir, tex_name)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        output_files = []
        for tex_name in pdfs_to_build:
            pdf_name = tex_name.replace(".tex", ".pdf")
            with open(os.path.join(tmpdir, pdf_name), "rb") as pf:
                output_files.append({
                    "filename": pdf_name,
                    "mime": "application/pdf",
                    "b64": base64.b64encode(pf.read()).decode("ascii"),
                })
        if incluir_latex:
            for tex_name in files_to_write:
                with open(os.path.join(tmpdir, tex_name), "rb") as tf:
                    output_files.append({
                        "filename": tex_name,
                        "mime": "text/plain;charset=utf-8",
                        "b64": base64.b64encode(tf.read()).decode("ascii"),
                    })
        return JSONResponse({"files": output_files})


# ==============================================================================
# ABA 4: AVALIAÇÕES ADAPTADAS EM 1 FOLHA A4
# ==============================================================================

@app.post("/api/aval-adaptada/generate")
async def aval_adaptada_api_generate(
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    habilidades: str = Form(...),
    perfil_id: str = Form("DI"),
    nivel_apoio_id: str = Form("apoio_moderado"),
    num_alternativas: int = Form(3),
    qtd_objetivas: int = Form(2),
    qtd_ligar: int = Form(1),
    qtd_completar: int = Form(1),
    qtd_vf: int = Form(0),
    qtd_ordenar: int = Form(0),
    qtd_abertas: int = Form(0),
    qtd_textos_base: int = Form(0),
    incluir_dicas: bool = Form(True),
    incluir_visuais: bool = Form(False),
    observacoes: str = Form(""),
    api_key: Optional[str] = Form(None),
):
    key = _resolve_api_key(api_key)
    total = qtd_objetivas + qtd_ligar + qtd_completar + qtd_vf + qtd_ordenar + qtd_abertas
    if not (1 <= total <= 10):
        raise HTTPException(status_code=400, detail="Para caber em 1 folha, escolha entre 1 e 10 questões (recomendado: 3 a 5).")
    try:
        return generate_adapted_activity(
            api_key=key,
            disciplina=disciplina,
            ano_serie=ano_serie,
            habilidades=habilidades,
            perfil_id=perfil_id,
            nivel_apoio_id=nivel_apoio_id,
            num_alternativas=num_alternativas,
            qtd_objetivas=qtd_objetivas,
            qtd_ligar=qtd_ligar,
            qtd_completar=qtd_completar,
            qtd_vf=qtd_vf,
            qtd_ordenar=qtd_ordenar,
            qtd_abertas=qtd_abertas,
            qtd_textos_base=qtd_textos_base,
            incluir_dicas=incluir_dicas,
            incluir_visuais=incluir_visuais,
            observacoes=observacoes,
            modo_avaliacao_1folha=True,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar avaliação adaptada: {str(e)}")


@app.post("/api/aval-adaptada/compile-pdfs")
async def aval_adaptada_api_compile_pdfs(
    escola_preset: str = Form("HELO"),
    escola_nome: str = Form("EMEF Profª Heloisa de Castro Encarnação Pinto Barboza"),
    professor_nome: str = Form("Prof. Heron Gonzalez"),
    estudante_nome: str = Form(""),
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    titulo_avaliacao: str = Form("Avaliação Adaptada"),
    instrucoes: str = Form("Leia com calma e responda no seu tempo."),
    valor_total: str = Form("10,0"),
    perfil_id: str = Form("DI"),
    nivel_apoio_id: str = Form("apoio_moderado"),
    tamanho_fonte: str = Form("12pt"),
    tipo_fonte: str = Form("sans"),
    caixa_alta: bool = Form(False),
    colunas: int = Form(1),
    mostrar_bncc: bool = Form(False),
    mostrar_valor: bool = Form(True),
    incluir_latex: bool = Form(False),
    orientacoes_mediacao_json: str = Form("[]"),
    textos_json: str = Form("[]"),
    questoes_json: str = Form(...),
    logo_file: Optional[UploadFile] = File(None),
):
    try:
        questoes = json.loads(questoes_json)
        textos_base = json.loads(textos_json or "[]")
        orientacoes_mediacao = json.loads(orientacoes_mediacao_json or "[]")
    except Exception:
        raise HTTPException(status_code=400, detail="JSON inválido.")
    if not questoes:
        raise HTTPException(status_code=400, detail="Adicione pelo menos uma questão.")

    perfil_nome = PERFIS_DEFICIENCIA.get(perfil_id, PERFIS_DEFICIENCIA["DI"])["nome"]
    nivel_nome = NIVEIS_APOIO.get(nivel_apoio_id, NIVEIS_APOIO["apoio_moderado"])["nome"]

    with tempfile.TemporaryDirectory(prefix="aval_adapt_1folha_") as tmpdir:
        logo_filename = await prepare_logo(tmpdir, ASSETS_DIR, escola_preset, logo_file)
        config_tex = build_config_cabecalho_avaliacao_1folha(
            escola_nome=escola_nome,
            logo_filename=logo_filename,
            professor_nome=professor_nome,
            ano_serie=ano_serie,
            disciplina=disciplina,
            titulo_avaliacao=titulo_avaliacao,
            instrucoes=instrucoes,
            estudante_nome=estudante_nome,
            valor_total=valor_total,
            caixa_alta=caixa_alta,
        )
        aval_tex = render_avaliacao_1folha_tex(
            questions=questoes,
            textos_base=textos_base,
            tamanho_fonte=tamanho_fonte,
            tipo_fonte=tipo_fonte,
            caixa_alta=caixa_alta,
            colunas=colunas,
            mostrar_bncc=mostrar_bncc,
            mostrar_valor=mostrar_valor,
        )
        gab_tex = render_gabarito_mediacao_tex(
            questions=questoes,
            orientacoes_mediacao_geral=orientacoes_mediacao,
            perfil_nome=perfil_nome,
            nivel_nome=nivel_nome,
            disciplina=disciplina,
            ano_serie=ano_serie,
            titulo_atividade=f"{titulo_avaliacao} (Valor: {valor_total})",
        )

        files_to_write = {
            "config_cabecalho.tex": config_tex,
            "Avaliacao_Adaptada_1Folha.tex": aval_tex,
            "Gabarito_Avaliacao_Adaptada.tex": gab_tex,
        }
        pdfs_to_build = ["Avaliacao_Adaptada_1Folha.tex", "Gabarito_Avaliacao_Adaptada.tex"]
        for fname, content in files_to_write.items():
            with open(os.path.join(tmpdir, fname), "w", encoding="utf-8") as f:
                f.write(content)

        num_paginas_aval = 1
        try:
            num_paginas_aval = run_pdflatex(tmpdir, "Avaliacao_Adaptada_1Folha.tex")
            run_pdflatex(tmpdir, "Gabarito_Avaliacao_Adaptada.tex")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        output_files = []
        for tex_name in pdfs_to_build:
            pdf_name = tex_name.replace(".tex", ".pdf")
            with open(os.path.join(tmpdir, pdf_name), "rb") as pf:
                output_files.append({
                    "filename": pdf_name,
                    "mime": "application/pdf",
                    "b64": base64.b64encode(pf.read()).decode("ascii"),
                })
        if incluir_latex:
            for tex_name in files_to_write:
                with open(os.path.join(tmpdir, tex_name), "rb") as tf:
                    output_files.append({
                        "filename": tex_name,
                        "mime": "text/plain;charset=utf-8",
                        "b64": base64.b64encode(tf.read()).decode("ascii"),
                    })
        return JSONResponse({"files": output_files, "num_paginas": num_paginas_aval})


# ==============================================================================
# ABA 5: LISTAS DE FIXAÇÃO (ATÉ 50 EXERCÍCIOS — 2 POR FOLHA A4 PAISAGEM)
# ==============================================================================

@app.get("/api/fixacao/catalogo")
def fixacao_get_catalogo():
    return FIXACAO_CATALOGO


@app.post("/api/fixacao/generate")
async def fixacao_api_generate(
    disciplina: str = Form("Matemática"),
    topicos: str = Form(...),
    qtd_exercicios: int = Form(30),
    nivel: str = Form("Progressivo (do mais simples ao intermediário)"),
    observacoes: str = Form(""),
    api_key: Optional[str] = Form(None),
):
    key = _resolve_api_key(api_key)
    if not (5 <= qtd_exercicios <= 50):
        raise HTTPException(status_code=400, detail="A quantidade deve ficar entre 5 e 50 exercícios.")
    try:
        return generate_fixacao_list(
            api_key=key,
            disciplina=disciplina,
            topicos=topicos,
            qtd_exercicios=qtd_exercicios,
            nivel=nivel,
            observacoes=observacoes,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar lista de fixação: {str(e)}")


@app.post("/api/fixacao/compile-pdfs")
async def fixacao_api_compile_pdfs(
    escola_preset: str = Form("HELO"),
    escola_nome: str = Form("EMEF Profª Heloisa de Castro Encarnação Pinto Barboza"),
    professor_nome: str = Form("Prof. Heron Gonzalez"),
    disciplina: str = Form("Matemática"),
    turma: str = Form(""),
    titulo: str = Form("Atividade de Fixação"),
    instrucoes: str = Form("Resolva os exercícios abaixo deixando os cálculos registrados."),
    duas_por_folha: bool = Form(True),
    colunas: int = Form(3),
    espacamento: str = Form("medio"),
    tamanho_fonte: str = Form("11pt"),
    incluir_latex: bool = Form(False),
    exercicios_json: str = Form(...),
    logo_file: Optional[UploadFile] = File(None),
):
    try:
        exercicios = json.loads(exercicios_json)
    except Exception:
        raise HTTPException(status_code=400, detail="JSON de exercícios inválido.")
    if not exercicios:
        raise HTTPException(status_code=400, detail="Gere ou adicione pelo menos um exercício.")

    with tempfile.TemporaryDirectory(prefix="fixacao_pdf_") as tmpdir:
        logo_filename = await prepare_logo(tmpdir, ASSETS_DIR, escola_preset, logo_file)
        lista_tex = render_fixacao_tex(
            escola_nome=escola_nome,
            logo_filename=logo_filename,
            professor_nome=professor_nome,
            disciplina=disciplina,
            turma=turma,
            titulo=titulo,
            instrucoes=instrucoes,
            exercicios=exercicios,
            duas_por_folha=duas_por_folha,
            colunas=colunas,
            espacamento=espacamento,
            tamanho_fonte=tamanho_fonte,
        )
        gab_tex = render_gabarito_fixacao_tex(
            titulo=titulo,
            disciplina=disciplina,
            exercicios=exercicios,
        )

        files_to_write = {
            "Lista_Fixacao.tex": lista_tex,
            "Gabarito_Fixacao.tex": gab_tex,
        }
        pdfs_to_build = ["Lista_Fixacao.tex", "Gabarito_Fixacao.tex"]
        for fname, content in files_to_write.items():
            with open(os.path.join(tmpdir, fname), "w", encoding="utf-8") as f:
                f.write(content)

        num_paginas = 1
        try:
            num_paginas = run_pdflatex(tmpdir, "Lista_Fixacao.tex")
            run_pdflatex(tmpdir, "Gabarito_Fixacao.tex")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        output_files = []
        for tex_name in pdfs_to_build:
            pdf_name = tex_name.replace(".tex", ".pdf")
            with open(os.path.join(tmpdir, pdf_name), "rb") as pf:
                output_files.append({
                    "filename": pdf_name,
                    "mime": "application/pdf",
                    "b64": base64.b64encode(pf.read()).decode("ascii"),
                })
        if incluir_latex:
            for tex_name in files_to_write:
                with open(os.path.join(tmpdir, tex_name), "rb") as tf:
                    output_files.append({
                        "filename": tex_name,
                        "mime": "text/plain;charset=utf-8",
                        "b64": base64.b64encode(tf.read()).decode("ascii"),
                    })
        return JSONResponse({"files": output_files, "num_paginas": num_paginas})


# ==============================================================================
# ABA 6: TRABALHO DE COMPENSAÇÃO DE AUSÊNCIA (TCA)
# ==============================================================================

@app.post("/api/tca/generate")
async def tca_api_generate(
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("7º Ano"),
    habilidades: str = Form(...),
    qtd_paginas: int = Form(2),
    qtd_questoes: int = Form(10),
    periodo_tipo: str = Form("Compensação Bimestral"),
    incluir_visuais: bool = Form(True),
    observacoes: str = Form(""),
    api_key: Optional[str] = Form(None),
):
    key = _resolve_api_key(api_key)
    if not (1 <= qtd_paginas <= 6):
        raise HTTPException(status_code=400, detail="A quantidade de páginas do trabalho deve ficar entre 1 e 6.")
    if not (4 <= qtd_questoes <= 20):
        raise HTTPException(status_code=400, detail="A quantidade de exercícios deve ficar entre 4 e 20.")
    try:
        return generate_tca(
            api_key=key,
            disciplina=disciplina,
            ano_serie=ano_serie,
            habilidades=habilidades,
            qtd_paginas=qtd_paginas,
            qtd_questoes=qtd_questoes,
            periodo_tipo=periodo_tipo,
            incluir_visuais=incluir_visuais,
            observacoes=observacoes,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar TCA com Gemini: {str(e)}")


@app.post("/api/tca/compile-pdfs")
async def tca_api_compile_pdfs(
    escola_preset: str = Form("FPS"),
    escola_nome: str = Form("EMEF Prof. Francisco de Paula Santos"),
    professor_nome: str = Form("Prof. Heron Gonzalez"),
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("7º Ano"),
    turmas_str: str = Form("( ) A   ( ) B"),
    bimestre: str = Form(""),
    periodo_tipo: str = Form("Compensação Bimestral"),
    tema_resumido: str = Form(""),
    instrucoes_atividade: str = Form("Leia cada questão com atenção. Deixe todos os cálculos e etapas registrados."),
    incluir_latex: bool = Form(False),
    paginas_json: str = Form(...),
    questoes_json: str = Form(...),
    logo_file: Optional[UploadFile] = File(None),
):
    try:
        paginas = json.loads(paginas_json)
        questoes = json.loads(questoes_json)
    except Exception:
        raise HTTPException(status_code=400, detail="JSON de páginas ou questões inválido.")
    if not questoes:
        raise HTTPException(status_code=400, detail="Adicione pelo menos uma questão.")

    with tempfile.TemporaryDirectory(prefix="tca_pdf_") as tmpdir:
        logo_filename = await prepare_logo(tmpdir, ASSETS_DIR, escola_preset, logo_file)
        tca_tex = render_tca_tex(
            escola_nome=escola_nome,
            logo_filename=logo_filename,
            professor_nome=professor_nome,
            disciplina=disciplina,
            ano_serie=ano_serie,
            turmas_str=turmas_str,
            bimestre=bimestre,
            periodo_tipo=periodo_tipo,
            tema_resumido=tema_resumido or disciplina,
            instrucoes_atividade=instrucoes_atividade,
            paginas_trabalho=paginas,
            questoes=questoes,
        )
        gab_tex = render_gabarito_tca_tex(
            disciplina=disciplina,
            ano_serie=ano_serie,
            tema_resumido=tema_resumido or disciplina,
            questoes=questoes,
        )

        files_to_write = {
            "TCA_Roteiro_e_Exercicios.tex": tca_tex,
            "Gabarito_TCA.tex": gab_tex,
        }
        pdfs_to_build = ["TCA_Roteiro_e_Exercicios.tex", "Gabarito_TCA.tex"]
        for fname, content in files_to_write.items():
            with open(os.path.join(tmpdir, fname), "w", encoding="utf-8") as f:
                f.write(content)

        try:
            for tex_name in pdfs_to_build:
                run_pdflatex(tmpdir, tex_name)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        output_files = []
        for tex_name in pdfs_to_build:
            pdf_name = tex_name.replace(".tex", ".pdf")
            with open(os.path.join(tmpdir, pdf_name), "rb") as pf:
                output_files.append({
                    "filename": pdf_name,
                    "mime": "application/pdf",
                    "b64": base64.b64encode(pf.read()).decode("ascii"),
                })
        if incluir_latex:
            for tex_name in files_to_write:
                with open(os.path.join(tmpdir, tex_name), "rb") as tf:
                    output_files.append({
                        "filename": tex_name,
                        "mime": "text/plain;charset=utf-8",
                        "b64": base64.b64encode(tf.read()).decode("ascii"),
                    })
        return JSONResponse({"files": output_files})
