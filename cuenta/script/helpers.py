import re
import unicodedata
from datetime import datetime


def limpiar(valor):
    return "" if str(valor).strip().lower() == "null" else str(valor).strip()


def normalizar_texto(valor):
    valor = limpiar(valor)
    valor = unicodedata.normalize("NFD", valor)
    valor = "".join(c for c in valor if unicodedata.category(c) != "Mn")
    valor = " ".join(valor.upper().split())
    return valor


def parsear_fecha_efectiva(valor):
    """
    Convierte fecha_efectiva de formato Perú (DD/MM/YYYY)
    a formato EEUU (MM/DD/YYYY) y fuerza el día a 01.

    Ejemplos:
      12/6/2013  -> 06/01/2013   (12 de junio 2013)
      14/6/2026  -> 06/01/2026   (14 de junio 2026)
      2025-12-31 -> 12/01/2025   (ISO: 31 de diciembre 2025)
    """
    valor = limpiar(valor)

    if not valor:
        raise Exception("No se recibió fecha_efectiva en el JSON.")

    fecha = None

    # Formato Perú con barras: DD/MM/YYYY
    match = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", valor)
    if match:
        dia, mes, anio = int(match.group(1)), int(match.group(2)), int(match.group(3))
        try:
            fecha = datetime(anio, mes, dia)
        except ValueError:
            raise Exception(f"fecha_efectiva inválida: {valor}")

    # Formato ISO: YYYY-MM-DD
    if fecha is None:
        match = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", valor)
        if match:
            anio, mes, dia = int(match.group(1)), int(match.group(2)), int(match.group(3))
            try:
                fecha = datetime(anio, mes, dia)
            except ValueError:
                raise Exception(f"fecha_efectiva inválida: {valor}")

    if fecha is None:
        raise Exception(
            f"fecha_efectiva inválida: {valor}. "
            "Usa formato DD/MM/YYYY (Perú) o YYYY-MM-DD."
        )

    return fecha.replace(day=1).strftime("%m/%d/%Y")
