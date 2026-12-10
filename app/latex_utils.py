# -*- coding: utf-8 -*-
import os
import re
import shutil
import subprocess
from typing import Optional
from fastapi import UploadFile

PRESET_SCHOOLS = {
    "HELO": {
        "nome": "EMEF Profª Heloisa de Castro Encarnação Pinto Barboza",
        "logo": "HELO.png",
    },
    "FPS": {
        "nome": "EMEF Prof. Francisco de Paula Santos",
        "logo": "FPS.png",
    },
    "JOAQUIM": {
        "nome": "EMEF Prof. Joaquim de Campos",
        "logo": "JOAQUIM.png",
    },
    "ANA": {
        "nome": "EMEIEF Profª Ana de Barros Sernigói",
        "logo": "ANA.png",
    },
}


def run_pdflatex(workdir: str, tex_filename: str) -> int:
    """Compila o .tex duas vezes com decodificação UTF-8 segura e retorna o número de páginas gerado."""
    num_pages = 1
    for _ in range(2):
        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_filename],
            cwd=workdir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
        )
        if proc.returncode != 0:
            tail = "\n".join(proc.stdout.splitlines()[-25:])
            raise RuntimeError(f"Falha ao compilar {tex_filename}:\n{tail}")
        m = re.search(r"Output written on .*?\((\d+)\s+page", proc.stdout)
        if m:
            num_pages = int(m.group(1))
    return num_pages


async def prepare_logo(
    tmpdir: str,
    assets_dir: str,
    escola_preset: str,
    logo_file: Optional[UploadFile],
    default_name: str = "LOGO_AUSENTE.png",
) -> str:
    if logo_file is not None and logo_file.filename:
        ext = os.path.splitext(logo_file.filename)[1].lower() or ".png"
        logo_filename = f"logo_custom{ext}"
        with open(os.path.join(tmpdir, logo_filename), "wb") as lf:
            lf.write(await logo_file.read())
        return logo_filename
    if escola_preset in PRESET_SCHOOLS:
        preset_logo = PRESET_SCHOOLS[escola_preset]["logo"]
        src_logo = os.path.join(assets_dir, preset_logo)
        if os.path.isfile(src_logo):
            shutil.copy2(src_logo, os.path.join(tmpdir, preset_logo))
            return preset_logo
    return default_name
