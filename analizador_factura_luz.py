#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analizador de Facturas Eléctricas — Ingeniero Menargues
=======================================================
Lee una factura de la luz en PDF o imagen (JPG/PNG), extrae los datos clave
(potencia contratada, consumo por periodos, precios, impuestos y total) y
genera un informe con marca de agua "ingenieromenargues".

Todo el procesamiento es LOCAL: ningún dato sale de tu ordenador.

Uso:
    python analizador_factura_luz.py factura.pdf
    python analizador_factura_luz factura.jpg
    python analizador_factura_luz.py --calc 2000 3 --precio 0.1542
    python analizador_factura_luz.py --demo        (prueba con la factura incluida)

Dependencias: pip install -r requirements.txt
Para imágenes (OCR) además hace falta Tesseract instalado en el sistema:
  - Windows: https://github.com/UB-Mannheim/tesseract/wiki (marcar "Spanish")
  - Linux:   sudo apt install tesseract-ocr tesseract-ocr-spa
  - macOS:   brew install tesseract tesseract-lang
"""

import argparse
import os
import re
import sys

MARCA = "ingenieromenargues"
BLOG = "ingenieromenargues.blogspot.com"
COMPANIAS = ["iberdrola", "endesa", "repsol", "naturgy", "unión fenosa", "union fenosa",
             "holaluz", "octopus energy", "totalenergies", "fenie", "pven", "som energia",
             "energia xxl", "lowi", "citizenre", "minerales catalana", "Iberdrola Clientes"]
PERIODO_TD = {"punta": "Punta (P1)", "llano": "Llano (P2)", "valle": "Valle (P3)"}


# ---------------------------------------------------------------- extracción
def texto_de_pdf(ruta):
    """Extrae el texto de un PDF probando pdfplumber, PyPDF2 y PyMuPDF."""
    try:
        import pdfplumber
        paginas = []
        with pdfplumber.open(ruta) as pdf:
            for pag in pdf.pages:
                paginas.append(pag.extract_text() or "")
        t = "\n".join(paginas).strip()
        if t:
            return t
    except Exception:
        pass
    try:
        import PyPDF2
        with open(ruta, "rb") as f:
            lector = PyPDF2.PdfReader(f)
            t = "\n".join((p.extract_text() or "") for p in lector.pages).strip()
            if t:
                return t
    except Exception:
        pass
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(ruta)
        t = "\n".join(p.get_text() for p in doc).strip()
        doc.close()
        if t:
            return t
    except Exception:
        pass
    return ""


def texto_de_imagen(ruta):
    """OCR con Tesseract (español si está instalado, inglés como respaldo)."""
    try:
        from PIL import Image
        import pytesseract
    except ImportError:
        return ""
    img = Image.open(ruta)
    for idioma in ("spa", "eng"):
        try:
            return pytesseract.image_to_string(img, lang=idioma)
        except Exception:
            continue
    try:
        return pytesseract.image_to_string(img)
    except Exception as e:
        print(f"  [aviso] OCR no disponible ({e}). Instala Tesseract con idioma español.")
        return ""


def extraer_texto(ruta):
    ext = os.path.splitext(ruta)[1].lower()
    if ext == ".pdf":
        return texto_de_pdf(ruta), "pdf"
    if ext in (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"):
        return texto_de_imagen(ruta), "imagen"
    return "", "desconocido"


# ---------------------------------------------------------------- parseo
def _num(s):
    """Convierte '1.234,56' o '1234.56' a float."""
    s = s.strip().replace(" ", "")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def parsear(texto):
    d = {"compania": None, "cups": None, "fecha": None, "potencias": {}, "kwh": {},
         "kwh_total": None, "precio_kwh": None, "precio_kw_dia": None,
         "alquiler": None, "iee": None, "iva": None, "total": None}
    tl = texto.lower()

    for c in COMPANIAS:
        if c.lower() in tl:
            d["compania"] = c.title()
            break

    m = re.search(r"(?i)CUPS\s*[:\-]?\s*([A-Z0-9]{16,22})", texto)
    if not m:
        m = re.search(r"\b(ES[0-9A-Z]{14,20}[A-Z]{0,2})\b", texto)
    if m:
        d["cups"] = m.group(1)

    fechas = re.findall(r"\b(\d{2}/\d{2}/\d{4})\b", texto)
    if len(fechas) >= 2:
        d["fecha"] = f"{fechas[0]} a {fechas[1]}"

    # potencia contratada P1/P2 (excluye coincidencias de "kWh")
    for m in re.finditer(r"(?i)P([12])\b[^0-9]{0,50}?(\d{1,2}[.,]\d{3}|\d{1,2})\s*kW(?!\s*h)", texto):
        d["potencias"][f"P{m.group(1)}"] = _num(m.group(2))
    if not d["potencias"]:
        for m in re.finditer(r"(?i)potencia\s+contratada[^0-9]{0,50}?(\d{1,2}[.,]\d{3})\s*kW(?!\s*h)", texto):
            d["potencias"]["P1"] = _num(m.group(1))

    # kWh por periodo y total
    for m in re.finditer(r"(?i)(punta|llano|valle)\b[^0-9]{0,60}?([\d.,]{1,10})\s*kWh", texto):
        v = _num(m.group(2))
        if v is not None:
            d["kwh"][PERIODO_TD[m.group(1).lower()]] = v
    for m in re.finditer(r"(?i)P([123456])\b[^0-9]{0,40}?([\d.,]{1,10})\s*kWh", texto):
        v = _num(m.group(2))
        if v is not None:
            d["kwh"][f"P{m.group(1)}"] = v
    m = re.search(r"(?i)(?:consumo\s+total|total\s+consumo|consumo\s+del\s+periodo|total\s+kWh)"
                  r"[^0-9]{0,40}?([\d.,]{1,10})\s*kWh", texto)
    if m:
        d["kwh_total"] = _num(m.group(1))
    if d["kwh_total"] is None and d["kwh"]:
        d["kwh_total"] = round(sum(d["kwh"].values()), 2)

    # precios
    precios = re.findall(r"(\d+[.,]\d{3,6})\s*(?:€|EUR|euros)?\s*/?\s*kWh", texto, re.I)
    if precios:
        d["precio_kwh"] = _num(precios[0])
    precios_kw = re.findall(r"(\d+[.,]\d{3,6})\s*(?:€|EUR|euros)?\s*/?\s*kW\s*/?\s*d[ií]a", texto, re.I)
    if precios_kw:
        d["precio_kw_dia"] = _num(precios_kw[0])

    m = re.search(r"(?i)alquiler[^€\n]{0,60}?contador[^€\n]{0,60}?(\d+[.,]\d+)\s*€", texto)
    if not m:
        m = re.search(r"(?i)alquiler\s+de[l]?s?\s+contador[^\d€\n]{0,60}?(\d+[.,]\d+)", texto)
    if m:
        d["alquiler"] = _num(m.group(1))

    m = re.search(r"(?i)(?:impuesto\s+el[eé]ctrico|IEE)\D{0,80}?(\d{1,2}[.,]\d{1,6}|\d{1,2})\s*%", texto)
    if m:
        d["iee"] = _num(m.group(1))
    m = re.search(r"(?i)IVA\D{0,60}?(\d{1,2}(?:[.,]\d+)?)\s*%", texto)
    if m:
        d["iva"] = _num(m.group(1))

    m = re.search(r"(?i)total\s+(?:a\s+pagar|factura|importe)[^\d€\n]{0,40}?(\d{1,5}[.,]\d{2})\s*€", texto)
    if not m:
        m = re.search(r"(?i)importe\s+total[^\d€\n]{0,40}?(\d{1,5}[.,]\d{2})\s*€", texto)
    if m:
        d["total"] = _num(m.group(1))
    return d


# ---------------------------------------------------------------- informe PNG
_FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]


def _fuente(tam, bold=False):
    from PIL import ImageFont
    pref = [p for p in _FUENTES if ("Bold" in p or "bd" in p.lower()) == bold]
    for ruta in pref + _FUENTES:
        try:
            return ImageFont.truetype(ruta, tam)
        except Exception:
            continue
    return ImageFont.load_default()


def marca_de_agua(img, texto=MARCA):
    """Devuelve la imagen RGBA con la marca de agua diagonal repetida."""
    from PIL import Image, ImageDraw
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(capa)
    f = _fuente(max(18, img.size[0] // 30))
    paso_x, paso_y = img.size[0] // 2 + 60, img.size[1] // 5 + 20
    for fila in range(-1, img.size[1] // paso_y + 2):
        for col in range(-1, img.size[0] // paso_x + 2):
            dr.text((col * paso_x, fila * paso_y), texto, font=f, fill=(90, 110, 125, 46))
    capa = capa.rotate(30, expand=False, resample=Image.BICUBIC)
    base = img.convert("RGBA")
    return Image.alpha_composite(base, capa)


def informe_png(d, ruta_salida, precio_calc):
    """Genera la imagen-resumen del análisis con la marca de agua."""
    from PIL import Image, ImageDraw

    W, H = 1000, 1240
    img = Image.new("RGB", (W, H), "#ffffff")
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, W, 110], fill="#005691")
    dr.rectangle([0, 110, W, 122], fill="#00b4d8")
    dr.text((30, 22), "Informe de factura eléctrica", font=_fuente(40, True), fill="#ffffff")
    dr.text((30, 72), f"Analizador de Facturas — {BLOG}", font=_fuente(20), fill="#dceffb")

    y = 150
    dr.text((30, y), "DATOS DETECTADOS", font=_fuente(26, True), fill="#003d6b"); y += 46
    filas = [
        ("Comercializadora", d["compania"] or "No detectada"),
        ("CUPS", d["cups"] or "No detectado"),
        ("Periodo facturado", d["fecha"] or "No detectado"),
        ("Potencia contratada", ", ".join(f"{k}: {v:.3f} kW".replace(".", ",")
                                          for k, v in sorted(d["potencias"].items())) or "No detectada"),
        ("Consumo por periodos", "  |  ".join(f"{k}: {v:g} kWh".replace(".", ",")
                                              for k, v in d["kwh"].items()) or "No detectado"),
        ("Consumo total", (f"{d['kwh_total']:g} kWh".replace(".", ",") if d["kwh_total"] is not None else "No detectado")),
        ("Precio energía", (f"{d['precio_kwh']:.6f} €/kWh".replace(".", ",") if d["precio_kwh"] else "No detectado")),
        ("Precio potencia", (f"{d['precio_kw_dia']:.6f} €/kW/día".replace(".", ",") if d["precio_kw_dia"] else "No detectado")),
        ("Alquiler contador", (f"{d['alquiler']:.2f} €".replace(".", ",") if d["alquiler"] else "No detectado")),
        ("Impuesto eléctrico (IEE)", (f"{d['iee']:g} %".replace(".", ",") if d["iee"] else "No detectado")),
        ("IVA", (f"{d['iva']:g} %".replace(".", ",") if d["iva"] else "No detectado")),
        ("Total de la factura", (f"{d['total']:.2f} €".replace(".", ",") if d["total"] else "No detectado")),
    ]
    for campo, valor in filas:
        dr.text((30, y), campo + ":", font=_fuente(20, True), fill="#2c2c2a")
        dr.text((330, y), valor, font=_fuente(20), fill="#005691")
        y += 34

    precio = d["precio_kwh"] or precio_calc
    y += 24
    dr.line([30, y, W - 30, y], fill="#00b4d8", width=2); y += 22
    dr.text((30, y), "COSTE DE UN APARATO (kWh × precio)", font=_fuente(26, True), fill="#003d6b"); y += 46
    dr.text((30, y), f"Precio usado: {precio:.6f} €/kWh".replace(".", ","), font=_fuente(20), fill="#2c2c2a"); y += 40
    dr.text((30, y), "Aparato de 1000 W", font=_fuente(20, True), fill="#2c2c2a"); y += 34
    for h in (1, 3, 5):
        kwh = 1000 * h / 1000
        dr.text((50, y), f"  {h} hora(s):  {kwh:g} kWh  =  {kwh * precio:.2f} €".replace(".", ","),
                font=_fuente(20), fill="#2c2c2a")
        y += 34
    y += 14
    dr.text((30, y), "Fórmula: kWh = (vatios × horas) ÷ 1000 · Coste = kWh × precio (€/kWh)",
            font=_fuente(18), fill="#5a6b75")

    dr.rectangle([0, H - 60, W, H], fill="#f0f9fb")
    dr.text((30, H - 44), f"Generado localmente con la herramienta de {MARCA.upper()} — sin envío de datos",
            font=_fuente(18), fill="#003d6b")

    img = marca_de_agua(img).convert("RGB")
    img.save(ruta_salida, quality=92)
    return ruta_salida


def copia_con_marca(ruta_entrada, ruta_salida):
    """Guarda una copia con marca de agua de la imagen o de la 1ª página del PDF."""
    from PIL import Image
    ext = os.path.splitext(ruta_entrada)[1].lower()
    try:
        if ext == ".pdf":
            import fitz
            doc = fitz.open(ruta_entrada)
            pix = doc[0].get_pixmap(dpi=150)
            pix.save(ruta_salida)
            doc.close()
            img = Image.open(ruta_salida)
        else:
            img = Image.open(ruta_entrada).convert("RGB")
        marca_de_agua(img).convert("RGB").save(ruta_salida, quality=90)
        return ruta_salida
    except Exception as e:
        print(f"  [aviso] No se pudo crear la copia con marca de agua: {e}")
        return None


# ---------------------------------------------------------------- consola
def imprimir_resumen(d, precio_calc):
    print("=" * 62)
    print(f"  ANALIZADOR DE FACTURAS ELÉCTRICAS — {MARCA}")
    print(f"  {BLOG}")
    print("=" * 62)
    filas = [
        ("Comercializadora", d["compania"]),
        ("CUPS", d["cups"]),
        ("Periodo facturado", d["fecha"]),
        ("Potencia contratada", ", ".join(f"{k}: {v:g} kW" for k, v in sorted(d["potencias"].items())) or None),
        ("Consumo por periodos", "  |  ".join(f"{k}: {v:g} kWh" for k, v in d["kwh"].items()) or None),
        ("Consumo total", f"{d['kwh_total']:g} kWh" if d["kwh_total"] is not None else None),
        ("Precio energía", f"{d['precio_kwh']:.6f} €/kWh" if d["precio_kwh"] else None),
        ("Precio potencia", f"{d['precio_kw_dia']:.6f} €/kW/día" if d["precio_kw_dia"] else None),
        ("Alquiler contador", f"{d['alquiler']:.2f} €" if d["alquiler"] else None),
        ("IEE", f"{d['iee']:g} %" if d["iee"] else None),
        ("IVA", f"{d['iva']:g} %" if d["iva"] else None),
        ("Total factura", f"{d['total']:.2f} €" if d["total"] else None),
    ]
    for campo, valor in filas:
        print(f"  {campo:<22}: {valor if valor else '(no detectado)'}")
    precio = d["precio_kwh"] or precio_calc
    print("-" * 62)
    print(f"  Costes de ejemplo con {precio:g} €/kWh:")
    for h in (1, 3, 5):
        kwh = 1000 * h / 1000
        print(f"    Aparato de 1000 W, {h} h  ->  {kwh:g} kWh  =  {kwh * precio:.2f} €")
    print("-" * 62)


def main():
    ap = argparse.ArgumentParser(description=f"Analizador de facturas eléctricas de {MARCA}")
    ap.add_argument("factura", nargs="?", help="ruta de la factura (PDF o JPG/PNG)")
    ap.add_argument("--precio", type=float, default=0.15, help="precio €/kWh si la factura no lo trae (def. 0.15)")
    ap.add_argument("--calc", nargs=2, type=float, metavar=("VATIOS", "HORAS"),
                    help="calcula el coste de un aparato sin analizar factura")
    ap.add_argument("--sin-imagen", action="store_true", help="no genera el informe PNG")
    ap.add_argument("--demo", action="store_true", help="analiza la factura de ejemplo incluida")
    args = ap.parse_args()

    if args.calc:
        w, h = args.calc
        print(f"  {w:g} W × {h:g} h = {w * h / 1000:g} kWh = {(w * h / 1000) * args.precio:.2f} €"
              f"  (con {args.precio:g} €/kWh)".replace(".", ","))
        return

    ruta = args.factura
    if args.demo:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ejemplos", "factura_ejemplo_1.pdf")
        if not os.path.exists(ruta):
            print("  [demo] No se encontró la factura de ejemplo; usa --factura propia.")
            return

    if not ruta:
        ap.print_help()
        return
    if not os.path.exists(ruta):
        print(f"  No existe el archivo: {ruta}")
        return

    print(f"\n  Analizando: {os.path.basename(ruta)}")
    texto, tipo = extraer_texto(ruta)
    if not texto.strip():
        print("  [error] No se pudo extraer texto. En imágenes, instala Tesseract (ver README).")
        return
    d = parsear(texto)
    imprimir_resumen(d, args.precio)

    if not args.sin_imagen:
        base = os.path.splitext(os.path.basename(ruta))[0]
        carpeta = os.path.dirname(os.path.abspath(ruta))
        informe = os.path.join(carpeta, f"informe_{base}_{MARCA}.png")
        informe_png(d, informe, args.precio)
        print(f"  Informe guardado: {informe}")
        copia = os.path.join(carpeta, f"{base}_marca_agua_{MARCA}.png")
        if copia_con_marca(ruta, copia):
            print(f"  Copia con marca de agua: {copia}")
    print()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    main()
