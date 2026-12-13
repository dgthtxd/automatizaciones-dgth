"""
config.py
Recibe el JSON enviado por n8n como argumento de línea de comandos,
extrae todas las variables del proceso y resuelve el código de país de origen.
"""

import sys
import json

from utils import limpiar, normalizar_texto, normalizar_fecha
from mapas import MAPA_PAISES


# ══════════════════════════════════════════════════════════════════════════════
# RECEPCIÓN DEL JSON DESDE n8n
# ══════════════════════════════════════════════════════════════════════════════
def cargar_data():
    try:
        data = json.loads(sys.argv[1])
        if isinstance(data, dict) and "query" in data:
            data = data["query"]
        return data
    except (IndexError, json.JSONDecodeError) as e:
        print(f"[ERROR] No se recibió JSON válido: {e}", file=sys.stderr)
        sys.exit(1)


# ══════════════════════════════════════════════════════════════════════════════
# RESOLUCIÓN DE CÓDIGO DE PAÍS
# ══════════════════════════════════════════════════════════════════════════════
def obtener_codigo_pais(valor):
    valor_limpio = limpiar(valor)
    if not valor_limpio:
        return ""
    valor_normalizado = normalizar_texto(valor_limpio)
    if valor_normalizado in MAPA_PAISES:
        return valor_normalizado
    for codigo, descripcion in MAPA_PAISES.items():
        if normalizar_texto(descripcion) == valor_normalizado:
            return codigo
    print(f"[WARN] País no reconocido en diccionario: {valor}", file=sys.stderr)
    return valor_limpio


# ══════════════════════════════════════════════════════════════════════════════
# EXTRACCIÓN Y NORMALIZACIÓN DE TODAS LAS VARIABLES
# ══════════════════════════════════════════════════════════════════════════════
def extraer_variables(data):
    v = {}

    # Datos personales
    v["prefijo"]               = limpiar(data.get("prefijo", ""))
    v["primer_nombre"]         = limpiar(data.get("primer_nombre", ""))
    v["segundo_nombre"]        = limpiar(data.get("segundo_nombre", ""))
    v["apellido_paterno"]      = limpiar(data.get("apellido_paterno", ""))
    v["apellido_materno"]      = limpiar(data.get("apellido_materno", ""))
    v["pais_origen"]           = obtener_codigo_pais(data.get("pais_origen", ""))
    v["departamento"]          = limpiar(data.get("departamento", ""))
    v["ubigeo"]                = limpiar(data.get("ubigeo", ""))
    v["sexo"]                  = limpiar(data.get("sexo", ""))
    v["ultimo_nivel_estudios"] = limpiar(data.get("ultimo_nivel_estudios", ""))
    v["estado_civil"]          = limpiar(data.get("estado_civil", ""))
    v["codigo_idioma"]         = limpiar(data.get("codigo_idioma", ""))
    v["dni"]                   = limpiar(data.get("dni", ""))
    v["tipo_documento"]        = limpiar(data.get("tipo_documento", ""))
    v["cuspp"]                 = limpiar(data.get("cuspp", ""))
    v["id_pucp"]               = limpiar(data.get("id_pucp", ""))

    # Dirección
    v["tipo_via"]          = limpiar(data.get("tipo_via", ""))
    v["nombre_via"]        = limpiar(data.get("nombre_via", ""))
    v["numero_via"]        = limpiar(data.get("numero_via", ""))
    v["numero_dpto"]       = limpiar(data.get("numero_dpto", ""))
    v["interior"]          = limpiar(data.get("interior", ""))
    v["manzana"]           = limpiar(data.get("manzana", ""))
    v["lote"]              = limpiar(data.get("lote", ""))
    v["km"]                = limpiar(data.get("km", ""))
    v["zona"]              = limpiar(data.get("zona", ""))
    v["nombre_zona"]       = limpiar(data.get("nombre_zona", ""))
    v["departamento_zona"] = limpiar(data.get("departamento_zona", ""))
    v["ubigeo_zona"]       = limpiar(data.get("ubigeo_zona", ""))
    v["referencia"]        = limpiar(data.get("referencia", ""))

    # Contacto
    v["telefono1"]          = limpiar(data.get("telefono1", ""))
    v["telefono2"]          = limpiar(data.get("telefono2", ""))
    v["correo_pucp"]        = limpiar(data.get("correo_pucp", ""))
    v["correo_particular"]  = limpiar(data.get("correo_particular", ""))

    # Pensiones y afiliación
    v["sistema_pensionario"]       = limpiar(data.get("sistema_pensionario", ""))
    v["se_encuentra_afiliado_spp"] = limpiar(data.get("se_encuentra_afiliado_spp", ""))
    v["sistema_desea_inscrito"]    = limpiar(data.get("sistema_desea_inscrito", ""))
    v["se_encuentra_afiliado"]     = limpiar(data.get("se_encuentra_afiliado", ""))

    # Job data / posición
    v["posicion"]    = limpiar(data.get("posicion", ""))
    v["controlable"] = limpiar(data.get("controlable", ""))
    v["gppago"]      = limpiar(data.get("gppago", ""))
    v["tipo_puesto"] = limpiar(data.get("tipo_puesto", ""))
    v["tipo_ingreso"] = limpiar(data.get("tipo_ingreso", ""))

    # Chartfields
    v["chartfield_unidad"]       = limpiar(data.get("chartfield_unidad", ""))
    v["chartfield_actividad"]    = limpiar(data.get("chartfield_actividad", ""))
    v["chartfield_sede"]         = limpiar(data.get("chartfield_sede", ""))
    v["chartfield_referencia"]   = limpiar(data.get("chartfield_referencia", ""))
    v["chartfield_linea_accion"] = limpiar(data.get("chartfield_linea_accion", ""))

    # Compensación / pagos
    v["basico"]             = limpiar(data.get("basico", ""))
    v["asignacion_familiar"]= limpiar(data.get("asignacion_familiar", ""))
    v["concepto_pago"]      = limpiar(data.get("concepto_pago", ""))
    v["importe_pago"]       = limpiar(data.get("importe_pago", ""))
    v["codigo_pago"]        = limpiar(data.get("codigo_pago", ""))

    # Cuenta bancaria
    v["pais"]        = limpiar(data.get("pais", ""))
    v["tipo_cuenta"] = limpiar(data.get("tipo_cuenta", ""))
    v["banco"]       = limpiar(data.get("banco", ""))
    v["cuenta"]      = limpiar(data.get("cuenta", ""))
    v["tenom"]       = limpiar(data.get("tenom", ""))
    v["plantilla"]   = limpiar(data.get("plantilla", ""))
    v["banco_cts"]   = limpiar(data.get("banco_cts", ""))
    v["moneda"]      = limpiar(data.get("moneda", ""))

    # Fechas (normalizadas a DD/MM/YYYY)
    v["fecha_nacimiento"]        = normalizar_fecha(data.get("fecha_nacimiento", ""))
    v["fecha_ingreso"]           = normalizar_fecha(data.get("fecha_ingreso", ""))
    v["fecha_inscripcion"]       = normalizar_fecha(data.get("fecha_inscripcion", ""))
    v["fecha_efectiva"]          = normalizar_fecha(data.get("fecha_efectiva", ""))
    v["fecha_ingreso_pucp"]      = normalizar_fecha(data.get("fecha_ingreso_pucp", ""))
    v["fecha_proceso"]           = normalizar_fecha(data.get("fecha_proceso", ""))
    v["fecha_efectiva_posicion"] = normalizar_fecha(data.get("fecha_efectiva_posicion", ""))
    v["fecha_efectiva_cuenta"]   = normalizar_fecha(data.get("fecha_efectiva_cuenta", ""))
    v["fecha_fin"]               = normalizar_fecha(data.get("fecha_fin", ""))

    return v
