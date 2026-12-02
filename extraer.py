#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extrae texto de documentos adjuntos SIN API, por capas y con el menor costo:

  1. PDF con texto    -> pypdf               (gratis, instantáneo)
  2. PDF escaneado    -> Tesseract por página (OCR local, solo si no hay texto)
  3. DOCX             -> lee el XML del .docx (es un ZIP; sin dependencias)
  4. Imagen (jpg/png) -> Tesseract CLI        (OCR local, idioma spa+eng)
  5. Texto plano      -> lectura directa

Cada función degrada con elegancia: si falta una herramienta, devuelve un aviso
en vez de romper, diciendo qué instalar.

Requisitos ya presentes en esta Mac:
  - pypdf (instalado)
  - tesseract binario con idiomas spa+eng (instalado por Homebrew)
Opcionales para más cobertura:
  - pdf a imagen necesita 'pdftoppm' (del paquete poppler) para OCR de PDF escaneado.

Uso:
    python3 extraer.py ruta/al/documento.pdf
    from extraer import extraer_texto; texto = extraer_texto("archivo.pdf")
"""
import subprocess
import sys
import zipfile
import re
import tempfile
import shutil
from pathlib import Path


def _tiene(cmd):
    return shutil.which(cmd) is not None


# ---------- PDF ----------
def _pdf_texto_nativo(ruta):
    try:
        from pypdf import PdfReader
    except ImportError:
        return None, "Instalá pypdf: pip3 install pypdf"
    try:
        reader = PdfReader(str(ruta))
        partes = [(p.extract_text() or "") for p in reader.pages]
        texto = "\n".join(partes).strip()
        return texto, None
    except Exception as e:
        return None, f"Error leyendo PDF: {e}"


def _pdf_ocr(ruta):
    """OCR de un PDF escaneado: lo convierte a imágenes y pasa Tesseract."""
    if not _tiene("tesseract"):
        return "", "Falta tesseract (brew install tesseract tesseract-lang)."
    if not _tiene("pdftoppm"):
        return "", "PDF sin texto: para OCR instalá poppler (brew install poppler)."
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "pag"
        subprocess.run(["pdftoppm", "-r", "200", "-png", str(ruta), str(base)],
                       check=False, capture_output=True)
        textos = []
        for img in sorted(Path(tmp).glob("pag*.png")):
            textos.append(_ocr_imagen(img))
        return "\n".join(textos).strip(), None


def extraer_pdf(ruta):
    texto, err = _pdf_texto_nativo(ruta)
    if texto:
        return texto, "pdf-texto"
    # Si no hubo texto, probablemente es escaneado -> OCR
    ocr, err2 = _pdf_ocr(ruta)
    if ocr:
        return ocr, "pdf-ocr"
    return "", f"pdf-sin-texto ({err or err2})"


# ---------- DOCX (sin python-docx: es un ZIP con XML) ----------
def extraer_docx(ruta):
    try:
        with zipfile.ZipFile(ruta) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
    except Exception as e:
        return "", f"docx-error ({e})"
    # <w:t> contiene el texto; </w:p> marca fin de párrafo
    xml = re.sub(r"</w:p>", "\n", xml)
    textos = re.findall(r"<w:t[^>]*>(.*?)</w:t>", xml, re.S)
    import html as _h
    texto = "\n".join(_h.unescape(t) for t in textos)
    texto = re.sub(r"\n{3,}", "\n\n", texto).strip()
    return texto, "docx"


# ---------- Imagen ----------
def _ocr_imagen(ruta):
    if not _tiene("tesseract"):
        return ""
    try:
        r = subprocess.run(
            ["tesseract", str(ruta), "stdout", "-l", "spa+eng"],
            check=False, capture_output=True, text=True)
        return r.stdout.strip()
    except Exception:
        return ""


def extraer_imagen(ruta):
    if not _tiene("tesseract"):
        return "", "Falta tesseract (brew install tesseract tesseract-lang)."
    texto = _ocr_imagen(ruta)
    return texto, ("imagen-ocr" if texto else "imagen-sin-texto")


# ---------- despachador ----------
def extraer_texto(ruta):
    """Devuelve (texto, metodo). metodo indica cómo se extrajo o el problema."""
    ruta = Path(ruta)
    if not ruta.exists():
        return "", "no-existe"
    ext = ruta.suffix.lower()
    if ext == ".pdf":
        return extraer_pdf(ruta)
    if ext in (".docx",):
        return extraer_docx(ruta)
    if ext in (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"):
        return extraer_imagen(ruta)
    if ext in (".txt", ".csv"):
        return ruta.read_text(encoding="utf-8", errors="replace").strip(), "texto"
    if ext == ".doc":
        return "", "doc-antiguo (convertir a .docx o pedir texto)"
    return "", f"formato-no-soportado ({ext})"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 extraer.py <documento>")
        print("Herramientas detectadas:")
        for c in ("tesseract", "pdftoppm"):
            print(f"  {c}: {'sí' if _tiene(c) else 'NO'}")
        try:
            import pypdf  # noqa
            print("  pypdf: sí")
        except ImportError:
            print("  pypdf: NO")
        sys.exit(0)
    texto, metodo = extraer_texto(sys.argv[1])
    print(f"=== método: {metodo} ===")
    print(texto[:2000] if texto else "(sin texto)")
