"""
paso_08_nomina.py
Módulo 8 – Nómina:
  - Completar campo Grupo de Pago (JOB_GP_PAYGROUP)
"""

import sys
import time

import helpers_ps as ps
from utils import limpiar


def ejecutar(vars_data):
    print("[INFO] Navegando a Módulo 8 - Nómina.")

    try:
        ps.click_tab_people_soft("ICTAB_3", "#ICPanel3", "Nómina")
    except Exception as e:
        print(f"[WARN] No se pudo navegar a Nómina: {e}", file=sys.stderr)

    gppago_limpio = limpiar(vars_data["gppago"])
    print(f"[INFO] Grupo de pago: '{gppago_limpio}'")

    if gppago_limpio:
        try:
            ps.escribir_campo_people_soft_robusto(
                "JOB_GP_PAYGROUP$30$$0",
                gppago_limpio,
                "Grupo de Pago / Nómina"
            )
        except Exception as e:
            print(f"[WARN] No se pudo completar Grupo de Pago: {e}", file=sys.stderr)
    else:
        print("[WARN] gppago vacío. No se completa JOB_GP_PAYGROUP$30$$0.", file=sys.stderr)

    print("[INFO] ✅ Paso 8 completado: nómina.")
