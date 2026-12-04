# ⚡ Analizador de Facturas Eléctricas — Ingeniero Menargues

Herramienta **offline en Python** que lee una factura de la luz española en **PDF o imagen** y te dice qué tienes contratado y cuánto pagas: potencia contratada, consumo por periodos (punta/llano/valle), precios, impuestos y total. Genera además un **informe PNG con la marca de agua `ingenieromenargues`** y una copia de tu factura con la marca, por si la quieres compartir.

> 📖Tutorial completo del cálculo en el blog: **[ingenieromenargues.blogspot.com](https://ingenieromenargues.blogspot.com)** — serie "consumo eléctrico": ley de Ohm, kWh en la factura y facturas de Iberdrola, Endesa y Repsol explicadas.

---

## ✨ Qué hace

| Función | Detalle |
|---|---|
| 📄 Lee PDF | Extracción de texto directa (pdfplumber → PyPDF2 → PyMuPDF) |
| 🖼️ Lee JPG/PNG | OCR con Tesseract (español si está instalado, inglés como respaldo) |
| 🔍 Extrae | Comercializadora, CUPS, periodo, potencias P1/P2, kWh por periodo, €/kWh, €/kW/día, alquiler contador, IEE, IVA, total |
| 🧮 Calcula | Coste de un aparato: `kWh = (vatios × horas) ÷ 1000` y coste a 1, 3 y 5 h |
| 🖼️ Informe PNG | Resumen del análisis **con marca de agua** |
| 🔏 Marca de agua | Copia de tu factura con `ingenieromenargues` estampado |
| 🔒 Privacidad | **100 % local**: nada se sube a internet |

## 🚀 Instalación

```bash
pip install -r requirements.txt
```

Para facturas en **imagen** (JPG/PNG) hace falta además el motor OCR Tesseract:

- **Windows**: descarga el instalador de [UB-Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) y marca el idioma **Spanish** en componentes.
- **Linux (Debian/Ubuntu)**: `sudo apt install tesseract-ocr tesseract-ocr-spa`
- **macOS**: `brew install tesseract tesseract-lang`

Los **PDF** funcionan sin Tesseract.

## 🧪 Uso

```bash
# Analizar una factura (PDF o imagen)
python analizador_factura_luz.py factura.pdf
python analizador_factura_luz.py factura.jpg

# Probar sin nada propio (factura ficticia incluida en ejemplos/)
python analizador_factura_luz.py --demo

# Calcular un aparato sin factura: --calc VATIOS HORAS [--precio X]
python analizador_factura_luz.py --calc 2000 3 --precio 0.1542
# -> 2000 W × 3 h = 6 kWh = 0,92 €

# Sin generar el informe PNG
python analizador_factura_luz.py factura.pdf --sin-imagen
```

En cada análisis se guardan junto a la factura:

- `informe_<factura>_ingenieromenargues.png` — el informe con marca de agua.
- `<factura>_marca_agua_ingenieromenargues.png` — tu factura (o su 1ª página) con la marca.

## 📁 Facturas de ejemplo (ficticias)

En `ejemplos/` hay tres facturas **inventadas** para probar la herramienta sin datos reales:

| Archivo | Tipo | Comercializadora simulada |
|---|---|---|
| `factura_ejemplo_1.pdf` | PDF | Genérica |
| `factura_ejemplo_2.pdf` | PDF | Endesa |
| `factura_ejemplo_3.jpg` | JPG (OCR) | Iberdrola |

También está `informe_factura_ejemplo_3_*.png` como muestra del informe y de la marca de agua. Puedes regenerarlos con `python crear_facturas_ejemplo.py`.

## ⚠️ Límites y avisos

- Las facturas reales varían de maqueta según compañía y plan: la herramienta busca los **conceptos regulados** (término de energía, potencia contratada, IEE, IVA…), pero puede que en tu recibo algún campo no se detecte. Todo lo no detectado se marca claramente para introducirlo a mano.
- En imágenes, la calidad del OCR depende de la resolución: mejor foto/PDF nítido y horizontal.
- Los porcentajes mostrados (IEE 5,1126 %, IVA 21 %) son los generales desde junio de 2026; el porcentaje válido es el que aparece impreso en TU factura.
- Esto no es asesoramiento fiscal ni económico: es una herramienta educativa del blog Ingeniero Menargues.

## 🐛 Publicarlo en tu GitHub (paso a paso)

1. Crea la cuenta (si no la tienes) y pulsa **New repository**: nombre `analizador-factura-luz`, público, sin README inicial.
2. En tu ordenador, dentro de esta carpeta:

```bash
git init
git add .
git commit -m "Analizador de facturas eléctricas v1.0"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/analizador-factura-luz.git
git push -u origin main
```

3. En la web del repo: **Settings → nombre y descripción** (usa la del README), y en **About** pon el enlace del blog.
4. Para que sea "instalable" fácilmente, ya tienes `requirements.txt`. Si quieres, añade después un release (Releases → Draft a new release).

## 📜 Licencia

MIT — úsalo, modifícalo y compártelo manteniendo el aviso de autoría. © Carlos — Ingeniero Menargues.
