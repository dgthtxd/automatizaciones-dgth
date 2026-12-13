import os
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException

CENTURIA_USERNAME = os.environ["CENTURIA_USERNAME"]
CENTURIA_PASSWORD = os.environ["CENTURIA_PASSWORD"]

df_centuria = pd.read_csv("/home/dgth/marcaciones/data/centuria.txt", sep=";", encoding="utf-8-sig")
df_centuria["Fecha"] = pd.to_datetime(df_centuria["Fecha"], format="%d/%m/%Y")

fecha_min = df_centuria["Fecha"].min()
fecha_max = df_centuria["Fecha"].max()

dia_min  = str(fecha_min.day)
mes_min  = str(fecha_min.month - 1)
anio_min = str(fecha_min.year)

dia_max  = str(fecha_max.day)
mes_max  = str(fecha_max.month - 1)
anio_max = str(fecha_max.year)


def click_con_retry(driver, wait, locator, max_intentos=5, usar_js=True):
    """Hace click en un elemento con reintentos ante StaleElementReferenceException."""
    for intento in range(max_intentos):
        try:
            elemento = wait.until(EC.presence_of_element_located(locator))
            if usar_js:
                driver.execute_script("arguments[0].click();", elemento)
            else:
                wait.until(EC.element_to_be_clickable(locator)).click()
            return
        except StaleElementReferenceException:
            print(f"  [Stale] Reintentando click ({intento + 1}/{max_intentos})...")
            time.sleep(1)
    raise Exception(f"No se pudo hacer click en {locator} tras {max_intentos} intentos")


def main():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")

    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 60)

    try:
        # ── Login ──────────────────────────────────────────────────────────────
        driver.get("https://centuria.pucp.edu.pe/")
        time.sleep(2)

        wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "div.form-control.box-input.custom-dropdown")
        )).click()
        time.sleep(1)

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//li[.//span[text()='Centuria Recursos Humanos']]")
        )).click()
        time.sleep(1)

        wait.until(EC.presence_of_element_located((By.ID, "userid"))).send_keys(CENTURIA_USERNAME)
        driver.find_element(By.ID, "pwd").send_keys(CENTURIA_PASSWORD)
        time.sleep(1)

        boton_ingresar = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "button[type='submit'].btn-primary"))
        )
        driver.execute_script("arguments[0].click();", boton_ingresar)
        time.sleep(4)

        # ── Navegación al formulario ───────────────────────────────────────────
        wait.until(EC.element_to_be_clickable((By.ID, "pthnavbca_PORTAL_ROOT_OBJECT"))).click()
        time.sleep(1)

        wait.until(EC.element_to_be_clickable((By.ID, "fldra_HC_GLOBAL_PAYROLL"))).click()
        time.sleep(1)

        wait.until(EC.element_to_be_clickable((By.ID, "fldra_PUCP_ADM_ASIST_PERS"))).click()
        time.sleep(1)

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//a[@role='menuitem' and contains(@href, 'PUC_ADM_LOAD_ASIST.GBL')]")
        )).click()
        time.sleep(3)

        # ── Cambiar al iframe principal ────────────────────────────────────────
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
        time.sleep(2)

        wait.until(
            EC.presence_of_element_located((By.ID, "PUC_RUN_ADM010_RUN_CNTL_ID"))
        ).send_keys("IP2")

        click_con_retry(driver, wait, (By.CSS_SELECTOR, "[id='#ICSearch']"))
        time.sleep(2)

        # ── Fecha DESDE ────────────────────────────────────────────────────────
        wait.until(EC.element_to_be_clickable(
            (By.ID, "PUC_RUN_ADM010_FROM_DATE$prompt")
        )).click()
        time.sleep(1)

        Select(wait.until(EC.presence_of_element_located((By.ID, "PTMonth")))).select_by_value(mes_min)
        Select(driver.find_element(By.ID, "PTYear")).select_by_visible_text(anio_min)
        time.sleep(1)

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, f"//table[@id='bodyCalendar']//a[text()='{dia_min}']")
        )).click()
        time.sleep(1)

        # ── Fecha HASTA ────────────────────────────────────────────────────────
        wait.until(EC.element_to_be_clickable(
            (By.ID, "PUC_RUN_ADM010_TO_DATE$prompt")
        )).click()
        time.sleep(1)

        Select(wait.until(EC.presence_of_element_located((By.ID, "PTMonth")))).select_by_value(mes_max)
        Select(driver.find_element(By.ID, "PTYear")).select_by_visible_text(anio_max)
        time.sleep(1)

        wait.until(EC.element_to_be_clickable(
            (By.XPATH, f"//table[@id='bodyCalendar']//a[text()='{dia_max}']")
        )).click()
        time.sleep(1)

        # ── Eliminar archivo previo (opcional) ────────────────────────────────
        try:
            wait.until(EC.element_to_be_clickable((By.ID, "PUC_ASIST_WRK_ATTACHDELETE"))).click()
            time.sleep(2)
        except Exception:
            print("No hay archivo para eliminar")

        # ── Añadir archivo ────────────────────────────────────────────────────
        wait.until(EC.element_to_be_clickable((By.ID, "PUC_ASIST_WRK_ATTACHADD"))).click()
        time.sleep(3)

        # ── Buscar iframe del modal con input[type=file] ───────────────────────
        driver.switch_to.default_content()
        wait.until(lambda d: len(d.find_elements(By.TAG_NAME, "iframe")) > 1)
        time.sleep(2)

        file_input_found = False
        iframes = driver.find_elements(By.TAG_NAME, "iframe")

        for iframe in iframes:
            try:
                driver.switch_to.default_content()
                driver.switch_to.frame(iframe)
                if driver.find_elements(By.CSS_SELECTOR, "input[type='file']"):
                    file_input_found = True
                    break
            except Exception:
                continue

        if not file_input_found:
            raise Exception("No se encontró el input de archivo en ningún iframe")

        # ── Enviar ruta del archivo ───────────────────────────────────────────
        file_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']")))
        file_input.send_keys("/home/dgth/marcaciones/data/centuria.txt")
        time.sleep(2)

        # ── Click en Cargar ───────────────────────────────────────────────────
        upload_button = wait.until(EC.element_to_be_clickable((By.ID, "Upload")))
        driver.execute_script("arguments[0].click();", upload_button)
        time.sleep(5)

        # ── Volver al iframe principal ────────────────────────────────────────
        driver.switch_to.default_content()
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
        time.sleep(3)

        # ── Ejecutar proceso ──────────────────────────────────────────────────
        click_con_retry(driver, wait, (By.ID, "PRCSRQSTDLG_WRK_LOADPRCSRQSTDLGPB"))
        time.sleep(3)  # Esperar a que la página procese antes de buscar #ICSave

        # ── Aceptar (con retry ante stale) ────────────────────────────────────
        click_con_retry(driver, wait, (By.CSS_SELECTOR, "[id='#ICSave']"))
        time.sleep(2)

        print("Proceso Completado")

    except Exception as e:
        print(f"Error: {str(e)}")
        raise

    finally:
        driver.quit()


if __name__ == "__main__":
    main()