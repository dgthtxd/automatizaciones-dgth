import pandas as pd
import urllib.request
import urllib.error
import json

# =========================
# CONFIGURACIÓN KISSFLOW
# =========================

SUBDOMAIN  = "pucp"
ACCOUNT_ID = "AcUgoqK4pdde"
FORM_ID    = "REQ_Hist_rico_Descriptivos_de_posi_A00"

URL = f"https://{SUBDOMAIN}.kissflow.com/form/2/{ACCOUNT_ID}/{FORM_ID}/create/submit"

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0",
    "X-Access-Key-Id": "Akcb756f95-4bd4-480b-9552-9a2f329184e7",
    "X-Access-Key-Secret": "pQHXr7rXglwH04f8C0FQGabT0viEGeT5Fmw54WO0QZdc6FLxpkdKq5JncmbE37eAgvBtvd1gZEw1I3QmZdh5w"
}


# =========================
# FUNCIONES AUXILIARES
# =========================

def punto_final_tabla(texto):
    if pd.isna(texto):
        return ""
    texto = str(texto).strip()
    if texto == "" or texto.lower() == "nan":
        return ""
    return texto if texto.endswith(".") else texto + "."


def texto(valor):
    if pd.isna(valor):
        return ""
    valor = str(valor).strip()
    if valor.lower() in ["nan", "nat", "none"]:
        return ""
    return valor


def fecha_o_nulo(valor):
    valor = texto(valor)
    if valor == "":
        return None
    fecha = pd.to_datetime(valor, errors="coerce", dayfirst=True)
    if pd.isna(fecha):
        return None
    return fecha.strftime("%Y-%m-%d")


def numero(valor):
    valor = texto(valor)
    if valor == "":
        return None
    valor = valor.replace(",", ".")
    try:
        f = float(valor)
    except ValueError:
        return None
    return int(f) if f.is_integer() else f


# =========================
# LEER EXCEL
# =========================

df = pd.read_excel(
    r"/home/dgth/SIRA/administrativos/data/Datos del DP.xlsx",
    dtype=str
)
df = df.fillna("")

print("Filas leídas:", len(df))


# =========================
# RECORRER FILAS
# =========================

for _, row in df.iterrows():

    # ---------- FUNCIONES ----------
    funciones = []
    for funcion in str(row["Funciones de la posición"]).split(".,"):
        funcion = funcion.strip().rstrip(".")
        if funcion and funcion.lower() != "nan":
            funciones.append({"Funcion": punto_final_tabla(funcion)})

    # ---------- CONOCIMIENTOS ----------
    conocimientos = []
    nombres_conoc = str(row["Conocimientos - Nombre"]).split("., ")
    niveles_conoc = str(row["Conocimientos - Nivel"]).split(", ")
    for i, nombre in enumerate(nombres_conoc):
        nombre = nombre.strip().rstrip(".")
        if nombre and nombre.lower() != "nan":
            nivel = niveles_conoc[i].strip() if i < len(niveles_conoc) else ""
            conocimientos.append({
                "Nombre": punto_final_tabla(nombre),
                "Nivel":  nivel
            })

    # ---------- RELACIONES EXTERNAS ----------
    relaciones_externas = []
    orgs_ext  = str(row["Relaciones externas - Organización"]).split(".,")
    mots_ext  = str(row["Relaciones externas - Motivo"]).split(".,")
    freqs_ext = str(row["Relaciones externas - Frecuencia"]).split(",")

    for i, org in enumerate(orgs_ext):
        org = org.strip().rstrip(".")

        # Solo se salta si está vacío o es nan
        if not org or org.lower() == "nan":
            continue

        motivo     = mots_ext[i].strip().rstrip(".") if i < len(mots_ext)  else ""
        frecuencia = freqs_ext[i].strip()            if i < len(freqs_ext) else ""

        # Normaliza "No aplica" en cualquiera de los 3 campos
        if org.lower() == "no aplica":
            org = "No aplica"
        if motivo.lower() == "no aplica":
            motivo = "No aplica"
        if frecuencia.lower() == "no aplica":
            frecuencia = "No aplica"

        relaciones_externas.append({
            "Nombre_o_tipo_de_organizacion": punto_final_tabla(org),
            "Motivo_de_contacto":            punto_final_tabla(motivo),
            "Frecuencia_de_contacto":        frecuencia
        })

    # ---------- RELACIONES INTERNAS ----------
    relaciones_internas = []
    unis_int  = str(row["Relaciones internas - Unidad"]).split(".,")
    mots_int  = str(row["Relaciones internas - Motivo"]).split(".,")
    freqs_int = str(row["Relaciones internas - Frecuencia"]).split(",")

    for i, unidad in enumerate(unis_int):
        unidad = unidad.strip().rstrip(".")

        if unidad.lower() == "no aplica":
            unidad = "No aplica"

        if unidad and unidad.lower() != "nan":
            motivo     = mots_int[i].strip().rstrip(".") if i < len(mots_int)  else ""
            frecuencia = freqs_int[i].strip()            if i < len(freqs_int) else ""

            if motivo.lower() == "no aplica":
                motivo = "No aplica"
            if frecuencia.lower() == "no aplica":
                frecuencia = "No aplica"

            relaciones_internas.append({
                "Unidad_Sub_Unidad":        punto_final_tabla(unidad),
                "Motivo_de_contacto_1":     punto_final_tabla(motivo),
                "Frecuencia_de_contacto_1": frecuencia
            })

    # ---------- PROFESIONES ----------
    profesiones = []
    for profesion in str(row["Profesion"]).split(","):
        profesion = profesion.strip()
        if profesion and profesion.lower() not in ["nan", "none", "nat"]:
            profesiones.append(profesion)

    # ---------- RECURSOS PC ----------
    recursos_pc = []
    for recurso_pc in str(row["Recursos del colaborador - PC"]).split(","):
        recurso_pc = recurso_pc.strip()
        if recurso_pc and recurso_pc.lower() not in ["nan", "none", "nat"]:
            recursos_pc.append(recurso_pc)

    # ---------- APLICACIONES ----------
    aplicaciones = []
    for aplicacion in str(row["Recursos del colaborador - Aplicaciones"]).split(","):
        aplicacion = aplicacion.strip()
        if aplicacion and aplicacion.lower() not in ["nan", "none", "nat"]:
            aplicaciones.append(aplicacion)

    # ---------- MEDIOS DE COMUNICACIÓN ----------
    medios_comunicacion = []
    for medio_comunicacion in str(row["Recursos del colaborador - Medios de comunicacion"]).split(","):
        medio_comunicacion = medio_comunicacion.strip()
        if medio_comunicacion and medio_comunicacion.lower() not in ["nan", "none", "nat"]:
            medios_comunicacion.append(medio_comunicacion)

    # ---------- EXPERIENCIA EN EL SECTOR ----------
    exp_sector = []
    nombres_sector     = str(row["Experiencia en el sector - Nombre"]).split(",")
    anios_sector       = str(row["Experiencia en el sector - Años"]).split(", ")
    importancia_sector = str(row["Experiencia en el sector - Importancia"]).split(", ")
    for i, nombre in enumerate(nombres_sector):
        nombre = nombre.strip()
        if nombre and nombre.lower() != "nan":
            anio        = anios_sector[i].strip()       if i < len(anios_sector)       else (anios_sector[0].strip()       if anios_sector       else "")
            importancia = importancia_sector[i].strip() if i < len(importancia_sector) else (importancia_sector[0].strip() if importancia_sector else "")
            exp_sector.append({
                "Nombre_sector":      nombre,
                "Anos_sector":        anio,
                "Importancia_sector": importancia
            })

    # ---------- EXPERIENCIA EN EL ÁREA ----------
    exp_area = []
    nombres_area     = str(row["Experiencia en el área - Nombre"]).split(",")
    anios_area       = str(row["Experiencia en el área - Años"]).split(", ")
    importancia_area = str(row["Experiencia en el área - Importancia"]).split(", ")
    for i, nombre in enumerate(nombres_area):
        nombre = nombre.strip()
        if nombre and nombre.lower() != "nan":
            anio        = anios_area[i].strip()       if i < len(anios_area)       else (anios_area[0].strip()       if anios_area       else "")
            importancia = importancia_area[i].strip() if i < len(importancia_area) else (importancia_area[0].strip() if importancia_area else "")
            exp_area.append({
                "Nombre_area":      nombre,
                "Anos_area":        anio,
                "Importancia_area": importancia
            })

    # ---------- EXPERIENCIA EN EL PUESTO ----------
    exp_puesto = []
    nombres_puesto     = str(row["Experiencia en el puesto - Nombre"]).split(",")
    anios_puesto       = str(row["Experiencia en el puesto - Años"]).split(", ")
    importancia_puesto = str(row["Experiencia en el puesto - Importancia"]).split(", ")
    for i, nombre in enumerate(nombres_puesto):
        nombre = nombre.strip()
        if nombre and nombre.lower() != "nan":
            anio        = anios_puesto[i].strip()       if i < len(anios_puesto)       else (anios_puesto[0].strip()       if anios_puesto       else "")
            importancia = importancia_puesto[i].strip() if i < len(importancia_puesto) else (importancia_puesto[0].strip() if importancia_puesto else "")
            exp_puesto.append({
                "Nombre_puesto":      nombre,
                "Anos_puesto":        anio,
                "Importancia_puesto": importancia
            })

    # ---------- PAYLOAD ----------
    payload = {
        "Codigo_de_la_posicion":        texto(row["Código de la posición"]),
        "Descripcion_de_la_posicion":   texto(row["Descripción de la posición"]),
        "Unidad":                       texto(row["Unidad"]),
        "Sub_Unidad":                   texto(row["Subunidad"]),
        "Seccion":                      texto(row["Sección"]),
        "Mision":                       texto(row["Misión de la posición"]),
        "Nivel_de_estudios":            texto(row["Nivel de estudios"]),
        "Requiere_titulo_licenciatura": texto(row["Requiere titulo licenciatura"]),
        "Requiere_colegiatura":         texto(row["Requiere colegiatura"]),
        "Especializacion":              texto(row["Especializacion"]),
        "Table::Funciones_de_la_posicion": funciones,
        "Table::Conocimientos":            conocimientos,
        "Table::Relaciones_externas":      relaciones_externas,
        "Table::Relaciones_internass":     relaciones_internas,
        "Profesion":                    profesiones,
        "PC":                           recursos_pc,
        "Otros_PC":                     texto(row["Recursos del colaborador - Otros PC"]),
        "Aplicaciones":                 aplicaciones,
        "Otros_Aplicaciones":           texto(row["Recursos del colaborador - Otros Aplicaciones"]),
        "Medios_de_comunicacion":       medios_comunicacion,
        "Otros_Medios_de_Comunicacion": texto(row["Recursos del colaborador - Otros Medios de comunicacion"]),
        "Nombre_sector":       texto(row["Experiencia en el sector - Nombre"]),
        "Anos_sector":         texto(row["Experiencia en el sector - Años"]),
        "Importancia_sector":  texto(row["Experiencia en el sector - Importancia"]),
        "Nombre_area":         texto(row["Experiencia en el área - Nombre"]),
        "Anos_area":           texto(row["Experiencia en el área - Años"]),
        "Importancia_area":    texto(row["Experiencia en el área - Importancia"]),
        "Nombre_puesto":       texto(row["Experiencia en el puesto - Nombre"]),
        "Anos_puesto":         texto(row["Experiencia en el puesto - Años"]),
        "Importancia_puesto":  texto(row["Experiencia en el puesto - Importancia"]),
        "Periodo_de_induccion_al_puesto": numero(row["Periodo induccion"]),
        "Vigencia_del_DP": fecha_o_nulo(row["Vigencia desde"]),
        "La_posicion_supervisara_personal": texto(row["Personas que supervisa"]),
        "Otros_profesion": texto(row["Otros profesion"])
    }

    # ---------- ENVÍO ----------
    print("Registro:", texto(row["Descripción de la posición"]))

    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(URL, data=data, headers=HEADERS, method="POST")

    try:
        with urllib.request.urlopen(req) as response:
            body = response.read().decode("utf-8")
            print(f"✅ Registro '{texto(row['Descripción de la posición'])}' creado correctamente")
            print(body)
    except urllib.error.HTTPError as e:
        print(f"❌ Error en '{texto(row['Descripción de la posición'])}'")
        print("HTTP", e.code)
        print("Respuesta:", e.read().decode("utf-8"))
        print("Payload enviado:", json.dumps(payload, ensure_ascii=False))