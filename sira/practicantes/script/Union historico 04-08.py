import pandas as pd
import unicodedata
from pathlib import Path
import sys

# ============================================================
# CONFIGURACIÓN
# ============================================================
CARPETA = Path(r"/home/dgth/SIRA/practicantes/data")

ARCHIVO_PLAN = CARPETA / "Datos_plan.xlsx"
ARCHIVO_PERSONAL = CARPETA / "personal_activos.xlsx"
ARCHIVO_SALIDA = CARPETA / "Resultado.xlsx"

# Nombres posibles de la columna de ID PUCP en Datos_plan.xlsx
# (se comparan sin tildes, sin espacios, sin guiones y en minúscula)
CANDIDATOS_ID_PLAN = ["idpucp", "idempleado", "idpucpdelpracticante"]

# Columnas del jefe/supervisor que podrían venir ya en Datos_plan.xlsx
# (se comparan sin tildes, espacios, guiones ni mayúsculas)
CANDIDATOS_JEFE_PLAN = {
    "_plan_posicion_jefe": ["posicionjefe", "codigodelaposiciondelsupervisor",
                            "codigoposicionsupervisor", "codigoposicionjefe"],
    "_plan_id_jefe": ["idpucpjefe", "idpucpdeljefeacargo", "idpucpsupervisor",
                      "idjefe", "idsupervisor"],
    "_plan_puesto_jefe": ["puestosupervisor", "puestodelsupervisor", "puestojefe"],
    "_plan_desc_posicion_jefe": ["posiciondelsupervisor", "descripcionposicionjefe"],
    "_plan_nombre_jefe": ["nombredelsupervisor", "nombresupervisor", "supervisor"],
    "_plan_correo_jefe": ["correodelsupervisor", "correosupervisor", "correo"],
}

# Partículas que forman parte de un apellido compuesto (DE LA CRUZ, DEL POZO, etc.)
PARTICULAS_APELLIDO = {
    "DE", "DEL", "LA", "LAS", "LOS", "SAN", "SANTA", "Y", "VAN", "VON", "DA", "DI"
}

TIPO_ERROR = "Error en el proceso"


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


def clave_id(valor):
    """
    Llave de comparación para IDs: texto limpio y sin ceros a la izquierda
    (Excel suele quitarlos o agregarlos según el formato de la celda).
    """
    return limpiar_codigo(valor).upper().lstrip("0")


def normalizar_encabezado(texto):
    """
    Normaliza el nombre de una columna para poder buscarla de forma flexible.
    """
    texto = limpiar_nombre(texto).lower()
    for caracter in (" ", "_", ".", "-"):
        texto = texto.replace(caracter, "")
    return texto


def buscar_columna_id_plan(dataframe):
    """
    Busca en Datos_plan la columna que contiene el ID PUCP.
    Devuelve el nombre real de la columna o None si no existe.
    """
    for columna in dataframe.columns:
        if normalizar_encabezado(columna) in CANDIDATOS_ID_PLAN:
            return columna
    return None


def buscar_columna_por_candidatos(dataframe, candidatos):
    """
    Busca una columna cuyo encabezado normalizado esté en la lista de candidatos.
    """
    for columna in dataframe.columns:
        if normalizar_encabezado(columna) in candidatos:
            return columna
    return None


def separar_nombre_plan(valor):
    """
    Separa un nombre con formato 'APELLIDOS, NOMBRES'.
    Ej: 'LUJÁN FERNÁNDEZ, ANDRÉS RODRIGO' ->
        ('LUJÁN', 'FERNÁNDEZ', 'ANDRÉS', 'RODRIGO')

    Respeta apellidos compuestos con partículas (DE LA CRUZ, DEL POZO...).
    Todo lo que sigue al primer nombre se considera segundo nombre.
    """
    texto = limpiar_texto(valor)

    if not texto:
        return ("", "", "", "")

    if "," in texto:
        apellidos, nombres = texto.split(",", 1)
    else:
        apellidos, nombres = texto, ""

    # --- Apellidos: agrupar partículas con la palabra que las sigue ---
    grupos = []
    actual = []

    for palabra in apellidos.split():
        actual.append(palabra)
        if limpiar_nombre(palabra) not in PARTICULAS_APELLIDO:
            grupos.append(" ".join(actual))
            actual = []

    if actual:  # por si termina en partícula
        grupos.append(" ".join(actual))

    apellido_paterno = grupos[0] if grupos else ""
    apellido_materno = " ".join(grupos[1:]) if len(grupos) > 1 else ""

    # --- Nombres ---
    palabras_nombres = nombres.split()
    primer_nombre = palabras_nombres[0] if palabras_nombres else ""
    segundo_nombre = " ".join(palabras_nombres[1:])

    return (apellido_paterno, apellido_materno, primer_nombre, segundo_nombre)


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

COLUMNA_ID_PLAN = buscar_columna_id_plan(df_plan)

if COLUMNA_ID_PLAN is None:
    print(
        "ADVERTENCIA: no se encontró la columna de ID PUCP en "
        f"{ARCHIVO_PLAN.name}. Solo se cruzará por nombre."
    )
else:
    print(f"Columna de ID PUCP en el plan: '{COLUMNA_ID_PLAN}'")


# ============================================================
# DETECTAR DATOS DEL JEFE QUE YA VIENEN EN EL PLAN
# (se renombran a nombres internos para que no choquen con
#  las columnas de personal_activos en el merge)
# ============================================================
for destino, candidatos in CANDIDATOS_JEFE_PLAN.items():
    columna = buscar_columna_por_candidatos(df_plan, candidatos)

    if columna is not None:
        print(
            f"Dato de jefe en el plan: '{columna}' -> "
            f"se usará sin cruzar con activos"
        )
        df_plan = df_plan.rename(columns={columna: destino})
    else:
        df_plan[destino] = ""


# ============================================================
# CREAR LLAVES NORMALIZADAS (NOMBRE E ID)
# ============================================================
df_plan["_nombre_normalizado"] = df_plan["Nombre"].apply(limpiar_nombre)

if COLUMNA_ID_PLAN is not None:
    df_plan["_id_normalizado"] = df_plan[COLUMNA_ID_PLAN].apply(clave_id)
    df_plan["_id_pucp_plan"] = df_plan[COLUMNA_ID_PLAN].apply(limpiar_codigo)
else:
    df_plan["_id_normalizado"] = ""
    df_plan["_id_pucp_plan"] = ""

df_personal["_nombre_normalizado"] = (
    df_personal["apellidos_y_nombres"].apply(limpiar_nombre)
)
df_personal["_id_normalizado"] = df_personal["id_empleado"].apply(clave_id)

# Identificador interno de cada fila de personal
df_personal["_idx_personal"] = range(len(df_personal))


# ============================================================
# REVISAR DUPLICADOS EN PERSONAL
# ============================================================
for llave, etiqueta in [
    ("_nombre_normalizado", "nombres"),
    ("_id_normalizado", "ID PUCP (id_empleado)")
]:
    duplicados = df_personal[
        df_personal[llave].ne("")
        & df_personal[llave].duplicated(keep=False)
    ]

    if not duplicados.empty:
        print(
            f"ADVERTENCIA: existen {duplicados[llave].nunique()} "
            f"{etiqueta} duplicados en personal_activos.xlsx. "
            f"Se conservará el primer registro encontrado."
        )


# ============================================================
# CRUCE: PRIMERO POR NOMBRE, LUEGO POR ID PUCP (Y VICEVERSA)
# ============================================================
mapa_por_nombre = (
    df_personal[df_personal["_nombre_normalizado"].ne("")]
    .drop_duplicates(subset="_nombre_normalizado", keep="first")
    .set_index("_nombre_normalizado")["_idx_personal"]
)

mapa_por_id = (
    df_personal[df_personal["_id_normalizado"].ne("")]
    .drop_duplicates(subset="_id_normalizado", keep="first")
    .set_index("_id_normalizado")["_idx_personal"]
)

idx_por_nombre = df_plan["_nombre_normalizado"].map(mapa_por_nombre)
idx_por_id = df_plan["_id_normalizado"].map(mapa_por_id)

# Prioridad: nombre; si no aparece, se usa el ID PUCP
df_plan["_idx_personal"] = idx_por_nombre.combine_first(idx_por_id)

df_plan["_metodo_cruce"] = "No encontrado"
df_plan.loc[idx_por_id.notna(), "_metodo_cruce"] = "ID PUCP"
df_plan.loc[idx_por_nombre.notna(), "_metodo_cruce"] = "Nombre"

# Aviso si nombre e ID apuntan a personas distintas
conflictos = (
    idx_por_nombre.notna()
    & idx_por_id.notna()
    & (idx_por_nombre != idx_por_id)
)

if conflictos.any():
    print(
        f"ADVERTENCIA: {int(conflictos.sum())} registro(s) tienen un nombre "
        f"y un ID PUCP que apuntan a personas distintas en personal_activos.xlsx. "
        f"Se usó el cruce por nombre. Revísalos."
    )

df_plan["_idx_personal"] = df_plan["_idx_personal"].astype("Int64")
df_personal["_idx_personal"] = df_personal["_idx_personal"].astype("Int64")

# Columnas de llave que no deben duplicarse en el merge
df_personal_union = df_personal.drop(
    columns=["_nombre_normalizado", "_id_normalizado"]
)

df = df_plan.merge(
    df_personal_union,
    on="_idx_personal",
    how="left",
    suffixes=("_plan", "_personal"),
    indicator=True
)


# ============================================================
# REPORTAR NO ENCONTRADOS (NI POR NOMBRE NI POR ID)
# ============================================================
sin_match = df["_merge"] == "left_only"

no_encontrados = df.loc[sin_match, ["Nombre"]].copy()

if COLUMNA_ID_PLAN is not None:
    no_encontrados["ID PUCP"] = df.loc[sin_match, COLUMNA_ID_PLAN].apply(
        limpiar_codigo
    )

no_encontrados = no_encontrados.rename(
    columns={"Nombre": "Nombre no encontrado"}
).drop_duplicates()

if not no_encontrados.empty:
    print(
        f"ADVERTENCIA: {len(no_encontrados)} registro(s) del plan "
        f"no fueron encontrados ni por nombre ni por ID PUCP."
    )

    archivo_no_encontrados = CARPETA / "Nombres_no_encontrados.xlsx"

    no_encontrados.to_excel(
        archivo_no_encontrados,
        index=False
    )

    print(f"Detalle generado en: {archivo_no_encontrados}")


# ============================================================
# DATOS DEL JEFE: PRIMERO EL PLAN, LUEGO PERSONAL_ACTIVOS
# ============================================================
posicion_jefe_plan = df["_plan_posicion_jefe"].apply(limpiar_codigo)
posicion_jefe_personal = (
    obtener_columna(df, "posicion_jefe").apply(limpiar_codigo)
)

# Si el plan trae la posición del jefe se usa; si no, la de personal_activos
df["_posicion_jefe_normalizada"] = posicion_jefe_plan.where(
    posicion_jefe_plan.ne(""),
    posicion_jefe_personal
)

jefes = df_personal[
    ["posicion", "id_empleado", "descripcion_puesto"]
].copy()

jefes["_posicion_jefe_normalizada"] = jefes["posicion"].apply(limpiar_codigo)
jefes["_lookup_id_jefe"] = jefes["id_empleado"].apply(limpiar_codigo)
jefes["_lookup_puesto_jefe"] = jefes["descripcion_puesto"].apply(limpiar_texto)

# Eliminar posiciones vacías
jefes = jefes[
    jefes["_posicion_jefe_normalizada"].ne("")
].copy()

# Priorizar registros que tengan ID de empleado
jefes["_tiene_id"] = jefes["_lookup_id_jefe"].ne("").astype(int)

jefes = (
    jefes
    .sort_values(by="_tiene_id", ascending=False)
    .drop_duplicates(subset="_posicion_jefe_normalizada", keep="first")
    [["_posicion_jefe_normalizada", "_lookup_id_jefe", "_lookup_puesto_jefe"]]
)

df = df.merge(
    jefes,
    on="_posicion_jefe_normalizada",
    how="left"
)

# ID del jefe: el del plan si viene; si no, el de personal_activos
id_jefe_plan = df["_plan_id_jefe"].apply(limpiar_codigo)
df["id_pucp_jefe"] = id_jefe_plan.where(
    id_jefe_plan.ne(""),
    df["_lookup_id_jefe"].apply(limpiar_codigo)
)

# Puesto del supervisor: el del plan si viene; si no, el de personal_activos
puesto_jefe_plan = df["_plan_puesto_jefe"].apply(limpiar_texto)
df["puesto_supervisor"] = puesto_jefe_plan.where(
    puesto_jefe_plan.ne(""),
    df["_lookup_puesto_jefe"].apply(limpiar_texto)
)

# Descripción de la posición del jefe: la del plan si viene; si no, la de personal_activos
desc_pos_plan = df["_plan_desc_posicion_jefe"].apply(limpiar_texto)
df["descripcion_posicion_jefe_final"] = desc_pos_plan.where(
    desc_pos_plan.ne(""),
    obtener_columna(df, "descripcion_posicion_jefe").apply(limpiar_texto)
)


# ============================================================
# PREPARAR RESPALDO DE NOMBRE DESDE DATOS DEL PLAN
# ============================================================
# Persona encontrada (por nombre o por ID PUCP)
encontrado = (df["_merge"] == "both")

# Nombre del plan separado en: paterno, materno, primer nombre, segundo nombre
nombres_plan = pd.DataFrame(
    df["Nombre"].apply(separar_nombre_plan).tolist(),
    columns=["paterno", "materno", "nombre_1", "nombre_2"],
    index=df.index
)


def campo_persona(columna_personal, campo_plan):
    """
    Devuelve el dato desde personal_activos cuando la persona fue encontrada.
    Si no fue encontrada (ni por nombre ni por ID), lo toma del
    campo Nombre de Datos_plan.xlsx.
    """
    desde_personal = (
        obtener_columna(df, columna_personal)
        .apply(limpiar_texto)
    )

    return desde_personal.where(encontrado, nombres_plan[campo_plan])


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

tipo_personal = descripcion_puesto.apply(
    lambda valor: (
        "Practicante"
        if "PRACTICANTE" in limpiar_texto(valor).upper()
        else "Administrativo"
    )
)

# Si no se encontró a la persona ni por nombre ni por ID PUCP
resultado["Tipo de personal"] = tipo_personal.where(encontrado, TIPO_ERROR)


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

resultado["Otro"] = obtener_columna(
    df,
    "Otro horario laboral"
).apply(limpiar_texto)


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
resultado["Nombre del supervisor"] = (
    df["_plan_nombre_jefe"].apply(limpiar_texto)
)

resultado["Puesto del supervisor"] = obtener_columna(
    df,
    "puesto_supervisor"
).apply(limpiar_texto)

resultado["Codigo de la posicion del supervisor"] = (
    df["_posicion_jefe_normalizada"]
)

resultado["Posicion del supervisor"] = (
    df["descripcion_posicion_jefe_final"]
)

resultado["Correo del supervisor"] = (
    df["_plan_correo_jefe"].apply(limpiar_texto)
)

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
# (desde personal_activos; si no se encontró, desde Nombre del plan)
# ============================================================
resultado["Apellido paterno de la persona que ingresa"] = (
    campo_persona("apellido_1", "paterno")
)

resultado["Apellido materno de la persona que ingresa"] = (
    campo_persona("apellido_2", "materno")
)

resultado["Primer nombre de la persona que ingresa"] = (
    campo_persona("nombre_1", "nombre_1")
)

resultado["Segundo nombre de la persona que ingresa"] = (
    campo_persona("nombre_2", "nombre_2")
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
# MAPA DE RECORRIDO EN EMPRESA
# ============================================================
resultado["Mapa de recorrido en empresa"] = (
    obtener_columna(df, "Mapa de recorrido en empresa")
    .apply(limpiar_texto)
)

resultado["Infraestructura y ambiente"] = (
    obtener_columna(df, "Infraestructura y ambiente")
    .apply(limpiar_texto)
)

resultado["Maquinarias / equipos"] = (
    obtener_columna(df, "Maquinarias / equipos")
    .apply(limpiar_texto)
)

resultado["Herramientas"] = (
    obtener_columna(df, "Herramientas")
    .apply(limpiar_texto)
)

resultado["Insumos"] = (
    obtener_columna(df, "Insumos")
    .apply(limpiar_texto)
)

resultado["Equipo personal"] = (
    obtener_columna(df, "Equipo personal")
    .apply(limpiar_texto)
)

resultado["Condiciones de seguridad"] = (
    obtener_columna(df, "Condiciones de seguridad")
    .apply(limpiar_texto)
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
# ID PUCP DE LA PERSONA
# (id_empleado de personal_activos; si no se encontró,
#  el ID PUCP que venga en Datos_plan.xlsx)
# ============================================================
id_por_indice = dict(
    zip(
        df_personal["_idx_personal"].astype(int),
        df_personal["id_empleado"].apply(limpiar_codigo)
    )
)

id_desde_personal = pd.Series(
    [
        id_por_indice.get(int(indice), "") if pd.notna(indice) else ""
        for indice in df["_idx_personal"]
    ],
    index=df.index
)

id_desde_plan = df["_id_pucp_plan"].apply(limpiar_codigo)

resultado["ID PUCP"] = id_desde_personal.where(
    id_desde_personal.ne(""),
    id_desde_plan
)


# ============================================================
# REEMPLAZAR VALORES VACÍOS POR "-" (SOLO COLUMNAS DE TEXTO)
# ============================================================
columnas_texto = resultado.select_dtypes(
    include=["object", "string"]
).columns

resultado[columnas_texto] = (
    resultado[columnas_texto]
    .fillna("-")
    .replace(r"^\s*$", "-", regex=True)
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
cantidad_por_nombre = int((df["_metodo_cruce"] == "Nombre").sum())
cantidad_por_id = int((df["_metodo_cruce"] == "ID PUCP").sum())
cantidad_no_encontrados = int((df["_merge"] == "left_only").sum())

cantidad_sin_jefe = int(
    resultado["Id PUCP del jefe a cargo"]
    .eq("")
    .sum()
)

print("\n" + "=" * 60)
print("PROCESO FINALIZADO CORRECTAMENTE")
print("=" * 60)
print(f"Registros procesados          : {len(resultado):,}")
print(f"Encontrados por nombre        : {cantidad_por_nombre:,}")
print(f"Encontrados por ID PUCP       : {cantidad_por_id:,}")
print(f"No encontrados (Error proceso): {cantidad_no_encontrados:,}")
print(f"Registros sin ID de jefe      : {cantidad_sin_jefe:,}")
print(f"Archivo generado              : {ARCHIVO_SALIDA}")
print("=" * 60)