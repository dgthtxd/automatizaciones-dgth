#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import time
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# ── Configuración ─────────────────────────────────────────────────────────────
EMAIL        = os.environ["PBI_EMAIL"]
PASSWORD     = os.environ["PBI_PASSWORD"]
RUTA_CARPETA = "/home/dgth/activos/data/1. Activos"
URL = (
    "https://app.powerbi.com/groups/96bf9573-32a4-44f6-9e62-5548e10b0704"
    "/lakehouses/36fd0623-cfec-4a5f-abd2-ebafaa7a1271"
    "?experience=power-bi&selectedPath=dbo%2Factivos_a_la_fecha"
)


def login(driver, email, password):
    print("📧 Ingresando email...")
    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.ID, "email"))
    ).send_keys(email)
    time.sleep(0.5)
    driver.find_element(By.ID, "submitBtn").click()
    time.sleep(3)

    print("🔑 Ingresando contraseña...")
    WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.ID, "i0118"))
    ).send_keys(password)
    time.sleep(0.5)
    driver.find_element(By.ID, "idSIButton9").click()
    time.sleep(5)

    # "¿Mantener sesión?" → No
    try:
        WebDriverWait(driver, 8).until(
            EC.element_to_be_clickable((By.ID, "idBtn_Back"))
        ).click()
        print("✅ No mantener sesión")
        time.sleep(3)
    except Exception:
        print("⚠️ Sin diálogo de sesión persistente")

    # "Usar otra cuenta"
    try:
        WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.ID, "cancelLink"))
        ).click()
        print("✅ Usar otra cuenta")
        time.sleep(2)
    except Exception:
        pass

    # Seleccionar tile de cuenta
    print("👤 Seleccionando cuenta...")
    try:
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((
                By.CSS_SELECTOR,
                f"div[data-test-id='{email}']"
            ))
        ).click()
        print("✅ Cuenta seleccionada")
        time.sleep(3)
    except Exception:
        print("⚠️ No apareció el tile de cuenta, continuando...")


def main():

    if not os.path.exists(RUTA_CARPETA):
        raise FileNotFoundError(f"❌ La carpeta no existe: {RUTA_CARPETA}")
    print(f"✅ Carpeta verificada: {RUTA_CARPETA}")

    options = Options()
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-extensions")
    options.add_argument("--remote-debugging-port=9222")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    try:
        print("\n🌐 Abriendo Power BI...")
        driver.get(URL)
        time.sleep(5)

        login(driver, EMAIL, PASSWORD)

        print("⏳ Esperando que cargue la interfaz (15 s)...")
        time.sleep(15)

        print("🔄 Cambiando al iframe del Lakehouse...")
        iframe = WebDriverWait(driver, 60).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-testid='iframe-page-lakehouse']")
            )
        )
        driver.switch_to.frame(iframe)
        print("✅ Dentro del iframe")
        time.sleep(2)

        # ── Buscar carpeta 'Files' con scroll ─────────────────────────────────
        print("📁 Buscando carpeta 'Files'...")
        scroll_container = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div[role='none'][style*='overflow: auto']")
            )
        )

        files_element = None
        for intento in range(30):
            print(f"📜 Scroll intento {intento + 1}/30...")
            try:
                elem = driver.find_element(
                    By.CSS_SELECTOR, "[data-testid='folderRoot_1_Files']"
                )
                if elem.is_displayed():
                    files_element = elem
                    driver.execute_script(
                        "arguments[0].scrollIntoView({behavior:'smooth', block:'center'});",
                        files_element
                    )
                    print("✅ Carpeta 'Files' encontrada y visible")
                    time.sleep(1)
                    break
            except Exception:
                pass
            driver.execute_script("arguments[0].scrollTop += 100;", scroll_container)
            time.sleep(0.5)

        if files_element is None:
            raise Exception("❌ No se pudo encontrar la carpeta 'Files'")

        # ── Click derecho sobre 'Files' ───────────────────────────────────────
        print("🖱️ Click derecho sobre 'Files'...")
        ActionChains(driver).move_to_element(files_element).context_click().perform()
        time.sleep(3)

        # ── Click en "Upload" ─────────────────────────────────────────────────
        print("📤 Click en 'Upload'...")
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((
                By.XPATH,
                "//div[@role='button' and @aria-haspopup='menu']"
                "//span[@class='fui-MenuItem__content r1ls86vo' and text()='Upload']"
            ))
        ).click()
        print("✅ Click en 'Upload' realizado")
        time.sleep(1)

        # ── Click en "Upload folder" ──────────────────────────────────────────
        print("📂 Click en 'Upload folder'...")
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((
                By.XPATH,
                "//div[@role='menuitem']"
                "//span[@class='fui-MenuItem__content r1ls86vo' and text()='Upload folder']"
            ))
        ).click()
        print("✅ Click en 'Upload folder' realizado")
        time.sleep(2)

        # ── Input file ────────────────────────────────────────────────────────
        print("🔍 Buscando input de carpeta (webkitdirectory)...")
        file_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "input[type='file'][webkitdirectory]")
            )
        )
        print("✅ Input encontrado")

        driver.execute_script("""
            var input = arguments[0];
            input.style.display    = 'block';
            input.style.visibility = 'visible';
            input.style.opacity    = '1';
            input.style.position   = 'fixed';
            input.style.top        = '0';
            input.style.left       = '0';
            input.style.zIndex     = '9999';
        """, file_input)
        time.sleep(0.5)

        print(f"📤 Enviando carpeta: {RUTA_CARPETA}")
        file_input.send_keys(RUTA_CARPETA)
        print("✅ Carpeta enviada al input")
        time.sleep(3)

        # ── Checkbox "Overwrite" ──────────────────────────────────────────────
        try:
            checkbox = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[type='checkbox']")
                )
            )
            if not checkbox.is_selected():
                driver.execute_script("arguments[0].click();", checkbox)
                print("✅ Opción 'Overwrite' activada")
            time.sleep(1)
        except Exception:
            print("⚠️ Sin checkbox de overwrite")

        # ── Botón "Upload" del diálogo ────────────────────────────────────────
        print("🚀 Esperando botón 'Upload'...")
        upload_btn = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "uploadButton"))
        )

        print("⏳ Esperando que el botón se habilite...")
        WebDriverWait(driver, 30).until(
            lambda d: upload_btn.get_attribute("aria-disabled") != "true"
                      and upload_btn.get_attribute("disabled") is None
        )
        print("✅ Botón habilitado")

        driver.execute_script("arguments[0].click();", upload_btn)
        print("✅ Click en botón 'Upload' realizado")

        print("⏳ Esperando que finalice la carga (1 min)...")
        time.sleep(60)

        print("\n🎉 ¡Carpeta subida exitosamente!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        driver.quit()
        print("🚪 Navegador cerrado")


if __name__ == "__main__":
    main()