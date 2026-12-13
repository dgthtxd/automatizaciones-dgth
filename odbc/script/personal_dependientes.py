import os
import urllib
import pandas as pd
from sqlalchemy import create_engine
from openpyxl import Workbook

server = "vtgho42nwfoe7ea7jzf4qrtrte-ook37fvegl3ejhtckveoccyhaq.datawarehouse.fabric.microsoft.com"
database = "gld_dgth_wh"

username = os.environ["FABRIC_SQL_USER"]
password = os.environ["FABRIC_SQL_PASSWORD"]

params = urllib.parse.quote_plus(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={server};"
    f"DATABASE={database};"
    f"UID={username};"
    f"PWD={password};"
    "Authentication=ActiveDirectoryPassword;"
    "Encrypt=yes;"
)

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

out_dir = "/home/dgth/odbc/data"
os.makedirs(out_dir, exist_ok=True)


def exportar_tabla_a_excel(nombre_tabla: str, engine, out_dir: str) -> str:
    """Exporta una tabla completa a un .xlsx usando streaming por chunks."""
    query = f"SELECT * FROM dbo.{nombre_tabla}"
    output = os.path.join(out_dir, f"{nombre_tabla}.xlsx")

    wb = Workbook(write_only=True)
    ws = wb.create_sheet(nombre_tabla)

    header_written = False

    for chunk in pd.read_sql(query, engine, chunksize=5000):
        if not header_written:
            ws.append(list(chunk.columns))
            header_written = True

        for row in chunk.itertuples(index=False):
            ws.append(list(row))

    wb.save(output)
    return output


# Exportación de ambas tablas (variables independientes, sin interferencia)
output_dependientes = exportar_tabla_a_excel("personal_dependientes", engine, out_dir)