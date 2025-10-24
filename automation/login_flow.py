from playwright.sync_api import Page
import time

def login_afip(page: Page, cuit: str, clave: str):
    """
    Realiza el login en el portal de AFIP (ARCA).
    Parámetros:
      - page: instancia del navegador Playwright
      - cuit: número de CUIT/CUIL del usuario
      - clave: clave fiscal correspondiente
    """

    print("🔹 Navegando al portal de AFIP...")
    page.goto("https://auth.afip.gob.ar/contribuyente_/login.xhtml")

    # --- Campo CUIT ---
    print("🧩 Ingresando CUIT...")
    page.fill("#F1\\:username", cuit)
    time.sleep(0.5)

    # --- Botón Siguiente ---
    print("➡️ Click en 'Siguiente'...")
    page.click("#F1\\:btnSiguiente")
    page.wait_for_timeout(800)

    # --- Campo Clave Fiscal ---
    print("🔑 Ingresando clave fiscal...")
    page.fill("#F1\\:password", clave)
    time.sleep(0.5)

    # --- Botón Ingresar ---
    print("🚪 Iniciando sesión...")
    page.click("#F1\\:btnIngresar")

    # Espera breve por redirección
    page.wait_for_timeout(3500)
    print("✅ Login completado correctamente.")
