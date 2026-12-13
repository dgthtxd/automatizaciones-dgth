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

query = """
SELECT *
FROM dbo.personal_activos
"""

out_dir = "/home/dgth/odbc/data"
os.makedirs(out_dir, exist_ok=True)

output = os.path.join(out_dir, "personal_activos.xlsx")

wb = Workbook(write_only=True)
ws = wb.create_sheet("personal_activos")

header_written = False

for chunk in pd.read_sql(query, engine, chunksize=5000):
    if not header_written:
        ws.append(list(chunk.columns))
        header_written = True

    for row in chunk.itertuples(index=False):
        ws.append(list(row))

wb.save(output)

query_backup = """
SELECT COUNT(*) AS cantidad_registros
FROM dbo.personal_activos_backup
"""

cantidad_backup = pd.read_sql(query_backup, engine).iloc[0]["cantidad_registros"]

print(f"Archivo exportado en: {output}")
print(f"Registros en dbo.personal_activos_backup: {cantidad_backup}")