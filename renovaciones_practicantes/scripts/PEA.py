import pandas as pd
import urllib.request
import urllib.error
import json

# =========================
# CONFIGURACIÓN KISSFLOW
# =========================

SUBDOMAIN = "pucp"
ACCOUNT_ID = "AcUgoqK4pdde"
FORM_ID = "REQ_Hist_rico_PEA_A00"

URL = f"https://{SUBDOMAIN}.kissflow.com/form/2/{ACCOUNT_ID}/{FORM_ID}/create/submit"

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0",
    "X-Access-Key-Id": "Akcb756f95-4bd4-480b-9552-9a2f329184e7",
    "X-Access-Key-Secret": "pQHXr7rXglwH04f8C0FQGabT0viEGeT5Fmw54WO0QZdc6FLxpkdKq5JncmbE37eAgvBtvd1gZEw1I3QmZdh5w"
}

# =========================
# FUNCIÓN SOLO PARA TABLAS
# =========================

def punto_final_tabla(texto):
    if pd.isna(texto):
        return ""
    texto = str(texto).strip()
    if texto == "" or texto.lower() == "nan":
        return ""
    return texto if texto.endswith(".") else texto + "."

# =========================
# LEER EXCEL (IMPORTANTE CEROS 001)
# =========================

df = pd.read_excel(
    r"/home/dgth/renovaciones_practicantes/data/Resultado.xlsx",
    dtype=str
)

# Reemplaza todos los NaN por texto vacío
df = df.fillna("")


def texto(valor):
    if pd.isna(valor):
        return ""
    valor = str(valor).strip()
    if valor.lower() in ["nan", "nat", "none"]:
        return ""
    return valor


def entero_o_vacio(valor):
    valor = texto(valor)
    if valor == "":
        return ""
    return int(float(valor))


def fecha_o_nulo(valor):
    valor = texto(valor)

    if valor == "":
        return None

    fecha = pd.to_datetime(
        valor,
        errors="coerce",
        dayfirst=True
    )

    if pd.isna(fecha):
        return None

    return fecha.strftime("%Y-%m-%d")


def generar_funciones_sustento(valor):
    actividades = []

    for actividad in texto(valor).split(";"):
        actividad = actividad.strip()
        if actividad:
            actividades.append(f"- {actividad}")

    return "\n".join(actividades)


def generar_datos_posicion(row):
    codigo_posicion = texto(row["Codigo de la plaza aprobada"])
    nombre_posicion = texto(row["Nombre de la posicion"])

    chartfield = texto(row["Chartfield concatenado"])

    puesto_supervisor = texto(row["Puesto del supervisor"])
    nombre_supervisor = texto(row["Nombre del supervisor"])

    codigo_unidad = texto(row["Codigo de la unidad"])
    unidad = texto(row["Unidad"])
    sub_unidad = texto(row["Sub Unidad"])
    seccion = texto(row["Seccion"])

    unidad_organizacional = " - ".join(
        x for x in [codigo_unidad, unidad, sub_unidad, seccion] if x
    )

    datos_posicion = (
        f"- Posición: {codigo_posicion} - {nombre_posicion}\n\n"
        f"- Chartfield: {chartfield}\n\n"
        f"- JD: {puesto_supervisor} ({nombre_supervisor})\n\n"
        f"- Unidad Organizacional: {unidad_organizacional}"
    )

    return datos_posicion

# =========================
# RECORRER FILAS
# =========================

for _, row in df.iterrows():


    # =========================
    # ACTIVIDADES
    # =========================
    actividades = []

    if pd.notna(row["Actividades formativas del practicante"]):
        for actividad in str(row["Actividades formativas del practicante"]).split(";"):
            actividad = actividad.strip()
            if actividad:
                actividades.append({
                    "Funciones_yo_tareas": punto_final_tabla(actividad)
                })


    # =========================
    # COMPETENCIAS GENERICAS
    # =========================
    competencias_genericas = []

    nombres_genericas = str(row["Competencias genericas nombre"]).split(";")
    indicadores_genericas = str(row["Competencias genericas indicador de logro"]).split(";")

    for nombre, indicador in zip(nombres_genericas, indicadores_genericas):
        competencias_genericas.append({
            "Competencias_genericastransversales": punto_final_tabla(nombre.strip()),
            "Indicador_de_logro": punto_final_tabla(indicador.strip())
        })

    # =========================
    # COMPETENCIAS ESPECIFICAS
    # =========================
    competencias_especificas = []

    nombres_especificas = str(row["Competencias específicas nombre"]).split(";")
    indicadores_especificas = str(row["Competencias específicas indicador de logro"]).split(";")

    for nombre, indicador in zip(nombres_especificas, indicadores_especificas):
        competencias_especificas.append({
            "Competencias_especificas": punto_final_tabla(nombre.strip()),
            "Indicador_de_logro_1": punto_final_tabla(indicador.strip())
        })



    # =========================
    # PAYLOAD
    # =========================

    payload = {

        "Unidad": str(row["Unidad"]),
        "Sub_Unidad": str(row["Sub Unidad"]),
        "Seccion": str(row["Seccion"]),



        "Nombre_de_la_posicion": str(row["Nombre de la posicion"]),
        "Nombre_del_supervisor": str(row["Nombre del supervisor"]),
        "Puesto_del_supervisor": str(row["Puesto del supervisor"]),
        "Codigo_de_la_posicion_del_supervisor": str(row["Codigo de la posicion del supervisor"]),
        "Correo_del_supervisor": str(row["Correo del supervisor"]),
        "Codigo_de_la_unidad": str(row["Codigo de la unidad"]),
        "Codigo_padre_de_la_unidad": str(row["Codigo padre de la unidad"]),
        "Id_PUCP_del_jefe_a_cargo": str(row["Id PUCP del jefe a cargo"]),
        "Posicion_del_supervisor": str(row["Posicion del supervisor"]),
        "Numero_de_horas_semanales": entero_o_vacio(row["Numero de horas semanales"]),
        "Horario_laboral": str(row["Horario laboral"]),
        "Otro": str(row["Otro"]),
        "Identificador_unico": str(row["Identificador unico"]),
        "Funcion_principal_del_practicante": str(row["Funcion principal del practicante"]),
        "Unidad_CF": str(row["Unidad CF"]),
        "Actividad_CF": str(row["Actividad CF"]),
        "Sede_CF": str(row["Sede CF"]),
        "Referencia_CF": str(row["Referencia CF"]),
        "Linea_CF": str(row["Linea CF"]),

        "Codigo_de_la_plaza_aprobada": str(row["Codigo de la plaza aprobada"]),

        "Centro_de_Formacion_Profesional": str(row["Centro de Formación Profesional"]),
        "Nombres_y_apellidos_del_responsable_CFP": str(row["Nombres y apellidos del responsable CFP"]),
        "Titulo_responsable_CFP": str(row["Titulo responsable CFP"]),
        "Cargo_del_responsable_CFP": str(row["Cargo del responsable CFP"]),
        "DNI_responsable_CFP": str(row["DNI responsable CFP"]),
        "Facultad_CFP": str(row["Facultad"]),
        "Cantidad_de_plazas_solicitadas": 1,
        "Tipo_de_personal": str(row["Tipo de personal"]),
        "Modalidad_de_practica": str(row["Modalidad de practica"]),
        "Estado_del_PEA": "Activo",
        "Apellido_paterno_de_la_persona_que_ingresa": str(row["Apellido paterno de la persona que ingresa"]),
        "Apellido_materno_de_la_persona_que_ingresa": str(row["Apellido materno de la persona que ingresa"]),
        "Primer_nombre_de_la_persona_que_ingresa": str(row["Primer nombre de la persona que ingresa"]),
        "Segundo_nombre_de_la_persona_que_ingresa": str(row["Segundo nombre de la persona que ingresa"]),
        "Numero_telefonico_de_la_persona_que_ingresa": str(row["Numero telefonico de la persona que ingresa"]),
        "Untitled_Field": str(row["Correo personal de la persona que ingresa"]),
        "DNI_de_la_persona_que_ingresa": str(row["DNI de la persona que ingresa"]),



        "Fecha_inicio_de_labores": fecha_o_nulo(
            row["Fecha inicio de labores"]
        ),

        "Fecha_fin_de_labores": fecha_o_nulo(
            row["Fecha fin de labores"]
        ),

        "Table::Actividades_formativas_del_practicante": actividades,
        "Table::Competencias_genericas": competencias_genericas,
        "Table::Competencias_especifica_1": competencias_especificas,
    }


    # DEBUG (puedes borrarlo luego)
    print("Registro:", row["Identificador unico"])
    print("Fecha enviada:", payload.get("Fecha_de_cese_titular_anterior"))

    # =========================
    # ENVÍO
    # =========================

    data = json.dumps(payload).encode("utf-8")

    while True:
        req = urllib.request.Request(
            URL,
            data=data,
            headers=HEADERS,
            method="POST"
        )

        try:
            with urllib.request.urlopen(req) as response:
                body = response.read().decode("utf-8")
                print(f"Registro {row['Identificador unico']} creado correctamente")
                print(body)
                break

        except urllib.error.HTTPError as e:
            error_texto = e.read().decode("utf-8")

            try:
                error = json.loads(error_texto)
            except json.JSONDecodeError:
                print(error_texto)
                break

            if error.get("type") == "FieldNotFound":
                campo = error.get("args", {}).get("field_name")

                if campo and campo in payload:
                    print(f"Campo inexistente en Kissflow: {campo}. Se omite.")
                    payload.pop(campo)
                    data = json.dumps(payload).encode("utf-8")
                    continue

            print(error_texto)
            break

        except urllib.error.URLError as e:
            print(f"Error de conexión en {row['Identificador unico']}")
            print(e.reason)
            break