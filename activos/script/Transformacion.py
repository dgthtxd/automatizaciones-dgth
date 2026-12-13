import os
from openpyxl import load_workbook

carpetas = ["/home/dgth/activos/data"]

# Excluir por nombre base (sin extensión), para que aplique a .xls o .xlsx
EXCLUIR_BASE = {"PUCADM008_1", "PUCADM009"}

for carpeta in carpetas:
    for archivo in os.listdir(carpeta):
        ruta = os.path.join(carpeta, archivo)

        nombre_base, ext = os.path.splitext(archivo)
        ext = ext.lower()

        # Solo .xlsx
        if ext != ".xlsx":
            continue

        # No tocar PUCADM008_1.xlsx ni PUCADM009.xlsx (o cualquier variante futura con esos bases)
        if nombre_base in EXCLUIR_BASE:
            print(f"⏭️ Omitido (excluido): {archivo}")
            continue

        wb = load_workbook(ruta)
        ws = wb.active
        if ws.max_row > 0:
            ws.delete_rows(1, 1)
        wb.save(ruta)
        wb.close()

        print(f"✅ Eliminada primera fila en: {archivo}")