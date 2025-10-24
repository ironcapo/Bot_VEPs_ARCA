from playwright.sync_api import sync_playwright
from automation.login_flow import login_afip
from automation.portal_flow import acceder_a_arca, aceptar_importante
from automation.vep_flow import (
    abrir_nuevo_vep,
    cargar_datos_basicos,
    cargar_datos_impuesto,
    cargar_datos_periodo,
    confirmar_y_generar_vep,
    reiniciar_para_siguiente_vep,
    seleccionar_medio_de_pago
)
from automation.excel_reader import leer_datos_excel
from automation.credenciales import pedir_credenciales
from automation.run_logger import log_run, obtener_cuits_completos
import os
import datetime

# Crear carpetas de salida
os.makedirs("logs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)
os.makedirs("vep_pdfs", exist_ok=True)

# Forzar ruta local de navegadores
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = os.path.join(os.getcwd(), "ms-playwright")


# 🔐 Pedir CUIT y Clave Fiscal
cuit, clave = pedir_credenciales()

# 📘 Leer archivo Excel con códigos y método de pago
ruta_excel = None
codigos, mes, anio, metodo_pago = leer_datos_excel(ruta_excel)
total_veps = len(codigos)

done = obtener_cuits_completos()

with sync_playwright() as p:
    browser = p.firefox.launch(headless=False, slow_mo=150)
    context = browser.new_context()
    page = context.new_page()

    print("🚀 Iniciando automatización múltiple de VEPs")

    # --- Login inicial ---
    login_afip(page, cuit, clave)
    page = acceder_a_arca(page)
    aceptar_importante(page)

    # --- Procesar cada código del Excel ---
    for i, cod in enumerate(codigos):
        try:
            codigo_os = cod["CODIGO_OS"]
            importe = cod["IMPORTE"]

            log_run(codigo_os, "started", "full_flow")
            print(f"\n🏷️ Procesando código OS {codigo_os} con importe {importe}")

            abrir_nuevo_vep(page)
            cargar_datos_basicos(page)
            cargar_datos_impuesto(page)
            cargar_datos_periodo(
                page,
                periodo_mes=mes,
                periodo_anio=anio,
                codigo_os=codigo_os,
                importe=importe
            )
            confirmar_y_generar_vep(page)
            log_run(codigo_os, "success", "full_flow", "VEP generado correctamente", page)

            # 🧭 Control del último VEP
            if i < total_veps - 1:
                reiniciar_para_siguiente_vep(page)
            else:
                print("\n🎯 Último VEP generado. Avanzando a método de pago final...")
                try:
                    seleccionar_medio_de_pago(page, metodo_pago)
                    print("✅ Método de pago seleccionado correctamente.")
                except Exception as err_pago:
                    print(f"❌ Error durante la selección o descarga del método de pago: {err_pago}")
                    log_run(codigo_os, "error", "medio_de_pago", str(err_pago), page)

        except Exception as err_general:
            log_run(
                codigo_os if 'codigo_os' in locals() else 'N/A',
                "error",
                "full_flow",
                str(err_general),
                page
            )
            print(f"⚠️ Error en código {codigo_os if 'codigo_os' in locals() else 'N/A'}: {err_general}")

    print("\n🏁 Proceso completo. Revisar logs/runs.csv, screenshots y carpeta vep_pdfs/")

# ✅ Mostrar ventana visual de finalización
try:
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo("Bot VEP ARCA", "✅ Proceso completo.\nLos VEPs se generaron correctamente.\nPodés cerrar el programa.")
except Exception as e:
    print(f"(Aviso final no mostrado: {e})")

browser.close()