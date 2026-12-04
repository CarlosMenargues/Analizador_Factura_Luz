# -*- coding: utf-8 -*-
"""Genera facturas de ejemplo (FICTICIAS) para probar el analizador:
   1 PDF estilo comercializadora genérica, 1 PDF estilo Endesa, 1 JPG estilo Iberdrola.
   Todos los importes se calculan con este script para que sean coherentes."""
import os

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ejemplos")
os.makedirs(CARPETA, exist_ok=True)


def e2(x):
    return f"{x:.2f}".replace(".", ",")


def e6(x):
    return f"{x:.6f}".replace(".", ",")


def calculos(consumo, p_kwh, p1_kw, dias, p_kw_dia, alquiler):
    energia = round(consumo * p_kwh, 2)
    potencia = round(p1_kw * dias * p_kw_dia, 2)
    subtotal = round(energia + potencia + alquiler, 2)
    iee = round(subtotal * 0.051126, 2)
    iva = round((subtotal + iee) * 0.21, 2)
    total = round(subtotal + iee + iva, 2)
    return energia, potencia, subtotal, iee, iva, total


def texto_bill(titulo, cuerpo):
    return f"""{titulo}
{cuerpo}"""


def pdf_bill(nombre, titulo, cuerpo):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    ruta = os.path.join(CARPETA, nombre)
    c = canvas.Canvas(ruta, pagesize=A4)
    ancho, alto = A4
    y = alto - 50
    for linea in texto_bill(titulo, cuerpo).split("\n"):
        c.setFont("Helvetica-Bold", 13) if linea.isupper() else c.setFont("Helvetica", 10)
        c.drawString(50, y, linea)
        y -= 18
    c.save()
    print("PDF creado:", ruta)
    return ruta


def jpg_bill(nombre, titulo, cuerpo):
    from PIL import Image, ImageDraw, ImageFont
    ruta = os.path.join(CARPETA, nombre)
    img = Image.new("RGB", (900, 1100), "#ffffff")
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, 900, 90], fill="#005691")
    f_g = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    f_m = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
    dr.text((30, 28), titulo.split(chr(10))[0], font=f_g, fill="#ffffff")
    y = 120
    for linea in (titulo.split(chr(10))[1:] + cuerpo.split(chr(10))):
        dr.text((40, y), linea, font=f_m, fill="#2c2c2a")
        y += 30
    img.save(ruta, quality=95)
    print("JPG creado:", ruta)
    return ruta


# ---------- Factura 1 (genérica, PDF) ----------
consumo, p_kwh, p1, dias, p_kw_dia, alquiler = 273.5, 0.154200, 4.6, 31, 0.096500, 0.81
energia, potencia, subtotal, iee, iva, total = calculos(consumo, p_kwh, p1, dias, p_kw_dia, alquiler)
c1 = """FACTURA DE ELECTRICIDAD    Nº 2026/0148357
Periodo de facturación: del 01/11/2026 al 01/12/2026 (31 días)
Titular: Carlos Ejemplo García
CUPS: ES0123456789012345AB

CONTRATO
Tarifa 2.0TD (mercado libre)
Potencia contratada P1: 4,600 kW
Potencia contratada P2: 3,450 kW

CONSUMO Y LECTURAS
Lectura del contador: real (contador inteligente)
Consumo Punta (P1): 96,4 kWh
Consumo Llano (P2): 82,7 kWh
Consumo Valle (P3): 94,4 kWh
Consumo total del periodo: 273,5 kWh

FACTURACIÓN
Término de energía: 273,5 kWh x 0,154200 €/kWh = 42,17 €
Término de potencia: 4,600 kW x 31 días x 0,096500 €/kW/día = 13,76 €
Alquiler del contador: 0,81 €
Subtotal antes de impuestos: 56,74 €
Impuesto eléctrico (IEE): 5,1126 % = 2,90 €
IVA: 21 % = 12,62 €
TOTAL A PAGAR: 72,16 €"""
pdf_bill("factura_ejemplo_1.pdf", "COMERCIALIZADORA EJEMPLO S.A.", c1)
print(f"  [check 1] energia={energia} potencia={potencia} subtotal={subtotal} iee={iee} iva={iva} total={total}")

# ---------- Factura 2 (Endesa-like, PDF) ----------
consumo, p_kwh, p1, dias, p_kw_dia, alquiler = 342.0, 0.161000, 5.5, 30, 0.102900, 0.81
energia, potencia, subtotal, iee, iva, total = calculos(consumo, p_kwh, p1, dias, p_kw_dia, alquiler)
c2 = f"""ENDESA ENERGIA, S.A.U.  (FACTURA FICTICIA DE PRUEBA)
Factura de suministro eléctrico   Nº 8765432
Del 05/10/2026 al 04/11/2026 (30 días)
CUPS: ES0987654321098765CD
Titular: Ana Ejemplo López

CONTRATO
Tarifa de acceso: 2.0TD
Potencia contratada P1: 5,500 kW
Potencia contratada P2: 4,125 kW

CONSUMO
Lecturas reales del contador
Consumo Punta: 118,2 kWh
Consumo Llano: 105,6 kWh
Consumo Valle: 118,2 kWh
Consumo total del periodo: 342,0 kWh

DESglose de importes
Término de energía: 342,0 kWh x 0,161000 €/kWh = {e2(consumo * p_kwh)} €
Término de potencia: 5,500 kW x 30 días x 0,102900 €/kW/día = {e2(p1 * dias * p_kw_dia)} €
Alquiler de contador: {e2(alquiler)} €
Impuesto eléctrico (IEE): 5,1126 % = {e2(round((consumo * p_kwh + p1 * dias * p_kw_dia) * 0.051126, 2))} €
IVA: 21 %
Importe total: {e2(total)} €"""
pdf_bill("factura_ejemplo_2.pdf", "ENDESA ENERGIA (FICTICIA)", c2)
print(f"  [check 2] energia={energia} potencia={potencia} subtotal={subtotal} iee={iee} iva={iva} total={total}")

# ---------- Factura 3 (Iberdrola-like, JPG) ----------
consumo, p_kwh, p1, dias, p_kw_dia, alquiler = 188.4, 0.148900, 4.6, 28, 0.099800, 0.81
energia, potencia, subtotal, iee, iva, total = calculos(consumo, p_kwh, p1, dias, p_kw_dia, alquiler)
c3 = f"""IBERDROLA CLIENTES ESPAÑA, S.A.U. (FICTICIA)
Factura nº 2026-5523019 del 03/12/2026 al 31/12/2026 (28 días)
CUPS: ES0554433322111000EF

Potencia contratada P1: 4,600 kW
Potencia contratada P2: 3,450 kW

Consumo Punta (P1): 52,6 kWh
Consumo Llano (P2): 61,2 kWh
Consumo Valle (P3): 74,6 kWh
Consumo total: 188,4 kWh

Término de energía: 188,4 kWh x 0,148900 €/kWh = {e2(consumo * p_kwh)} €
Término de potencia: 4,600 kW x 28 días x 0,099800 €/kW/día = {e2(p1 * dias * p_kw_dia)} €
Alquiler contador: {e2(alquiler)} €
Impuesto eléctrico (IEE): 5,1126 %
IVA: 21 %
Total factura: {e2(total)} €"""
jpg_bill("factura_ejemplo_3.jpg", "IBERDROLA CLIENTES (FICTICIA)\nFactura de electricidad", c3)
print(f"  [check 3] energia={energia} potencia={potencia} subtotal={subtotal} iee={iee} iva={iva} total={total}")
print("Hecho. Facturas FICTICIAS solo para pruebas.")
