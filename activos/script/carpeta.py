import os
import shutil
import glob

# Rutas
DATA_DIR   = "/home/dgth/activos/data"
SCRIPT_DIR = "/home/dgth/activos/script"

# Crear carpeta principal
ACTIVOS_DIR = os.path.join(DATA_DIR, "1. Activos")
os.makedirs(ACTIVOS_DIR, exist_ok=True)

# Definir estructura de subcarpetas y sus archivos correspondientes
estructura = {
    "activos_a_la_fecha":    "PUCADM008_1.xls",
    "bajas_fecha":           "DRH_BAJAS_*.xlsx",
    "dependientes":          "PUCADM009.xls",
    "contratos_registrados": "DRH_CONTRATOS_REGISTRADOS_*.xlsx",
    "genero_y_estado_civil": "DRH_DATOS_GENERO_EST_CIVL_*.xlsx",
    "posiciones_por_persona":"DRH_POSICIONES_POR_PERSONA_*.xlsx",
    "ingreso_a_procesos":    "DRH_ULT_FECHA_INGRESO_PROCESO_*.xlsx",
    "nacionalidad":          "PUC_PERSONAS_NACIONALIDAD_*.xlsx",
    "unidades_pucp":         "unidades_pucp-*"
}

# Crear subcarpetas y mover/copiar archivos
for carpeta, patron in estructura.items():
    ruta_carpeta = os.path.join(ACTIVOS_DIR, carpeta)
    os.makedirs(ruta_carpeta, exist_ok=True)
    print(f"📁 Creada carpeta: {carpeta}")

    if carpeta == "unidades_pucp":
        archivos = glob.glob(os.path.join(SCRIPT_DIR, patron))
        print(f"  🔍 Buscando en: {SCRIPT_DIR}/{patron}")
    else:
        archivos = glob.glob(os.path.join(DATA_DIR, patron))

    if not archivos:
        print(f"  ⚠️ No se encontraron archivos con patrón: {patron}")
    else:
        for archivo in archivos:
            nombre_archivo = os.path.basename(archivo)
            destino = os.path.join(ruta_carpeta, nombre_archivo)

            if carpeta == "unidades_pucp":
                shutil.copy2(archivo, destino)          # 👈 Copia (original intacto)
                print(f"  📋 Copiado: {nombre_archivo}")
            else:
                shutil.move(archivo, destino)           # 👈 Mueve
                print(f"  ✅ Movido: {nombre_archivo}")

print(f"\n🎉 Estructura creada en: {ACTIVOS_DIR}")
print(f"📂 En {DATA_DIR} ahora solo existe la carpeta '1. Activos'")