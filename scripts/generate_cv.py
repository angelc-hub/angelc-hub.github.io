"""
Lee src/data/portfolio.ts mediante esbuild + Node y genera los CV (ES y EN)
directamente en public/ con diseño editorial limpio de dos columnas, línea divisoria
vertical y barras horizontales bajo títulos, competencias e idiomas (compatible ATS).
Uso desde la raíz del proyecto: python scripts/generate_cv.py
"""

import json
import subprocess
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent

PAGE_W, PAGE_H = A4
MARGIN = 14 * mm
GUTTER = 8 * mm
LEFT_W = (PAGE_W - 2 * MARGIN - GUTTER) * 0.28
RIGHT_W = (PAGE_W - 2 * MARGIN - GUTTER) * 0.72

INK = colors.HexColor("#1f2328")
BODY = colors.HexColor("#4b5563")
MUTED = colors.HexColor("#6b7280")
RULE = colors.HexColor("#d1d5db")
BAR_BG = colors.HexColor("#e5e7eb")

s_top_name = ParagraphStyle(
    "top_name",
    fontName="Helvetica-Bold",
    fontSize=18,
    leading=20,
    textColor=INK,
    spaceAfter=3,
)
s_top_role = ParagraphStyle(
    "top_role", fontName="Helvetica", fontSize=9.5, leading=12, textColor=MUTED
)
s_sec = ParagraphStyle(
    "sec",
    fontName="Helvetica-Bold",
    fontSize=10.5,
    leading=13,
    textColor=INK,
    spaceBefore=8,
    spaceAfter=2,
)
s_lab = ParagraphStyle(
    "lab",
    fontName="Helvetica-Bold",
    fontSize=7.2,
    leading=9.5,
    textColor=INK,
    spaceAfter=1,
)
s_val = ParagraphStyle(
    "val",
    fontName="Helvetica",
    fontSize=7.8,
    leading=10.2,
    textColor=BODY,
    spaceAfter=4.5,
)
s_comp = ParagraphStyle(
    "comp", fontName="Helvetica", fontSize=8, leading=10.4, textColor=BODY, spaceAfter=2
)
s_body = ParagraphStyle(
    "body",
    fontName="Helvetica",
    fontSize=8.3,
    leading=11.5,
    textColor=BODY,
    spaceAfter=4.5,
)
s_edu_title = ParagraphStyle(
    "edu_t",
    fontName="Helvetica-Bold",
    fontSize=8.8,
    leading=11.5,
    textColor=INK,
    spaceAfter=1,
)
s_edu_sub = ParagraphStyle(
    "edu_s",
    fontName="Helvetica",
    fontSize=8,
    leading=10.8,
    textColor=MUTED,
    spaceAfter=4,
)
s_stack = ParagraphStyle(
    "stack",
    fontName="Helvetica",
    fontSize=8.1,
    leading=11,
    textColor=BODY,
    spaceAfter=3,
)


def load_portfolio_json() -> dict:
    """Compila src/data/portfolio.ts con esbuild y evalúa el módulo en Node."""
    js_script = """
    import { buildSync } from 'esbuild';
    import { pathToFileURL } from 'node:url';
    import fs from 'node:fs';
    import os from 'node:os';
    import path from 'node:path';

    const outFile = path.join(os.tmpdir(), 'portfolio_cv_data.mjs');
    buildSync({
      entryPoints: ['src/data/portfolio.ts'],
      bundle: true,
      format: 'esm',
      outfile: outFile,
    });
    const mod = await import(pathToFileURL(outFile).href);
    fs.unlinkSync(outFile);
    console.log(JSON.stringify({
      profile: mod.profile,
      about: mod.about,
      techGroups: mod.techGroups,
      education: mod.education,
      softSkills: mod.softSkills,
      interests: mod.interests,
      languages: mod.languages,
    }));
    """
    res = subprocess.run(
        ["node", "--input-type=module", "-e", js_script],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Error leyendo src/data/portfolio.ts: {res.stderr}")
    return json.loads(res.stdout)


def txt(val, lang: str, fallback: str = "") -> str:
    if val is None:
        return fallback
    if isinstance(val, dict):
        return str(val.get(lang) or val.get("es") or fallback)
    return str(val)


class AccentBar(Flowable):
    """Pequeña barra horizontal oscura bajo títulos de sección."""

    def __init__(self, width: float = 22, height: float = 2.2, color=INK):
        super().__init__()
        self.width = width
        self.height = height
        self.color = color

    def draw(self):
        c = self.canv
        c.setFillColor(self.color)
        c.rect(0, 0, self.width, self.height, stroke=0, fill=1)


class LevelBar(Flowable):
    """Barra horizontal proporcional al nivel (0 a max_level), estilo referencia."""

    def __init__(
        self, level: int, max_level: int = 5, width: float = 95, height: float = 2.6
    ):
        super().__init__()
        self.ratio = max(0.0, min(level / float(max_level), 1.0))
        self.width = width
        self.height = height

    def draw(self):
        c = self.canv
        c.setFillColor(BAR_BG)
        c.rect(0, 0, self.width, self.height, stroke=0, fill=1)
        c.setFillColor(INK)
        c.rect(0, 0, self.width * self.ratio, self.height, stroke=0, fill=1)


def heading_with_bar(title_text: str, bar_width: float = 22):
    return [
        Paragraph(title_text.upper(), s_sec),
        AccentBar(width=bar_width, height=2.2, color=INK),
        Spacer(1, 5),
    ]


def build_cv(lang: str, raw: dict, out_file: Path):
    out_file.parent.mkdir(parents=True, exist_ok=True)
    is_es = lang == "es"

    prof = raw.get("profile", {})
    name_txt = txt(prof.get("name"), lang, "Jose Angel Condori Ccapa").upper()
    role_txt = txt(prof.get("role"), lang, "Backend Developer")
    loc_txt = txt(prof.get("location"), lang, "Juliaca, Perú")
    phone_txt = txt(prof.get("phone"), lang, "+51 930 911 491")
    email_txt = txt(prof.get("email"), lang, "cj_angel@outlook.com")
    gh_url = txt(prof.get("github"), lang, "https://github.com/angelc-hub")
    gh_user = txt(prof.get("githubUser"), lang, "@angelc-hub")
    summary_txt = txt(prof.get("summary"), lang, "")

    # Encabezado superior: nombre y rol a la izquierda sobre fondo limpio
    header = Table(
        [[[Paragraph(name_txt, s_top_name), Paragraph(role_txt, s_top_role)]]],
        colWidths=[PAGE_W - 2 * MARGIN],
    )
    header.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    # Columna izquierda: Datos personales, Competencias, Idiomas
    left_col = [
        *heading_with_bar("Datos personales" if is_es else "Personal details", 24),
        Paragraph("UBICACIÓN" if is_es else "LOCATION", s_lab),
        Paragraph(loc_txt, s_val),
        Paragraph("TELÉFONO" if is_es else "PHONE", s_lab),
        Paragraph(phone_txt, s_val),
        Paragraph("EMAIL", s_lab),
        Paragraph(
            f'<link href="mailto:{email_txt}" color="#4b5563">{email_txt}</link>', s_val
        ),
        Paragraph("GITHUB", s_lab),
        Paragraph(f'<link href="{gh_url}" color="#4b5563">{gh_user}</link>', s_val),
        Spacer(1, 4),
        *heading_with_bar("Competencias" if is_es else "Competencies", 24),
    ]

    for sk in raw.get("softSkills", []):
        sname = txt(sk.get("name"), lang)
        score = int(sk.get("score", 3))
        if sname:
            left_col.append(Paragraph(sname, s_comp))
            left_col.append(LevelBar(score, max_level=5, width=LEFT_W - 6, height=2.4))
            left_col.append(Spacer(1, 4.5))

    left_col += [
        Spacer(1, 4),
        *heading_with_bar("Idiomas" if is_es else "Languages", 24),
    ]
    lvl_map = {"Nativo": 5, "Native": 5, "Intermedio": 3, "Intermediate": 3}
    for lg in raw.get("languages", []):
        lname = txt(lg.get("name"), lang)
        llevel = txt(lg.get("level"), lang)
        if lname:
            left_col.append(
                Paragraph(f"{lname} · {llevel}" if llevel else lname, s_comp)
            )
            left_col.append(
                LevelBar(
                    lvl_map.get(llevel, 3), max_level=5, width=LEFT_W - 6, height=2.4
                )
            )
            left_col.append(Spacer(1, 4.5))

    # Columna derecha: Perfil profesional, Sobre mí, Formación, Stack tecnológico, Intereses
    right_col = [
        *heading_with_bar(
            "Perfil profesional" if is_es else "Professional profile", 24
        ),
        Paragraph(summary_txt, s_body),
    ]

    about_items = [txt(ap, lang) for ap in raw.get("about", []) if txt(ap, lang)]
    if about_items:
        right_col += heading_with_bar("Sobre mí" if is_es else "About me", 24)
        for ap_txt in about_items:
            right_col.append(Paragraph(ap_txt, s_body))

    edu = raw.get("education", {})
    inst_txt = txt(edu.get("institution"), lang, "Universidad Peruana Unión")
    deg_txt = txt(edu.get("degree"), lang, "Ingeniería de Sistemas")
    term_txt = txt(edu.get("term"), lang, "Décimo ciclo")
    status_txt = txt(edu.get("status"), lang, "En curso")
    focus_list = [txt(f, lang) for f in edu.get("focus", []) if txt(f, lang)]

    right_col += [
        *heading_with_bar("Formación" if is_es else "Education", 24),
        Paragraph(f"{deg_txt} — {inst_txt}", s_edu_title),
        Paragraph(f"{term_txt} ({status_txt})", s_edu_sub),
    ]
    if focus_list:
        right_col.append(
            Paragraph(
                f"<b>{'Áreas clave' if is_es else 'Key focus'}:</b> {', '.join(focus_list)}",
                s_stack,
            )
        )
        right_col.append(Spacer(1, 3))

    right_col += heading_with_bar("Stack tecnológico" if is_es else "Tech stack", 24)
    for grp in raw.get("techGroups", []):
        gtitle = txt(grp.get("title"), lang)
        items_str = []
        for it in grp.get("items", []):
            iname = txt(it.get("name"), lang)
            inote = txt(it.get("note"), lang)
            if iname:
                items_str.append(f"{iname} ({inote})" if inote else iname)
        if gtitle and items_str:
            right_col.append(
                Paragraph(f"<b>{gtitle}:</b> {', '.join(items_str)}", s_stack)
            )

    interests_list = [txt(x, lang) for x in raw.get("interests", []) if txt(x, lang)]
    if interests_list:
        right_col += [
            Spacer(1, 2),
            *heading_with_bar(
                "Intereses profesionales" if is_es else "Professional interests", 24
            ),
            Paragraph(" · ".join(interests_list), s_stack),
        ]

    body_cols = Table(
        [[left_col, right_col]],
        colWidths=[LEFT_W, RIGHT_W + GUTTER],
    )
    body_cols.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEAFTER", (0, 0), (0, -1), 0.6, RULE),
                ("LEFTPADDING", (0, 0), (0, 0), 0),
                ("RIGHTPADDING", (0, 0), (0, 0), GUTTER * 0.5),
                ("LEFTPADDING", (1, 0), (1, 0), GUTTER * 0.5 + 4),
                ("RIGHTPADDING", (1, 0), (1, 0), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )

    SimpleDocTemplate(
        str(out_file),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        title=f"CV - {name_txt}",
        author=name_txt,
        subject=role_txt,
    ).build([header, body_cols])
    print("OK", out_file)


if __name__ == "__main__":
    portfolio_data = load_portfolio_json()
    build_cv("es", portfolio_data, ROOT / "public" / "Jose_Angel_Condori_Ccapa_CV.pdf")
    build_cv(
        "en", portfolio_data, ROOT / "public" / "Jose_Angel_Condori_Ccapa_CV_EN.pdf"
    )
