"""
paso_05_ingreso_empleado.py
Pestaña "Datos Ingreso Empleado":
  - Fecha efectiva, fecha ingreso PUCP, fecha proceso
"""

import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

import helpers_ps as ps
from utils import normalizar_fecha_peoplesoft_us


def ejecutar(vars_data):
    print("[INFO] Navegando a pestaña Datos Ingreso Empleado.")
    ps.asegurar_frame_target()

    tab_die = ps.wait.until(EC.presence_of_element_located((By.ID, "ICTAB_3")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tab_die)
    time.sleep(0.5)
    ps.driver.execute_script("arguments[0].style.border='4px solid orange';", tab_die)
    time.sleep(0.5)
    ps.driver.execute_script("""
        var tab = document.getElementById('ICTAB_3');
        if (tab) tab.focus();
        if (typeof submitAction_win0 === 'function') {
            submitAction_win0(document.win0, '#ICPanel3');
        } else if (tab) {
            tab.click();
        }
    """)
    time.sleep(3)
    ps.asegurar_frame_target()
    print("[INFO] En pestaña Datos Ingreso Empleado.")

    fecha_efectiva_limpia    = normalizar_fecha_peoplesoft_us(vars_data["fecha_efectiva"])
    fecha_ingreso_pucp_limpia = normalizar_fecha_peoplesoft_us(vars_data["fecha_ingreso_pucp"])
    fecha_proceso_limpia     = normalizar_fecha_peoplesoft_us(vars_data["fecha_proceso"])

    if fecha_efectiva_limpia:
        ps.escribir_campo_people_soft("QQ_INGRESO_EMP_EFFDT$0",  fecha_efectiva_limpia)
    if fecha_ingreso_pucp_limpia:
        ps.escribir_campo_people_soft("QQ_INGRESO_EMP_DATE1$0",  fecha_ingreso_pucp_limpia)
    if fecha_proceso_limpia:
        ps.escribir_campo_people_soft("QQ_INGRESO_EMP_DATE2$0",  fecha_proceso_limpia)

    print("[INFO] ✅ Paso 5 completado: datos ingreso empleado.")
