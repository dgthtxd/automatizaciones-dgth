import os
import pyodbc
import pandas as pd

server = "vtgho42nwfoe7ea7jzf4qrtrte-ook37fvegl3ejhtckveoccyhaq.datawarehouse.fabric.microsoft.com"
database = "gld_dgth_wh"

username = os.environ["FABRIC_SQL_USER"]
password = os.environ["FABRIC_SQL_PASSWORD"]

conn = pyodbc.connect(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={server};"
    f"DATABASE={database};"
    f"UID={username};"
    f"PWD={password};"
    "Authentication=ActiveDirectoryPassword;"
    "Encrypt=yes;"
)

query = """
SELECT *
FROM dbo.personal_activos
"""

df = pd.read_sql(query, conn)

# carpeta destino
out_dir = "/home/dgth/renovaciones_practicantes/data"
os.makedirs(out_dir, exist_ok=True)

# archivo Excel
output = os.path.join(out_dir, "personal_activos.xlsx")

# exportar
df.to_excel(output, index=False, engine="openpyxl")

print(f"Archivo exportado en: {output}")