from fastapi import FastAPI, Request, UploadFile, Form
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

import uvicorn
import re
import uuid
import os

# ======================================================
# Configuración principal
# ======================================================

app = FastAPI(title="Analizador de Impacto de BD")

# Archivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")

# Plantillas
templates = Jinja2Templates(directory="templates")

# ======================================================
# Helpers de parsing SQL
# ======================================================

RESERVADAS = {
    "primary", "foreign", "constraint", "references",
    "unique", "key", "index", "check", "on", "update", "delete"
}

def limpiar_sql(sql: str) -> str:
    """Elimina comentarios de línea y de bloque del SQL."""
    # /* ... */ (bloque)
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    # -- ... (línea)
    sql = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)
    return sql

def extraer_tablas(sql: str) -> set[str]:
    s = limpiar_sql(sql)
    tablas = set(re.findall(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"]?([A-Za-z_][A-Za-z0-9_]*)[`\"]?",
        s, re.IGNORECASE
    ))
    return tablas

def extraer_columnas(sql: str) -> set[tuple[str, str]]:
    s = limpiar_sql(sql)
    columnas: set[tuple[str, str]] = set()

    for tabla, bloque in re.findall(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"]?([A-Za-z_][A-Za-z0-9_]*)[`\"]?\s*\((.*?)\)",
        s, re.IGNORECASE | re.DOTALL
    ):
        for linea in bloque.splitlines():
            linea = linea.strip()
            if not linea:
                continue
            linea = re.sub(r",\s*$", "", linea)

            first = re.split(r"\s+", linea)[0].strip('`"').lower()
            if first in RESERVADAS:
                continue

            m = re.match(
                r'[`"]?([A-Za-z_][A-Za-z0-9_]*)[`"]?\s+[A-Za-z]', linea
            )
            if m:
                columnas.add((tabla, m.group(1)))

    return columnas

# ======================================================
# Rutas principales
# ======================================================

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/analizar", response_class=HTMLResponse)
async def analizar(request: Request, archivo_sql: UploadFile):
    contenido = (await archivo_sql.read()).decode("utf-8", errors="ignore")

    tablas = sorted(extraer_tablas(contenido))
    columnas = sorted(list(extraer_columnas(contenido)), key=lambda x: (x[0], x[1]))

    return templates.TemplateResponse("resultado.html", {
        "request": request,
        "archivo": archivo_sql.filename,
        "tablas": tablas,
        "columnas": columnas
    })


@app.post("/comparar", response_class=HTMLResponse)
async def comparar(request: Request, sql_actual: UploadFile, sql_modificado: UploadFile):
    contenido_actual = (await sql_actual.read()).decode("utf-8", errors="ignore")
    contenido_modificado = (await sql_modificado.read()).decode("utf-8", errors="ignore")

    tablas_actual = extraer_tablas(contenido_actual)
    tablas_modificado = extraer_tablas(contenido_modificado)

    columnas_actual = extraer_columnas(contenido_actual)
    columnas_modificado = extraer_columnas(contenido_modificado)

    tablas_nuevas = sorted(list(tablas_modificado - tablas_actual))
    tablas_eliminadas = sorted(list(tablas_actual - tablas_modificado))

    columnas_nuevas = sorted(list(columnas_modificado - columnas_actual))
    columnas_eliminadas = sorted(list(columnas_actual - columnas_modificado))

    return templates.TemplateResponse("comparacion.html", {
        "request": request,
        "archivo1": sql_actual.filename,
        "archivo2": sql_modificado.filename,
        "tablas_nuevas": tablas_nuevas,
        "tablas_eliminadas": tablas_eliminadas,
        "columnas_nuevas": columnas_nuevas,
        "columnas_eliminadas": columnas_eliminadas
    })


@app.post("/exportar_pdf")
async def exportar_pdf(
    tablas: list[str] = Form([]),
    columnas: list[str] = Form([])
):
    filename = f"reporte_{uuid.uuid4().hex}.pdf"
    filepath = os.path.join("static", filename)

    c = canvas.Canvas(filepath, pagesize=letter)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, 750, "Reporte de Análisis de Impacto")

    c.setFont("Helvetica", 12)
    c.drawString(100, 720, "Tablas detectadas:")
    y = 700
    for t in tablas:
        c.drawString(120, y, f"- {t}")
        y -= 15

    y -= 20
    c.drawString(100, y, "Columnas detectadas:")
    y -= 20
    for col in columnas:
        c.drawString(120, y, f"- {col}")
        y -= 15
        if y < 50:
            c.showPage()
            y = 750

    c.save()
    return FileResponse(filepath, media_type="application/pdf", filename=filename)


# ======================================================
# Main
# ======================================================

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
