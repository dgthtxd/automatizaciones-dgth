"""
utils.py
Funciones auxiliares de limpieza y normalización de texto y fechas.
"""

import re
import sys
import time
import unicodedata
from datetime import datetime


def limpiar(valor):
    """Retorna cadena vacía si el valor es 'null' (case-insensitive), de lo contrario strip."""
    return "" if str(valor).strip().lower() == "null" else str(valor).strip()


def normalizar_texto(valor):
    """Elimina acentos, convierte a mayúsculas y normaliza espacios."""
    valor = limpiar(valor)
    valor = unicodedata.normalize("NFD", valor)
    valor = "".join(c for c in valor if unicodedata.category(c) != "Mn")
    valor = " ".join(valor.upper().split())
    return valor


def normalizar_fecha(fecha):
    """Convierte una fecha a formato DD/MM/YYYY, aceptando varios formatos de entrada."""
    fecha_limpia = limpiar(fecha)
    if not fecha_limpia:
        return ""
    if re.match(r'^\d{2}/\d{2}/\d{4}$', fecha_limpia):
        return fecha_limpia
    try:
        for fmt in ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d', '%Y/%m/%d']:
            try:
                fecha_obj = time.strptime(fecha_limpia, fmt)
                return time.strftime('%d/%m/%Y', fecha_obj)
            except ValueError:
                continue
        numeros = re.findall(r'\d+', fecha_limpia)
        if len(numeros) == 3:
            if len(numeros[0]) == 4:
                year, month, day = numeros
            else:
                day, month, year = numeros
            return f"{int(day):02d}/{int(month):02d}/{int(year)}"
        return fecha_limpia
    except Exception as e:
        print(f"[WARN] No se pudo normalizar fecha: {fecha_limpia}. Error: {e}", file=sys.stderr)
        return fecha_limpia


def normalizar_fecha_peoplesoft_us(fecha):
    """Convierte una fecha al formato MM/DD/YYYY que usa PeopleSoft."""
    fecha_limpia = limpiar(fecha)
    if not fecha_limpia:
        return ""
    formatos = [
        "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d",
        "%Y/%m/%d", "%m/%d/%Y", "%m-%d-%Y",
    ]
    for fmt in formatos:
        try:
            fecha_obj = datetime.strptime(fecha_limpia, fmt)
            return fecha_obj.strftime("%m/%d/%Y")
        except ValueError:
            continue
    print(
        f"[WARN] No se pudo convertir fecha a formato PeopleSoft US: {fecha_limpia}",
        file=sys.stderr
    )
    return fecha_limpia


def fecha_inscripcion_es_valida(fecha):
    """Verifica que la fecha de inscripción tenga un formato válido y no sea un placeholder."""
    fecha_limpia = limpiar(fecha)
    if not fecha_limpia:
        return False
    invalidos = ["/", "//", "///", "-", "--", "---", "--/--/----", "00/00/0000", "0/0/0000"]
    if fecha_limpia in invalidos:
        return False
    if not re.search(r"\d", fecha_limpia):
        return False
    return bool(
        re.match(r"^\d{1,2}[/-]\d{1,2}[/-]\d{4}$", fecha_limpia) or
        re.match(r"^\d{4}[/-]\d{1,2}[/-]\d{1,2}$", fecha_limpia)
    )


def obtener_anio_fecha(fecha):
    """Extrae el año (YYYY) de una cadena de fecha. Retorna None si no encuentra."""
    fecha_limpia = limpiar(fecha)
    if not fecha_limpia:
        return None
    match = re.search(r"(19|20)\d{2}", fecha_limpia)
    return int(match.group(0)) if match else None
