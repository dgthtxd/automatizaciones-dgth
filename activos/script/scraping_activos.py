#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
import glob
import pandas as pd
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
)

from webdriver_manager.chrome import ChromeDriverManager


# ============================================================
# CONFIG
# ============================================================

ACTIVOS_DIR = "/home/dgth/activos/data"
FOTOS_DIR = "/home/dgth/activos/fotos"
CREDENCIALES_CSV = "/home/dgth/activos/script/Credenciales.csv"

os.makedirs(ACTIVOS_DIR, exist_ok=True)
os.makedirs(FOTOS_DIR, exist_ok=True)

MAX_PHOTOS = 2
_photo_count = 0


# ============================================================
# DRIVER (HEADLESS + DESCARGAS)
# ============================================================

def build_driver() -> webdriver.Chrome:
    options = Options()

    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    prefs = {
        "download.default_directory": ACTIVOS_DIR,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    }
    options.add_experimental_option("prefs", prefs)

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    # Permitir descargas en headless (CDP)
    try:
        driver.execute_cdp_cmd(
            "Page.setDownloadBehavior",
            {"behavior": "allow", "downloadPath": ACTIVOS_DIR}
        )
    except Exception:
        try:
            driver.execute_cdp_cmd(
                "Browser.setDownloadBehavior",
                {"behavior": "allow", "downloadPath": ACTIVOS_DIR}
            )
        except Exception:
            pass

    return driver


def save_photo(driver: webdriver.Chrome, name: str):
    global _photo_count
    if _photo_count >= MAX_PHOTOS:
        return
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(FOTOS_DIR, f"{ts}_{name}.png")
    try:
        driver.save_screenshot(path)
        _photo_count += 1
        print(f"Foto guardada: {path}")
    except Exception as e:
        print("No se pudo guardar foto:", e)


# ============================================================
# HELPERS ROBUSTOS (IFRAMES / CLICK)
# ============================================================

def _dfs_switch_to_frame_containing(driver, by, value, max_depth=8, _depth=0):
    if _depth == 0:
        driver.switch_to.default_content()

    try:
        el = WebDriverWait(driver, 0.7).until(EC.presence_of_element_located((by, value)))
        return el
    except Exception:
        pass

    if _depth >= max_depth:
        return None

    frames = driver.find_elements(By.TAG_NAME, "iframe")
    for f in frames:
        try:
            driver.switch_to.default_content()
            driver.switch_to.frame(f)
            try:
                el = WebDriverWait(driver, 0.7).until(EC.presence_of_element_located((by, value)))
                return el
            except Exception:
                child = _dfs_switch_to_frame_containing(driver, by, value, max_depth, _depth + 1)
                if child is not None:
                    return child
        except StaleElementReferenceException:
            continue
        except Exception:
            continue

    driver.switch_to.default_content()
    return None


def find_clickable(driver, by, value, max_depth=8, timeout_each=10):
    start = time.time()
    while time.time() - start < timeout_each:
        el = _dfs_switch_to_frame_containing(driver, by, value, max_depth=max_depth)
        if el is not None:
            try:
                el_click = WebDriverWait(driver, 1.2).until(EC.element_to_be_clickable((by, value)))
                return el_click
            except Exception:
                pass
        time.sleep(0.2)
    return None


def click_js(driver, el):
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", el)


def click_curdate(driver):
    cur = find_clickable(driver, By.ID, "curdate", max_depth=8, timeout_each=10)
    if not cur:
        raise RuntimeError("No apareció el link de Fecha Actual (curdate).")
    click_js(driver, cur)
    driver.switch_to.default_content()


def must_get_select(driver, locator, desc="select", timeout=18, max_depth=8):
    el = find_clickable(driver, *locator, max_depth=max_depth, timeout_each=timeout)
    if not el:
        raise TimeoutException(f"No encontré {desc}: {locator}")
    tag = (el.tag_name or "").lower()
    if tag != "select":
        html = el.get_attribute("outerHTML") or ""
        raise TypeError(f"{desc} no es <select> (es <{tag}>). HTML: {html[:220]}...")
    return Select(el)


def click_search_jp(driver, runctl_input):
    candidatos = [
        (By.ID, "ICSearch"),
        (By.NAME, "ICSearch"),
        (By.CSS_SELECTOR, "#ICSearch"),
        (By.XPATH, "//input[contains(@id,'ICSearch') and (@type='button' or @type='submit')]"),
        (By.XPATH, "//a[contains(@id,'ICSearch')]"),
        (By.XPATH, "//input[(@type='button' or @type='submit') and (contains(@value,'Search') or contains(@value,'Buscar'))]"),
        (By.XPATH, "//button[contains(.,'Search') or contains(.,'Buscar')]"),
    ]
    for by, val in candidatos:
        el = find_clickable(driver, by, val, max_depth=9, timeout_each=6)
        if el:
            click_js(driver, el)
            return True

    try:
        runctl_input.send_keys(Keys.ENTER)
        return True
    except Exception:
        return False


def ps_set_checkbox(driver, id_base, desired=True, timeout=12, max_depth=8, max_clicks=3):
    candidatos = [
        (By.ID, id_base),
        (By.ID, f"{id_base}$0"),
        (By.XPATH, f"//input[@type='checkbox' and @id='{id_base}']"),
        (By.XPATH, f"//input[@type='checkbox' and starts-with(@id,'{id_base}')]"),
        (By.XPATH, f"//*[@role='checkbox' and (@id='{id_base}' or starts-with(@id,'{id_base}'))]"),
        (By.XPATH, f"//*[@role='checkbox' and descendant::input[@type='checkbox' and starts-with(@id,'{id_base}')]]"),
    ]

    el = None
    for by, val in candidatos:
        el = find_clickable(driver, by, val, max_depth=max_depth, timeout_each=timeout)
        if el:
            break
    if not el:
        raise RuntimeError(f"No encontré checkbox '{id_base}' (ni variantes).")

    def get_state(e):
        tag = (e.tag_name or "").lower()
        if tag == "input" and (e.get_attribute("type") or "").lower() == "checkbox":
            try:
                return e.is_selected()
            except Exception:
                return None
        aria = e.get_attribute("aria-checked")
        if aria in ("true", "false"):
            return (aria == "true")
        try:
            inner = e.find_element(By.XPATH, ".//input[@type='checkbox']")
            return inner.is_selected()
        except Exception:
            return None

    for _ in range(max_clicks):
        state = get_state(el)
        if state == desired:
            return True
        click_js(driver, el)
        time.sleep(0.25)

    try:
        inner = el if (el.tag_name.lower() == "input") else el.find_element(By.XPATH, ".//input[@type='checkbox']")
        driver.execute_script(
            "arguments[0].checked = arguments[1]; arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
            inner, desired
        )
        time.sleep(0.2)
        return get_state(el) == desired
    except Exception:
        return False


def click_accept_process_request(driver):
    candidatos = [
        (By.ID, "ICSave"),
        (By.ID, "ICOK"),
        (By.NAME, "ICSave"),
        (By.NAME, "ICOK"),
        (By.CSS_SELECTOR, "#ICSave"),
        (By.CSS_SELECTOR, "#ICOK"),
        (By.XPATH, "//input[(@type='button' or @type='submit') and (contains(@value,'OK') or contains(@value,'Aceptar') or contains(@value,'Accept') or contains(@value,'Submit'))]"),
        (By.XPATH, "//button[contains(.,'OK') or contains(.,'Aceptar') or contains(.,'Accept') or contains(.,'Submit')]"),
    ]
    for by, val in candidatos:
        el = find_clickable(driver, by, val, max_depth=9, timeout_each=7)
        if el:
            click_js(driver, el)
            return True
    return False


# ============================================================
# DESCARGAS
# ============================================================

def wait_download(prefix: str, timeout=240, since_ts=None, allow_fallback_latest=False):
    end = time.time() + timeout
    while time.time() < end:
        files = [
            f for f in glob.glob(os.path.join(ACTIVOS_DIR, f"{prefix}*.xls*"))
            if not f.lower().endswith(".crdownload")
        ]
        if files:
            files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            if since_ts is None:
                return files[0]
            for f in files:
                if os.path.getmtime(f) >= since_ts - 2:
                    return f
        time.sleep(1)

    if allow_fallback_latest:
        all_files = [
            f for f in glob.glob(os.path.join(ACTIVOS_DIR, "*.xls*"))
            if not f.lower().endswith(".crdownload")
        ]
        if all_files:
            all_files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            if since_ts is None:
                return all_files[0]
            for f in all_files:
                if os.path.getmtime(f) >= since_ts - 2:
                    return f

    return None


# ============================================================
# QUERIES
# ============================================================

def process_generic_query(driver):
    time.sleep(1)

    # Excel por ID estándar
    excel = find_clickable(driver, By.ID, "ICExcel", max_depth=9, timeout_each=10)
    if excel:
        click_js(driver, excel)
        return True

    # Descarga por enlace URL$
    url = find_clickable(driver, By.XPATH, "//a[starts-with(@id,'URL$')]", max_depth=9, timeout_each=10)
    if url:
        href = url.get_attribute("href")
        if href:
            driver.get(href)
            return True

    return False


def _find_by_weird_id(driver, weird_id, timeout_each=10):
    """
    Para IDs con caracteres raros (ej: '#ICQryDownloadExcelFrmPrompt').
    By.ID suele funcionar, pero además probamos XPath y CSS seguro.
    """
    # 1) By.ID directo
    el = find_clickable(driver, By.ID, weird_id, max_depth=9, timeout_each=timeout_each)
    if el:
        return el

    # 2) XPath por id exacto
    el = find_clickable(driver, By.XPATH, f"//*[@id='{weird_id}']", max_depth=9, timeout_each=timeout_each)
    if el:
        return el

    # 3) CSS attribute selector (evita escape de #)
    el = find_clickable(driver, By.CSS_SELECTOR, f"[id='{weird_id}']", max_depth=9, timeout_each=timeout_each)
    if el:
        return el

    # 4) Último recurso: botón por su value visible
    el = find_clickable(
        driver,
        By.XPATH,
        "//input[(@type='button' or @type='submit') and "
        "(contains(@value,'Ver Resultado') or contains(@value,'View Results'))]",
        max_depth=9,
        timeout_each=timeout_each
    )
    return el


def process_effdt_query(driver):
    """
    Flujo para queries que piden 'Fecha Efectiva' (prompt EFFDT):
      1) click calendario  InputKeys_EFFDT$prompt$img
      2) click 'Fecha Actual' (curdate)
      3) click 'Ver Resultado' (#ICQryDownloadExcelFrmPrompt)
      4) descargar por ICExcel o URL$

    Aplica a: DRH_POSICIONES_POR_PERSONA y DRH_BAJAS
    """
    time.sleep(1)

    # 1) Calendario
    cal = find_clickable(driver, By.ID, "InputKeys_EFFDT$prompt$img", max_depth=9, timeout_each=15)
    if not cal:
        # fallback: a veces el clickable es el <a> y no el <img>
        cal = find_clickable(driver, By.ID, "InputKeys_EFFDT$prompt", max_depth=9, timeout_each=10)
    if not cal:
        return False
    click_js(driver, cal)

    # 2) Fecha Actual
    click_curdate(driver)
    time.sleep(1)

    # 3) Ver Resultado (id = "#ICQryDownloadExcelFrmPrompt")
    ver = _find_by_weird_id(driver, "#ICQryDownloadExcelFrmPrompt", timeout_each=15)
    if not ver:
        return False
    click_js(driver, ver)
    time.sleep(2)

    # 4) Descargar (Excel / URL$)
    excel = find_clickable(driver, By.ID, "ICExcel", max_depth=9, timeout_each=15)
    if excel:
        click_js(driver, excel)
        return True

    url = find_clickable(driver, By.XPATH, "//a[starts-with(@id,'URL$')]", max_depth=9, timeout_each=15)
    if url:
        href = url.get_attribute("href")
        if href:
            driver.get(href)
            return True

    return False


# Alias por compatibilidad con el nombre anterior
process_posiciones_por_persona = process_effdt_query


# ============================================================
# MAIN
# ============================================================

def main():
    SCRIPT_START_TS = time.time()
    driver = build_driver()

    try:
        # 0) LOGIN CENTURIA
        usuario = os.getenv("CENTURIA_USERNAME")
        contrasena = os.getenv("CENTURIA_PASSWORD")

        if not usuario or not contrasena:
            raise ValueError(
                "No se encontraron las variables CENTURIA_USERNAME o CENTURIA_PASSWORD"
            )

        driver.get("https://centuria.pucp.edu.pe/")
        time.sleep(2)

        dropdown = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "div.selected"))
        )
        dropdown.click()

        dropdown_option = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//li[.//span[normalize-space()='Centuria Recursos Humanos']]")
            )
        )
        dropdown_option.click()

        # Ingresar usuario
        input_usuario = driver.find_element(By.ID, "userid")
        input_usuario.click()
        input_usuario.clear()
        input_usuario.send_keys(usuario)

        # Ingresar contraseña
        input_contrasena = driver.find_element(By.ID, "pwd")
        input_contrasena.click()
        input_contrasena.clear()
        input_contrasena.send_keys(contrasena)

        time.sleep(1)

        # Click en Ingresar
        boton_iniciar_sesion = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
        boton_iniciar_sesion.click()

        time.sleep(6)
        save_photo(driver, "01_post_login")

        # 1) JP (PUCADM008)
        url_jp = (
            "https://drh.pucp.edu.pe/psp/HR91PRD/EMPLOYEE/HRMS/c/"
            "PUC_MENU_ADM.PUC_RUN_PUCADM008.GBL?"
            "FolderPath=PORTAL_ROOT_OBJECT.HC_WORKFORCE_ADMINISTRATION.HC_WORKFORCE_INFO."
            "HC_JOB_REPORTS.PUC_RUN_PUCADM008_GBL&IsFolder=false&IgnoreParamTempl=FolderPath%2cIsFolder"
        )
        driver.get(url_jp)
        time.sleep(2)

        inp = find_clickable(driver, By.ID, "PUC_RUN_ADM008_RUN_CNTL_ID", max_depth=9, timeout_each=18)
        if not inp:
            raise RuntimeError("No encontré PUC_RUN_ADM008_RUN_CNTL_ID")
        inp.clear()
        inp.send_keys("Jc")

        if not click_search_jp(driver, inp):
            raise RuntimeError(f"No pude ejecutar SEARCH en Jc. URL={driver.current_url} | TITLE={driver.title}")
        time.sleep(3)

        ok1 = ps_set_checkbox(driver, "PUC_RUN_ADM008_FLAG", True)
        ok2 = ps_set_checkbox(driver, "PUC_RUN_ADM008_FLAG1", False)
        print("Checkbox Activos OK:", ok1, "| Checkbox Histórico OK:", ok2)

        cal_icon = find_clickable(driver, By.ID, "PUC_RUN_ADM008_PROCESS_DATE$prompt$img", max_depth=9, timeout_each=18)
        if not cal_icon:
            raise RuntimeError("No encontré calendario de PUC_RUN_ADM008_PROCESS_DATE")
        click_js(driver, cal_icon)
        click_curdate(driver)

        ejec = find_clickable(driver, By.ID, "PRCSRQSTDLG_WRK_LOADPRCSRQSTDLGPB", max_depth=9, timeout_each=18)
        if not ejec:
            raise RuntimeError("No encontré botón Ejecutar (LOADPRCSRQSTDLGPB)")
        click_js(driver, ejec)
        time.sleep(1)

        server_sel = must_get_select(driver, (By.ID, "PRCSRQSTDLG_WRK_SERVERNAME"), desc="Servidor", timeout=18, max_depth=9)
        server_sel.select_by_visible_text("PSNT")

        format_sel = must_get_select(driver, (By.ID, "PRCSRQSTDLG_WRK_OUTDESTFORMAT$0"), desc="Formato salida", timeout=18, max_depth=9)
        format_sel.select_by_visible_text("XLS")

        if not click_accept_process_request(driver):
            raise RuntimeError("No encontré botón Aceptar/OK en Process Request")

        monitor = find_clickable(driver, By.ID, "PRCSRQSTDLG_WRK_LOADPRCSMONITORPB", max_depth=9, timeout_each=22)
        if not monitor:
            raise RuntimeError("No encontré link a Process Monitor")
        click_js(driver, monitor)
        time.sleep(2)

        end_wait = time.time() + 240
        while True:
            if time.time() > end_wait:
                raise TimeoutException("Timeout esperando Correcto/Enviado en Process Monitor")

            refresh = find_clickable(driver, By.ID, "REFRESH_BTN", max_depth=9, timeout_each=18)
            if refresh:
                click_js(driver, refresh)
            time.sleep(4)

            run_status_el = find_clickable(driver, By.ID, "PMN_PRCSLIST_RUNSTATUSDESCR$0", max_depth=9, timeout_each=7)
            dist_status_el = find_clickable(driver, By.ID, "PMN_PRCSLIST_DISTSTATUS$0", max_depth=9, timeout_each=7)
            run_status = run_status_el.text.strip() if run_status_el else ""
            dist_status = dist_status_el.text.strip() if dist_status_el else ""

            print("Estado:", run_status, "| Distribución:", dist_status)

            if run_status == "Correcto" and dist_status == "Enviado":
                save_photo(driver, "02_jp_correcto_enviado")

                detalle = find_clickable(driver, By.XPATH, "//a[starts-with(@id,'PRCSDETAIL_BTN$')]", max_depth=9, timeout_each=18)
                if not detalle:
                    raise RuntimeError("No encontré PRCSDETAIL_BTN$")
                driver.execute_script("arguments[0].scrollIntoView(true);", detalle)
                click_js(driver, detalle)
                break

        registro = find_clickable(driver, By.ID, "PMN_DERIVED_INDEX_BTN", max_depth=9, timeout_each=18)
        if not registro:
            raise RuntimeError("No encontré PMN_DERIVED_INDEX_BTN")
        click_js(driver, registro)

        archivo = find_clickable(driver, By.ID, "URL$2", max_depth=9, timeout_each=22)
        if not archivo:
            raise RuntimeError("No encontré URL$2 para descargar Jc")
        href = archivo.get_attribute("href")
        if not href:
            raise RuntimeError("URL$2 no tiene href")
        driver.get(href)

        jp_file = wait_download("PUCADM008_1", timeout=240, since_ts=SCRIPT_START_TS)
        print("JP descargado:", jp_file if jp_file else "NO APARECIÓ")

        # 2) QUERIES
        #    (nombre, url, prefijo_archivo, requiere_fecha_efectiva)
        queries = [
            ("PUC_PERSONAS_NACIONALIDAD",
             "https://drh.pucp.edu.pe/psc/HR91PRD_newwin/EMPLOYEE/HRMS/q/?ICAction=ICQryNameExcelURL=PUBLIC.PUC_PERSONAS_NACIONALIDAD",
             "PUC_PERSONAS_NACIONALIDAD", False),

            ("DRH_POSICIONES_POR_PERSONA",
             "https://drh.pucp.edu.pe/psc/HR91PRD_newwin/EMPLOYEE/HRMS/q/?ICAction=ICQryNameExcelURL=PUBLIC.DRH_POSICIONES_POR_PERSONA",
             "DRH_POSICIONES_POR_PERSONA", True),

            ("DRH_CONTRATOS_REGISTRADOS",
             "https://drh.pucp.edu.pe/psc/HR91PRD_newwin/EMPLOYEE/HRMS/q/?ICAction=ICQryNameExcelURL=PUBLIC.DRH_CONTRATOS_REGISTRADOS",
             "DRH_CONTRATOS_REGISTRADOS", False),

            ("DRH_DATOS_GENERO_EST_CIVL",
             "https://drh.pucp.edu.pe/psc/HR91PRD_newwin/EMPLOYEE/HRMS/q/?ICAction=ICQryNameExcelURL=PUBLIC.DRH_DATOS_GENERO_EST_CIVL",
             "DRH_DATOS_GENERO_EST_CIVL", False),

            ("DRH_ULT_FECHA_INGRESO_PROCESO",
             "https://drh.pucp.edu.pe/psc/HR91PRD_newwin/EMPLOYEE/HRMS/q/?ICAction=ICQryNameExcelURL=PUBLIC.DRH_ULT_FECHA_INGRESO_PROCESO",
             "DRH_ULT_FECHA_INGRESO_PROCESO", False),

            # ===== NUEVO: DRH_BAJAS (mismo flujo que POSICIONES_POR_PERSONA) =====
            ("DRH_BAJAS",
             "https://drh.pucp.edu.pe/psc/HR91PRD_newwin/EMPLOYEE/HRMS/q/?ICAction=ICQryNameExcelURL=PUBLIC.DRH_BAJAS",
             "DRH_BAJAS", True),
        ]

        for name, qurl, prefix, needs_effdt in queries:
            print(f"\nProcesando {name} ...")
            t0 = time.time()

            driver.get(qurl)
            time.sleep(2)

            if needs_effdt:
                ok = process_effdt_query(driver)
                print(f"{name} (EFFDT) -> intento descarga:", ok)
                f = wait_download(prefix, timeout=480, since_ts=t0, allow_fallback_latest=True)
            else:
                ok = process_generic_query(driver)
                f = wait_download(prefix, timeout=240, since_ts=t0, allow_fallback_latest=False)

            print(f"{name} descargado:", f if f else "NO APARECIÓ")

        # 3) SEGUNDO JP (PUCADM009)
        print("\n=== Procesando segundo JP (PUCADM009) ===")
        url_jp2 = (
            "https://drh.pucp.edu.pe/psp/HR91PRD/EMPLOYEE/HRMS/c/PUC_MENU_ADM.PUC_RUN_PUCADM009.GBL?"
            "FolderPath=PORTAL_ROOT_OBJECT.HC_WORKFORCE_ADMINISTRATION.CO_PERSONAL_INFORMATION."
            "HC_PERSONAL_RELATIONSHIP.PUC_ADM_INFORMES.PUC_RUN_PUCADM009_GBL&IsFolder=false&"
            "IgnoreParamTempl=FolderPath%2cIsFolder"
        )
        driver.get(url_jp2)
        time.sleep(2)

        inp2 = find_clickable(driver, By.ID, "PUC_RUN_ADM009_RUN_CNTL_ID", max_depth=9, timeout_each=18)
        if not inp2:
            raise RuntimeError("No encontré PUC_RUN_ADM009_RUN_CNTL_ID")
        inp2.clear()
        inp2.send_keys("Jc")

        if not click_search_jp(driver, inp2):
            raise RuntimeError(f"No pude ejecutar SEARCH en Jc (PUCADM009). URL={driver.current_url}")
        time.sleep(3)

        cal_icon2 = find_clickable(driver, By.ID, "PUC_RUN_ADM009_PROCESS_DATE$prompt$img", max_depth=9, timeout_each=18)
        if not cal_icon2:
            raise RuntimeError("No encontré calendario de PUC_RUN_ADM009_PROCESS_DATE")
        click_js(driver, cal_icon2)
        click_curdate(driver)

        ejec2 = find_clickable(driver, By.ID, "PRCSRQSTDLG_WRK_LOADPRCSRQSTDLGPB", max_depth=9, timeout_each=18)
        if not ejec2:
            raise RuntimeError("No encontré botón Ejecutar (LOADPRCSRQSTDLGPB) para PUCADM009")
        click_js(driver, ejec2)
        time.sleep(1)

        if not click_accept_process_request(driver):
            raise RuntimeError("No encontré botón Aceptar/OK en Process Request (PUCADM009)")

        monitor2 = find_clickable(driver, By.ID, "PRCSRQSTDLG_WRK_LOADPRCSMONITORPB", max_depth=9, timeout_each=22)
        if not monitor2:
            raise RuntimeError("No encontré link a Process Monitor (PUCADM009)")
        click_js(driver, monitor2)
        time.sleep(2)

        end_wait2 = time.time() + 240
        while True:
            if time.time() > end_wait2:
                raise TimeoutException("Timeout esperando Correcto/Enviado en Process Monitor (PUCADM009)")

            refresh2 = find_clickable(driver, By.ID, "REFRESH_BTN", max_depth=9, timeout_each=18)
            if refresh2:
                click_js(driver, refresh2)
            time.sleep(4)

            run_status_el2 = find_clickable(driver, By.ID, "PMN_PRCSLIST_RUNSTATUSDESCR$0", max_depth=9, timeout_each=7)
            dist_status_el2 = find_clickable(driver, By.ID, "PMN_PRCSLIST_DISTSTATUS$0", max_depth=9, timeout_each=7)
            run_status2 = run_status_el2.text.strip() if run_status_el2 else ""
            dist_status2 = dist_status_el2.text.strip() if dist_status_el2 else ""

            print("Estado PUCADM009:", run_status2, "| Distribución:", dist_status2)

            if run_status2 == "Correcto" and dist_status2 == "Enviado":
                detalle2 = find_clickable(driver, By.XPATH, "//a[starts-with(@id,'PRCSDETAIL_BTN$')]", max_depth=9, timeout_each=18)
                if not detalle2:
                    raise RuntimeError("No encontré PRCSDETAIL_BTN$ (PUCADM009)")
                driver.execute_script("arguments[0].scrollIntoView(true);", detalle2)
                click_js(driver, detalle2)
                break

        registro2 = find_clickable(driver, By.ID, "PMN_DERIVED_INDEX_BTN", max_depth=9, timeout_each=18)
        if not registro2:
            raise RuntimeError("No encontré PMN_DERIVED_INDEX_BTN (PUCADM009)")
        click_js(driver, registro2)

        archivo2 = find_clickable(driver, By.ID, "URL$2", max_depth=9, timeout_each=22)
        if not archivo2:
            raise RuntimeError("No encontré URL$2 para descargar PUCADM009")
        href2 = archivo2.get_attribute("href")
        if not href2:
            raise RuntimeError("URL$2 no tiene href (PUCADM009)")
        driver.get(href2)

        jp2_file = wait_download("PUCADM009", timeout=240, since_ts=SCRIPT_START_TS)
        print("JP2 (PUCADM009) descargado:", jp2_file if jp2_file else "NO APARECIÓ")

        print("\n=== Finalizado ===")
        print("Archivos en:", ACTIVOS_DIR)
        print("Fotos en:", FOTOS_DIR)

    finally:
        try:
            driver.quit()
        except Exception:
            pass


if __name__ == "__main__":
    main()