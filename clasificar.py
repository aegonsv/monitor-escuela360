#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Clasifica cada mensaje del portal en: TAREA, PAGO, EVENTO o AVISO.

La clasificación es por palabras clave en el título (y luego, cuando se lea el
cuerpo/adjunto, podrá afinarse). Devuelve también una fecha de entrega estimada
si el título la insinúa.

Categorías:
  - tarea : requiere que el alumno/padre haga o entregue algo.
  - pago  : colegiaturas, cuotas, mensualidades.
  - evento: actividades con fecha (semana deportiva, villancico, mercadito...).
  - aviso : informativo general (circulares, recordatorios, puntualidad...).
"""
import re

REGLAS = [
    ("pago",   ["colegiatura", "cuota", "mensualidad", "pago", "colegial"]),
    ("tarea",  ["tarea", "actividad", "actividades", "my english lab", "lectoescritura",
                "vocabulario", "material", "materiales", "proyecto", "cuestionario",
                "lectura", "plan lector", "arts and crafts", "formato de evaluación",
                "formato de evaluacion", "papelitos", "papelote"]),
    ("evento", ["semana deportiva", "día deportivo", "dia deportivo", "deportivo",
                "villancico", "mercadito", "hispanidad", "campaña", "campana",
                "feria", "excursión", "excursion", "celebración", "celebracion",
                "navideño", "navideno", "juegos"]),
    ("aviso",  ["recordatorio", "circular", "información", "informacion", "importante",
                "reunión", "reunion", "puntualidad", "horario", "último", "ultimo",
                "falta", "evaluación", "evaluacion", "higiene", "camisa", "camisas",
                "proceso"]),
]

ETIQUETAS = {
    "tarea":  {"nombre": "Tarea",  "ico": "📘", "orden": 0},
    "pago":   {"nombre": "Pago",   "ico": "💳", "orden": 1},
    "evento": {"nombre": "Evento", "ico": "📅", "orden": 2},
    "aviso":  {"nombre": "Aviso",  "ico": "✉️", "orden": 3},
}


def clasificar(titulo: str) -> str:
    t = titulo.lower()
    for categoria, claves in REGLAS:
        if any(k in t for k in claves):
            return categoria
    return "aviso"


def es_accionable(categoria: str) -> bool:
    """Tareas y pagos requieren que el padre haga algo."""
    return categoria in ("tarea", "pago")


if __name__ == "__main__":
    # Prueba rápida con títulos reales
    ejemplos = [
        "Reunión primer trimestre", "Materiales para Arts and crafts",
        "Colegiaturas .", "RECORDATORIO – SEMANA DEPORTIVA 2026-2027",
        "Plan lector segundo trimestre", "Proyecto Papelitos",
        "Puntualidad del ingreso al colegio", "Vocabulario de inglés",
        "Mercadito y Juegos", "Villancico navideño", "Cuota colegial",
    ]
    for e in ejemplos:
        c = clasificar(e)
        print(f"  [{ETIQUETAS[c]['nombre']:7}] {e}")
