from playwright.sync_api import Page
import os
import time

# 📁 Carpeta para guardar capturas e inspecciones de debug
DEBUG_DIR = "logs/debug_arca"
os.makedirs(DEBUG_DIR, exist_ok=True)

# ----------------------------------------------------------------------
# 1️⃣ ACCESO AL SISTEMA ARCA
# ----------------------------------------------------------------------
def acceder_a_arca(page: Page):
    """
    Desde el portal de AFIP:
    - Busca 'Presentación de DDJJ y Pagos'
    - Hace clic en la opción
    - Espera y detecta la nueva pestaña (ARCA)
    """
    print("🔹 Buscando 'Presentación de DDJJ y Pagos'...")
    page.wait_for_selector("#buscadorInput", timeout=10000)
    page.fill("#buscadorInput", "Presentación de DDJJ y Pagos")
    time.sleep(1.2)

    print("➡️ Seleccionando la opción 'Presentación de DDJJ y Pagos'...")

    with page.expect_popup() as popup_info:
        try:
            page.get_by_text("Presentación de DDJJ y Pagos").click(timeout=5000)
        except:
            page.click("xpath=//*[@id='rbt-menu-item-0']/a/div/div/div[1]/div/p")
    new_page = popup_info.value

    print("⌛ Esperando que la nueva pestaña cargue ARCA...")
    new_page.wait_for_load_state("domcontentloaded", timeout=15000)

    url_actual = new_page.url
    print(f"✅ ARCA abierta correctamente en nueva pestaña: {url_actual}")

    # Verificar si efectivamente es la página de SETI (ARCA)
    if "seti.afip.gob.ar" not in url_actual:
        print("⚠️ La pestaña abierta no pertenece a SETI. Intentando buscarla manualmente...")
        context = new_page.context
        for p in context.pages:
            if "seti.afip.gob.ar" in p.url:
                new_page = p
                print(f"🎯 Foco cambiado a pestaña ARCA: {p.url}")
                break
        else:
            print("❌ No se detectó pestaña ARCA, se mantiene en la actual.")

    # Guardar HTML de diagnóstico
    ts = int(time.time())
    ruta_html = f"logs/debug_arca/despues_de_login_{ts}.html"
    with open(ruta_html, "w", encoding="utf-8") as f:
        f.write(new_page.content())
    print(f"💾 HTML completo guardado en {ruta_html}")

    return new_page

# ----------------------------------------------------------------------
# 2️⃣ UTILIDAD: GUARDAR DEBUG STATE
# ----------------------------------------------------------------------
def _save_debug_state(page: Page, name_prefix="aceptar"):
    ts = int(time.time())
    ss_path = f"{DEBUG_DIR}/{name_prefix}_{ts}.png"
    html_path = f"{DEBUG_DIR}/{name_prefix}_{ts}.html"

    try:
        page.screenshot(path=ss_path, full_page=False, timeout=5000)
        outer = page.evaluate("() => document.body.outerHTML")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(outer)
        print(f"💾 Debug guardado: {ss_path}, {html_path}")
    except Exception as e:
        print(f"⚠️ Error al guardar debug: {e}")

# ----------------------------------------------------------------------
# 3️⃣ DIAGNÓSTICO DE CONTEXTO
# ----------------------------------------------------------------------
def diagnosticar_contexto(page: Page, nombre="diagnostico_contexto"):
    ts = int(time.time())
    print(f"\n🧭 Diagnóstico de contexto — {nombre}")
    print(f"🌐 Página activa: {page.url}")
    print(f"🧩 Cantidad de frames detectados: {len(page.frames)}")

    for i, frame in enumerate(page.frames):
        try:
            print(f"   [{i}] Frame URL: {frame.url}")
            contenido = frame.content()
            ruta = f"logs/debug_arca/{nombre}_frame{i}_{ts}.html"
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(contenido[:3000])
            print(f"   💾 HTML parcial guardado en {ruta}")
        except Exception as e:
            print(f"   ⚠️ Error leyendo frame {i}: {e}")

    print("🧠 Fin del diagnóstico.\n")

# ----------------------------------------------------------------------
# 4️⃣ CLIC EN “ACEPTAR” CON MULTI-ESTRATEGIA
# ----------------------------------------------------------------------
def aceptar_importante(page: Page):
    """
    Intenta presionar el botón 'Aceptar' del mensaje IMPORTANTE.
    Usa tres estrategias:
      1️⃣ Forzar foco en la pestaña ARCA
      2️⃣ Espera activa hasta detectar el texto 'IMPORTANTE'
      3️⃣ Click directo en el botón desde el DOM (sin depender de visibilidad)
    """
    print("📋 Intentando presionar 'Aceptar' (modo tolerante avanzado v5)...")

    # 1️⃣ Asegurar que la pestaña está en primer plano
    try:
        page.bring_to_front()
        page.wait_for_timeout(1000)
        print("🪟 Pestaña ARCA enfocada correctamente.")
    except Exception as e:
        print(f"⚠️ No se pudo forzar el foco: {e}")

    # 2️⃣ Esperar a que el texto 'IMPORTANTE' aparezca realmente en el DOM
    print("⏳ Esperando visibilidad del texto 'IMPORTANTE'...")
    importante_visible = False
    for i in range(30):
        try:
            existe = page.evaluate("() => document.body.innerText.includes('IMPORTANTE')")
            if existe:
                print(f"✅ Texto 'IMPORTANTE' visible (intento {i+1}).")
                importante_visible = True
                break
        except Exception:
            pass
        time.sleep(1)

    if not importante_visible:
        print("❌ No se detectó el texto 'IMPORTANTE' tras 30 segundos.")
        _save_debug_state(page, "importante_no_visible")
        return False

    # 3️⃣ Intentar localizar y hacer clic directamente desde el DOM
    print("🖱️ Buscando y clickeando el botón 'Aceptar' dentro del DOM...")
    try:
        clicked = page.evaluate("""
            () => {
                const el = document.querySelector('button[property="aceptar"]')
                    || document.querySelector('button.btn-primary[title="Aceptar"]')
                    || [...document.querySelectorAll('button')]
                        .find(b => b.textContent.trim().toLowerCase() === 'aceptar');
                if (el) {
                    el.scrollIntoView({behavior: 'instant', block: 'center'});
                    el.focus();
                    el.click();
                    return true;
                }
                return false;
            }
        """)
        if clicked:
            print("✅ Click ejecutado exitosamente vía JS DOM directo.")
            time.sleep(2)
            return True
        else:
            print("❌ No se encontró el botón 'Aceptar' en el DOM.")
            _save_debug_state(page, "aceptar_no_encontrado")
            return False
    except Exception as e:
        print(f"⚠️ Error ejecutando click JS directo: {e}")
        _save_debug_state(page, "aceptar_failed")
        return False
