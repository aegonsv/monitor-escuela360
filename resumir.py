#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Resumidor BARATO de textos de mensajes/documentos escolares, sin IA.

Estrategia por capas (de gratis a con costo):
  1. Texto corto (<= N frases): se devuelve tal cual, limpio.
  2. Texto largo: se extraen las frases más relevantes por reglas:
       - frases con fecha / hora / plazo
       - frases con verbo de acción (traer, entregar, llevar, pagar, recortar...)
       - frases con materiales / cantidades / dinero
     Se arma un resumen de hasta 4 viñetas.
  3. Gancho opcional para IA (resumir_con_ia) si algún día se quiere afinar
     textos muy largos; por defecto NO se usa, para no gastar.

No requiere ninguna librería externa.
"""
import re

MAX_FRASES_CORTO = 4
MAX_VINETAS = 4
# Si el texto completo es breve (pocos caracteres), se conserva entero
MAX_CHARS_CORTO = 320

VERBOS_ACCION = [
    "traer", "traigan", "llevar", "lleven", "entregar", "entreguen", "enviar",
    "envíen", "envien", "mandar", "manden", "pagar", "cancelar", "recortar",
    "pegar", "dibujar", "colorear", "completar", "realizar", "presentar",
    "asistir", "confirmar", "firmar", "repasar", "estudiar", "comprar",
    "forrar", "etiquetar", "practicar", "leer", "escribir",
]
PISTAS_FECHA = [
    r"\b\d{1,2}\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
    r"septiembre|setiembre|octubre|noviembre|diciembre)\b",
    r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b",
    r"\b(lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)\b",
    r"\b\d{1,2}:\d{2}\b",
    r"\b(hoy|mañana|manana|próximo|proximo|esta semana|fecha límite|fecha limite|plazo)\b",
]
PISTAS_MATERIAL = [
    r"\b(material|materiales|tijera|pega|pegamento|cartulina|hoja|hojas|"
    r"colores|crayones|lápiz|lapiz|cuaderno|libro|camiseta|camisa|uniforme|"
    r"botella|agua|refrigerio|dinero|cuota|\$\s?\d+|\d+\s?dólares|dolares)\b",
]

RE_FECHA = re.compile("|".join(PISTAS_FECHA), re.I)
RE_MATERIAL = re.compile("|".join(PISTAS_MATERIAL), re.I)
RE_ACCION = re.compile(r"\b(" + "|".join(VERBOS_ACCION) + r")\b", re.I)


def _frases(texto):
    # Normaliza espacios y parte en frases por puntuación o saltos de línea
    texto = re.sub(r"\s+", " ", texto.replace("\n", ". ")).strip()
    partes = re.split(r"(?<=[\.\!\?;:])\s+", texto)
    return [p.strip(" .-·•\t") for p in partes if len(p.strip()) > 8]


def _puntua(frase):
    pts = 0
    if RE_FECHA.search(frase):
        pts += 3
    if RE_ACCION.search(frase):
        pts += 2
    if RE_MATERIAL.search(frase):
        pts += 2
    # Penaliza saludos y despedidas
    if re.search(r"\b(saludos|cordialmente|atentamente|buenos días|buenas tardes|"
                 r"estimados|queridos|gracias de antemano)\b", frase, re.I):
        pts -= 2
    return pts


def resumir(texto, titulo=""):
    """Devuelve (lista_de_vinetas, metodo)."""
    texto = (texto or "").strip()
    if not texto:
        return [], "vacio"

    frases = _frases(texto)
    if not frases:
        return [], "sin-frases"

    # Texto corto (pocas frases o pocos caracteres): devolver tal cual
    if len(frases) <= MAX_FRASES_CORTO or len(texto) <= MAX_CHARS_CORTO:
        return frases[:MAX_VINETAS + 1], "corto-literal"

    # Texto largo: puntuar y elegir las mejores, conservando el orden original
    puntuadas = [(i, f, _puntua(f)) for i, f in enumerate(frases)]
    relevantes = [t for t in puntuadas if t[2] > 0]
    if not relevantes:
        # Nada destacó: usar las primeras frases como resumen
        elegidas = frases[:MAX_VINETAS]
        return elegidas, "primeras-frases"
    relevantes.sort(key=lambda t: t[2], reverse=True)
    top = relevantes[:MAX_VINETAS]
    top.sort(key=lambda t: t[0])  # reordenar como aparecen
    return [t[1] for t in top], "reglas"


# Gancho para IA — desactivado por defecto (no gasta).
def resumir_con_ia(texto, titulo=""):
    """
    Placeholder. Si en el futuro se quiere resumir con IA textos muy largos,
    aquí iría la llamada. Por ahora NO se usa para mantener el costo en cero.
    """
    raise NotImplementedError("Resumen con IA desactivado por decisión de costo.")


if __name__ == "__main__":
    demo = (
        "Estimados padres de familia, buenos días. "
        "Les recordamos que el próximo viernes 5 de diciembre los niños deben "
        "traer una hoja blanca tamaño carta y colores para la actividad de arte. "
        "Además, la cuota de $3 para el refrigerio se recibe hasta el jueves. "
        "La actividad será de 8:00 a 11:00 am en el aula. "
        "Agradecemos su colaboración. Saludos cordiales."
    )
    vinetas, metodo = resumir(demo, "Materiales para arte")
    print(f"método: {metodo}")
    for v in vinetas:
        print("  •", v)
