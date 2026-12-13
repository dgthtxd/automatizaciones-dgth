"""
main.py
Punto de entrada del proceso de alta en el ERP Centuria (PeopleSoft PUCP).

Uso:
    python main.py '<json_datos_persona>'

El JSON puede venir directamente del nodo n8n (campo "query") o como objeto plano.
"""

import sys
import traceback

# ── Módulos propios ───────────────────────────────────────────────────────────
import helpers_ps as ps
from config  import cargar_data, extraer_variables
from browser import crear_driver, iniciar_grabacion, finalizar_grabacion

import paso_01_login
import paso_02_datos_personales
import paso_03_contacto
import paso_04_pensiones
import paso_05_ingreso_empleado
import paso_06_relaciones_org
import paso_07_info_puesto
import paso_08_nomina
import paso_09_compensacion
import paso_10_final


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    # 1. Cargar y parsear el JSON
    data = cargar_data()
    vars_data = extraer_variables(data)

    # 2. Iniciar navegador
    driver, wait = crear_driver()

    # 3. Inyectar driver en helpers_ps (referencia global compartida por todos los pasos)
    ps.init(driver, wait)

    # 4. Construir nombre completo para el video (omite partes vacías)
    partes_nombre = [
        vars_data["primer_nombre"],
        vars_data["segundo_nombre"],
        vars_data["apellido_paterno"],
        vars_data["apellido_materno"],
    ]
    nombre_video = "_".join(p for p in partes_nombre if p) or "sin_nombre"

    # 5. Iniciar grabación de video
    hilo, detener, ruta_video, carpeta_frames = iniciar_grabacion(driver, nombre_video)

    try:
        # ── Paso 1: Login y navegación ────────────────────────────────────────
        paso_01_login.ejecutar(vars_data)

        # ── Paso 2: Datos personales ──────────────────────────────────────────
        paso_02_datos_personales.ejecutar(vars_data)

        # ── Paso 3: Contacto (dirección, teléfonos, correos) ──────────────────
        paso_03_contacto.ejecutar(vars_data)

        # ── Paso 4: Sistema de pensiones ──────────────────────────────────────
        paso_04_pensiones.ejecutar(vars_data)

        # ── Paso 5: Datos ingreso empleado ────────────────────────────────────
        paso_05_ingreso_empleado.ejecutar(vars_data)

        # ── Paso 6: Relaciones organizativas + Job Data ───────────────────────
        paso_06_relaciones_org.ejecutar(vars_data)

        # ── Paso 7: Información de puesto ─────────────────────────────────────
        paso_07_info_puesto.ejecutar(vars_data)

        # ── Paso 8: Nómina ────────────────────────────────────────────────────
        paso_08_nomina.ejecutar(vars_data)

        # ── Paso 9: Compensación ──────────────────────────────────────────────
        id_empleado, nombre_persona = paso_09_compensacion.ejecutar(vars_data)
        print(f"[INFO] ID de empleado extraido tras compensacion: {id_empleado}")
        print(f"[INFO] Nombre persona extraido tras compensacion: {nombre_persona}")

        # ── Paso 10: Guardar y cerrar ─────────────────────────────────────────
        paso_10_final.ejecutar(vars_data, id_empleado=id_empleado, nombre_persona=nombre_persona)

        print("[INFO] ✅ Proceso de alta completado exitosamente.")

    except Exception as e:
        print(f"[ERROR] Error inesperado durante el proceso de alta:", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

    finally:
        # Finalizar grabación y cerrar navegador
        finalizar_grabacion(hilo, detener, ruta_video, carpeta_frames)
        try:
            driver.quit()
            print("[INFO] Navegador cerrado.")
        except Exception:
            pass


if __name__ == "__main__":
    main()