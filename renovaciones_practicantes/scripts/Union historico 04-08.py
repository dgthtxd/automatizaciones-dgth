import pandas as pd
import unicodedata
from pathlib import Path
import sys

# ============================================================
# CONFIGURACIÓN
# ============================================================
CARPETA = Path(r"/home/dgth/renovaciones_practicantes/data")

ARCHIVO_PLAN = CARPETA / "Datos_plan.xlsx"
ARCHIVO_PERSONAL = CARPETA / "personal_activos.xlsx"
ARCHIVO_SALIDA = CARPETA / "Resultado.xlsx"


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================
def detener(mensaje):
    print(f"\nERROR: {mensaje}")
    sys.exit(1)


def limpiar_nombre(valor):
    """
    Normaliza nombres:
    - elimina tildes
    - convierte a mayúsculas
    - elimina espacios adicionales
    """
    if pd.isna(valor):
        return ""

    texto = str(valor).strip().upper()

    texto = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caracter) != "Mn"
    )

    return " ".join(texto.split())


def limpiar_codigo(valor):
    """
    Convierte códigos a texto sin:
    - espacios
    - valores nan/None
    - terminación .0 generada por Excel
    """
    if pd.isna(valor):
        return ""

    texto = str(valor).strip()

    if texto.lower() in {"nan", "none", "<na>", "nat"}:
        return ""

    if texto.endswith(".0"):
        texto = texto[:-2]

    return texto


def limpiar_texto(valor):
    """
    Convierte valores vacíos o NaN en cadena vacía.
    """
    if pd.isna(valor):
        return ""

    texto = str(valor).strip()

    if texto.lower() in {"nan", "none", "<na>", "nat"}:
        return ""

    return texto


def obtener_columna(dataframe, columna, valor_default=""):
    """
    Devuelve una columna si existe.
    Si no existe, devuelve una serie con valores vacíos.
    """
    if columna in dataframe.columns:
        return dataframe[columna]

    print(f"ADVERTENCIA: no se encontró la columna '{columna}'.")

    return pd.Series(
        [valor_default] * len(dataframe),
        index=dataframe.index
    )


def validar_columnas(dataframe, columnas, nombre_archivo):
    """
    Verifica las columnas indispensables para ejecutar el proceso.
    """
    faltantes = [
        columna
        for columna in columnas
        if columna not in dataframe.columns
    ]

    if faltantes:
        detalle = "\n - ".join(faltantes)

        detener(
            f"En {nombre_archivo} faltan las siguientes columnas:\n"
            f" - {detalle}"
        )


# ============================================================
# VERIFICAR ARCHIVOS
# ============================================================
if not ARCHIVO_PLAN.exists():
    detener(f"No existe el archivo: {ARCHIVO_PLAN}")

if not ARCHIVO_PERSONAL.exists():
    detener(f"No existe el archivo: {ARCHIVO_PERSONAL}")


# ============================================================
# LEER ARCHIVOS
# ============================================================
try:
    df_plan = pd.read_excel(
        ARCHIVO_PLAN,
        dtype=object
    )

    df_personal = pd.read_excel(
        ARCHIVO_PERSONAL,
        dtype=object
    )

except Exception as error:
    detener(f"No fue posible leer los archivos Excel.\nDetalle: {error}")


# Limpiar espacios en nombres de columnas
df_plan.columns = df_plan.columns.astype(str).str.strip()
df_personal.columns = df_personal.columns.astype(str).str.strip()


# ============================================================
# VALIDAR COLUMNAS INDISPENSABLES
# ============================================================
validar_columnas(
    df_plan,
    ["Nombre"],
    ARCHIVO_PLAN.name
)

validar_columnas(
    df_personal,
    [
        "apellidos_y_nombres",
        "posicion",
        "posicion_jefe",
        "id_empleado",
        "descripcion_puesto"
    ],
    ARCHIVO_PERSONAL.name
)


# ============================================================
# CREAR LLAVE NORMALIZADA DE NOMBRES
# ============================================================
df_plan["_nombre_normalizado"] = (
    df_plan["Nombre"]
    .apply(limpiar_nombre)
)

df_personal["_nombre_normalizado"] = (
    df_personal["apellidos_y_nombres"]
    .apply(limpiar_nombre)
)


# ============================================================
# REVISAR NOMBRES DUPLICADOS EN PERSONAL
# ============================================================
duplicados_personal = df_personal[
    df_personal["_nombre_normalizado"].ne("")
    & df_personal["_nombre_normalizado"].duplicated(keep=False)
].copy()

if not duplicados_personal.empty:
    print(
        f"ADVERTENCIA: existen "
        f"{duplicados_personal['_nombre_normalizado'].nunique()} "
        f"nombres duplicados en personal_activos.xlsx."
    )
    print(
        "Se conservará el primer registro encontrado para cada nombre."
    )


# Evitar que el merge multiplique registros del plan
df_personal_union = (
    df_personal
    .drop_duplicates(
        subset="_nombre_normalizado",
        keep="first"
    )
    .copy()
)


# ============================================================
# UNIR PLAN CON PERSONAL
# ============================================================
df = df_plan.merge(
    df_personal_union,
    on="_nombre_normalizado",
    how="left",
    suffixes=("_plan", "_personal"),
    indicator=True
)


# Reportar nombres no encontrados
no_encontrados = df.loc[
    df["_merge"] == "left_only",
    "Nombre"
].dropna().drop_duplicates()

if not no_encontrados.empty:
    print(
        f"ADVERTENCIA: {len(no_encontrados)} nombre(s) del plan "
        f"no fueron encontrados en personal_activos.xlsx."
    )

    archivo_no_encontrados = (
        CARPETA / "Nombres_no_encontrados.xlsx"
    )

    no_encontrados.to_frame(
        name="Nombre no encontrado"
    ).to_excel(
        archivo_no_encontrados,
        index=False
    )

    print(
        f"Detalle generado en: {archivo_no_encontrados}"
    )


# ============================================================
# OBTENER EL ID PUCP DEL JEFE MEDIANTE SU POSICIÓN
# ============================================================
df["_posicion_jefe_normalizada"] = (
    obtener_columna(df, "posicion_jefe")
    .apply(limpiar_codigo)
)

jefes = df_personal[
    ["posicion", "id_empleado", "descripcion_puesto"]
].copy()

jefes["_posicion_jefe_normalizada"] = (
    jefes["posicion"]
    .apply(limpiar_codigo)
)

jefes["id_pucp_jefe"] = (
    jefes["id_empleado"]
    .apply(limpiar_codigo)
)

jefes["puesto_supervisor"] = (
    jefes["descripcion_puesto"]
    .apply(limpiar_texto)
)


# Eliminar posiciones vacías
jefes = jefes[
    jefes["_posicion_jefe_normalizada"].ne("")
].copy()


# Priorizar registros que tengan ID de empleado
jefes["_tiene_id"] = (
    jefes["id_pucp_jefe"].ne("")
    .astype(int)
)

jefes = (
    jefes
    .sort_values(
        by="_tiene_id",
        ascending=False
    )
    .drop_duplicates(
        subset="_posicion_jefe_normalizada",
        keep="first"
    )
    [
        [
            "_posicion_jefe_normalizada",
            "id_pucp_jefe",
            "puesto_supervisor"
        ]
    ]
)


df = df.merge(
    jefes,
    on="_posicion_jefe_normalizada",
    how="left"
)

df["id_pucp_jefe"] = (
    df["id_pucp_jefe"]
    .apply(limpiar_codigo)
)


# ============================================================
# CREAR DATAFRAME FINAL
# ============================================================
resultado = pd.DataFrame(index=df.index)


# ============================================================
# IDENTIFICADORES Y DATOS GENERALES
# ============================================================
resultado["Identificador unico"] = [
    f"CU-EX-{numero:04d}"
    for numero in range(1, len(df) + 1)
]

# ============================================================
# TIPO DE PERSONAL
# ============================================================
descripcion_puesto = obtener_columna(
    df,
    "descripcion_puesto"
)

resultado["Tipo de personal"] = descripcion_puesto.apply(
    lambda valor: (
        "Practicante"
        if "PRACTICANTE" in limpiar_texto(valor).upper()
        else "Administrativo"
    )
)


# ============================================================
# MODALIDAD DE PRÁCTICA
# ============================================================
def obtener_modalidad(valor):
    texto = limpiar_nombre(valor)

    if "PREPROFESIONAL" in texto:
        return "Preprofesional"

    if "PROFESIONAL" in texto:
        return "Profesional"

    return ""


resultado["Modalidad de practica"] = (
    descripcion_puesto
    .apply(obtener_modalidad)
)


# ============================================================
# DATOS DE LA POSICIÓN
# ============================================================
resultado["Nombre de la posicion"] = obtener_columna(
    df,
    "descripcion_posicion"
).apply(limpiar_texto)

resultado["Numero de horas semanales"] = obtener_columna(
    df,
    "horas_semanales"
)

resultado["Horario laboral"] = obtener_columna(
    df,
    "Jornada formativa"
).apply(limpiar_texto)

resultado["Otro"] = ""


# ============================================================
# DATOS DE LA UNIDAD
# ============================================================
resultado["Codigo de la unidad"] = obtener_columna(
    df,
    "unidad_organiz"
).apply(limpiar_codigo)

resultado["Codigo padre de la unidad"] = obtener_columna(
    df,
    "unidad_padre"
).apply(limpiar_codigo)

resultado["Unidad"] = obtener_columna(
    df,
    "unidad_general"
).apply(limpiar_texto)

resultado["Sub Unidad"] = obtener_columna(
    df,
    "sub_unidad"
).apply(limpiar_texto)

resultado["Seccion"] = obtener_columna(
    df,
    "seccion"
).apply(limpiar_texto)

# ============================================================
# DATOS DEL SUPERVISOR
# ============================================================
resultado["Nombre del supervisor"] = obtener_columna(
    df,
    "Supervisor"
).apply(limpiar_texto)

resultado["Puesto del supervisor"] = obtener_columna(
    df,
    "puesto_supervisor"
).apply(limpiar_texto)


resultado["Codigo de la posicion del supervisor"] = (
    obtener_columna(df, "posicion_jefe")
    .apply(limpiar_codigo)
)

resultado["Posicion del supervisor"] = obtener_columna(
    df,
    "descripcion_posicion_jefe"
).apply(limpiar_texto)

resultado["Correo del supervisor"] = obtener_columna(
    df,
    "Correo"
).apply(limpiar_texto)

resultado["Id PUCP del jefe a cargo"] = (
    obtener_columna(df, "id_pucp_jefe")
    .apply(limpiar_codigo)
)


# ============================================================
# INFORMACIÓN DE LA SOLICITUD
# ============================================================

resultado["Funcion principal del practicante"] = (
    obtener_columna(df, "Funcion principal")
    .apply(limpiar_texto)
)


# ============================================================
# CHARTFIELD
# ============================================================
resultado["Unidad CF"] = obtener_columna(
    df,
    "unidad"
).apply(limpiar_codigo)

resultado["Actividad CF"] = obtener_columna(
    df,
    "actividad"
).apply(limpiar_codigo)

resultado["Sede CF"] = obtener_columna(
    df,
    "sede"
).apply(limpiar_codigo)

resultado["Referencia CF"] = obtener_columna(
    df,
    "ref_presupuestal"
).apply(limpiar_codigo)

resultado["Linea CF"] = obtener_columna(
    df,
    "linea_de_accion"
).apply(limpiar_codigo)


columnas_chartfield = [
    "Unidad CF",
    "Actividad CF",
    "Sede CF",
    "Referencia CF",
    "Linea CF"
]

resultado["Chartfield concatenado"] = (
    resultado[columnas_chartfield]
    .fillna("")
    .astype(str)
    .agg(".".join, axis=1)
)


# Dejar vacío el chartfield si todos sus componentes están vacíos
chartfield_vacio = (
    resultado[columnas_chartfield]
    .replace("", pd.NA)
    .isna()
    .all(axis=1)
)

resultado.loc[
    chartfield_vacio,
    "Chartfield concatenado"
] = ""


resultado["Datos de la posición"] = obtener_columna(
    df,
    "Puesto de trabajo"
).apply(limpiar_texto)


# ============================================================
# DATOS DE LA PERSONA QUE INGRESA
# ============================================================
resultado["Apellido paterno de la persona que ingresa"] = (
    obtener_columna(df, "apellido_1")
    .apply(limpiar_texto)
)

resultado["Apellido materno de la persona que ingresa"] = (
    obtener_columna(df, "apellido_2")
    .apply(limpiar_texto)
)

resultado["Primer nombre de la persona que ingresa"] = (
    obtener_columna(df, "nombre_1")
    .apply(limpiar_texto)
)

resultado["Segundo nombre de la persona que ingresa"] = (
    obtener_columna(df, "nombre_2")
    .apply(limpiar_texto)
)

resultado["Numero telefonico de la persona que ingresa"] = (
    obtener_columna(df, "telefono_1")
    .apply(limpiar_codigo)
)

resultado["Correo personal de la persona que ingresa"] = (
    obtener_columna(df, "correo_electronico")
    .apply(limpiar_texto)
)

resultado["DNI de la persona que ingresa"] = (
    obtener_columna(df, "n_documento")
    .apply(limpiar_codigo)
)

resultado["Fecha inicio de labores"] = pd.to_datetime(
    obtener_columna(df, "fecha_inicio"),
    errors="coerce"
)

resultado["Fecha fin de labores"] = pd.to_datetime(
    obtener_columna(df, "fecha_fin"),
    errors="coerce"
)

resultado["Codigo de la plaza aprobada"] = (
    obtener_columna(df, "posicion")
    .apply(limpiar_codigo)
)


# ============================================================
# PLAN FORMATIVO
# ============================================================
resultado["Actividades formativas del practicante"] = (
    obtener_columna(df, "Actividades formativas")
    .apply(limpiar_texto)
)

resultado["Competencias genericas nombre"] = (
    obtener_columna(df, "Competencias genericas")
    .apply(limpiar_texto)
)

resultado["Competencias genericas indicador de logro"] = (
    obtener_columna(df, "Indicador de logro CG")
    .apply(limpiar_texto)
)

resultado["Competencias específicas nombre"] = (
    obtener_columna(df, "Competencias específicas")
    .apply(limpiar_texto)
)

resultado["Competencias específicas indicador de logro"] = (
    obtener_columna(df, "Indicador de logro CE")
    .apply(limpiar_texto)
)


# ============================================================
# RESPONSABLE CFP
# ============================================================
resultado["Nombres y apellidos del responsable CFP"] = (
    obtener_columna(
        df,
        "Nombres y apellidos del responsable CFP"
    )
    .apply(limpiar_texto)
)

resultado["Titulo responsable CFP"] = (
    obtener_columna(
        df,
        "Titulo responsable CFP"
    )
    .apply(limpiar_texto)
)

resultado["Cargo del responsable CFP"] = (
    obtener_columna(
        df,
        "Cargo del responsable CFP"
    )
    .apply(limpiar_texto)
)

resultado["DNI responsable CFP"] = (
    obtener_columna(
        df,
        "DNI responsable CFP"
    )
    .apply(limpiar_codigo)
)

resultado["Centro de Formación Profesional"] = (
    obtener_columna(
        df,
        "Centro de Formación Profesional"
    )
    .apply(limpiar_codigo)
)

resultado["Facultad"] = (
    obtener_columna(
        df,
        "Facultad"
    )
    .apply(limpiar_texto)
)


# ============================================================
# REEMPLAZAR VALORES NAN RESIDUALES
# ============================================================
columnas_texto = resultado.select_dtypes(
    include=["object", "string"]
).columns

resultado[columnas_texto] = (
    resultado[columnas_texto]
    .fillna("")
)


# ============================================================
# GUARDAR ARCHIVO
# ============================================================
try:
    with pd.ExcelWriter(
        ARCHIVO_SALIDA,
        engine="openpyxl",
        date_format="dd/mm/yyyy",
        datetime_format="dd/mm/yyyy"
    ) as writer:
        resultado.to_excel(
            writer,
            sheet_name="Resultado",
            index=False
        )

        # Ajustar formato básico de la hoja
        hoja = writer.sheets["Resultado"]

        hoja.freeze_panes = "A2"
        hoja.auto_filter.ref = hoja.dimensions

        # Ajustar ancho de columnas, con un máximo de 50
        for columna in hoja.columns:
            letra = columna[0].column_letter

            longitud_maxima = max(
                len(str(celda.value))
                if celda.value is not None
                else 0
                for celda in columna
            )

            hoja.column_dimensions[letra].width = min(
                longitud_maxima + 2,
                50
            )

except PermissionError:
    detener(
        f"No se pudo guardar {ARCHIVO_SALIDA}.\n"
        "Verifica que el archivo Resultado.xlsx no esté abierto."
    )

except Exception as error:
    detener(
        f"Ocurrió un error al generar el archivo de salida.\n"
        f"Detalle: {error}"
    )


# ============================================================
# RESUMEN
# ============================================================
cantidad_encontrados = int(
    (df["_merge"] == "both").sum()
)

cantidad_no_encontrados = int(
    (df["_merge"] == "left_only").sum()
)

cantidad_sin_jefe = int(
    resultado["Id PUCP del jefe a cargo"]
    .eq("")
    .sum()
)

print("\n" + "=" * 60)
print("PROCESO FINALIZADO CORRECTAMENTE")
print("=" * 60)
print(f"Registros procesados       : {len(resultado):,}")
print(f"Nombres encontrados        : {cantidad_encontrados:,}")
print(f"Nombres no encontrados     : {cantidad_no_encontrados:,}")
print(f"Registros sin ID de jefe   : {cantidad_sin_jefe:,}")
print(f"Archivo generado           : {ARCHIVO_SALIDA}")
print("=" * 60)