from playwright.sync_api import Page
import time, os

DEBUG_DIR = "logs/debug_arca"
os.makedirs(DEBUG_DIR, exist_ok=True)

# ------------------------------------------------------------
# Utils y depuración
# ------------------------------------------------------------
def _save_debug(page: Page, prefix: str):
    ts = int(time.time())
    try:
        html = page.evaluate("() => document.body.outerHTML")
        with open(f"{DEBUG_DIR}/{prefix}_{ts}.html", "w", encoding="utf-8") as f:
            f.write(html)
        page.screenshot(path=f"{DEBUG_DIR}/{prefix}_{ts}.png", full_page=False)
        print(f"💾 Debug guardado: {DEBUG_DIR}/{prefix}_{ts}.html/png")
    except Exception as e:
        print("⚠️ No se pudo guardar debug:", e)

def _close_all_dropdowns(page: Page):
    """Cierra cualquier multiselect abierto que bloquee eventos."""
    page.evaluate("""
        document.querySelectorAll('.multiselect-dropdown').forEach(d => {
            if (!d.classList.contains('is-hidden')) d.classList.add('is-hidden');
        });
    """)
    page.mouse.click(5,5)
    time.sleep(0.1)

def _is_confirmed(wrapper, valor: str) -> bool:
    selectedvalue = (wrapper.get_attribute("selectedvalue") or "").strip()
    visible = ""
    try:
        visible = wrapper.locator("span.multiselect-single-label-text").inner_text().strip()
    except Exception:
        pass
    ok = (valor in selectedvalue) or (valor.lower() in visible.lower())
    print(f"   🔎 selectedvalue='{selectedvalue}', visible='{visible}' → confirmed={ok}")
    return ok

def _open_input(page: Page, etiqueta: str):
    label = page.get_by_text(etiqueta, exact=True)
    input_box = label.locator("xpath=following::input[contains(@class,'multiselect-search')][1]")
    wrapper = label.locator("xpath=following::div[contains(@class,'e-multi-select')][1]")
    input_box.scroll_into_view_if_needed()
    input_box.click(force=True)
    return label, wrapper, input_box

def _collect_options(page: Page, input_box) -> list:
    dropdown_id = input_box.get_attribute("aria-controls")
    sel = f"#{dropdown_id} li.multiselect-option" if dropdown_id else "li.multiselect-option"
    page.wait_for_selector(sel, timeout=3000)
    opts = []
    for opt in page.locator(sel).all()[:50]:
        try:
            aria = opt.get_attribute("aria-label") or opt.inner_text()
            if aria: opts.append(aria.strip())
        except Exception:
            pass
    print(f"   Opciones detectadas ({len(opts)}): {opts[:10]}{'...' if len(opts)>10 else ''}")
    return opts

# ------------------------------------------------------------
# Selección genérica
# ------------------------------------------------------------
def seleccionar_multiselect(page: Page, etiqueta: str, valor: str, dependiente: bool=False):
    _close_all_dropdowns(page)
    print(f"🧩 Seleccionando '{etiqueta}' -> '{valor}' (dependiente={dependiente})")
    try:
        _, wrapper, input_box = _open_input(page, etiqueta)
        input_box.fill("")
        page.keyboard.type(valor, delay=60)
        opts = _collect_options(page, input_box)
        seleccion = valor if valor in opts else next((o for o in opts if valor.lower() in o.lower()), None)
        if not seleccion:
            print(f"   ⚠️ No se encontró coincidencia para '{valor}'")
            return False

        option = page.locator(f"li[aria-label=\"{seleccion}\"]").first
        try:
            option.click(force=True, timeout=1500)
        except Exception:
            el = option.element_handle()
            page.evaluate("(el)=>{if(el){el.click();el.classList.add('is-selected');}}", el)
        page.keyboard.press("Enter")
        input_box.evaluate("(el)=>el.blur()")
        page.mouse.click(5,5)
        time.sleep(0.25)

        ok = _is_confirmed(wrapper, valor)
        if ok:
            page.keyboard.press("Tab")
            print(f"   ✅ Confirmado: '{valor}'")
        else:
            print(f"   ⚠️ '{valor}' no confirmado visualmente")
        return ok
    except Exception as e:
        print(f"   ⚠️ Error en seleccionar_multiselect({etiqueta}): {e}")
        _save_debug(page, etiqueta.replace(" ","_"))
        return False

# ------------------------------------------------------------
# Subconcepto: método único validado (ArrowDown + Enter)
# ------------------------------------------------------------
def seleccionar_subconcepto(page: Page, valor: str):
    _close_all_dropdowns(page)
    print(f"🧩 Subconcepto → '{valor}' (método ArrowDown+Enter)")
    try:
        _, wrapper, input_box = _open_input(page, "Subconcepto")
        input_box.fill("")
        page.keyboard.type(valor, delay=60)
        _ = _collect_options(page, input_box)
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        input_box.evaluate("(el)=>el.blur()")
        page.mouse.click(5,5)
        time.sleep(0.25)
        ok = _is_confirmed(wrapper, valor)
        if ok:
            page.keyboard.press("Tab")
            print(f"   ✅ Confirmado Subconcepto '{valor}'")
        else:
            print(f"   ⚠️ Subconcepto '{valor}' no confirmado visualmente")
        return ok
    except Exception as e:
        print(f"   ⚠️ Error en Subconcepto: {e}")
        _save_debug(page, "Subconcepto")
        return False

# ------------------------------------------------------------
# Inputs simples
# ------------------------------------------------------------
def llenar_input_por_label(page: Page, etiqueta: str, valor: str):
    print(f"✍️  Completando '{etiqueta}' = {valor}")
    label = page.get_by_text(etiqueta, exact=True)
    campo = label.locator("xpath=following::input[1]")
    try:
        campo.scroll_into_view_if_needed()
        campo.click(force=True)
        campo.fill(str(valor))
    except Exception:
        el = campo.element_handle()
        page.evaluate(
            """([el,val])=>{
                el.value=val;
                el.dispatchEvent(new Event('input',{bubbles:true}));
                el.dispatchEvent(new Event('change',{bubbles:true}));
            }""",
            [el, str(valor)]
        )
    time.sleep(0.2)

# ------------------------------------------------------------
# 1️⃣ Abrir Nuevo VEP (versión mejorada)
# ------------------------------------------------------------
def abrir_nuevo_vep(page: Page):
    """
    Abre la sección 'Nuevo VEP' desde el menú lateral 'Pagos',
    asegurando clic sobre el enlace <a href="#/pago/nuevo-vep">.
    Incluye diagnóstico adicional si el enlace no se encuentra.
    """
    print("🧭 Abriendo sección 'Nuevo VEP'...")
    try:
        # --- Primer intento: selector directo (robusto y estable)
        enlace = page.locator("a[href*='#/pago/nuevo-vep']").first
        enlace.wait_for(state="visible", timeout=7000)
        enlace.scroll_into_view_if_needed()
        enlace.click(timeout=4000)
        print("✅ Click en 'Nuevo VEP' realizado correctamente.")
        time.sleep(2.5)
        return True

    except Exception as e:
        print(f"⚠️ No se pudo abrir 'Nuevo VEP' con selector directo: {e}")

        # --- Fallback: búsqueda por texto (modo diagnóstico)
        try:
            elementos = page.locator("text=Nuevo VEP").all()
            if not elementos:
                raise Exception("No se encontró ningún elemento con texto 'Nuevo VEP'.")

            for e in elementos:
                tag = e.evaluate("el => el.tagName.toLowerCase()")
                role = e.get_attribute("role")
                aria = e.get_attribute("aria-current")
                if tag == "a" or role == "link":
                    e.scroll_into_view_if_needed()
                    e.click(timeout=4000)
                    print("✅ Click alternativo en 'Nuevo VEP' (fallback) realizado correctamente.")
                    time.sleep(2)
                    return True

            raise Exception("No se halló enlace clickeable en fallback.")

        except Exception as e2:
            print(f"❌ Falló también el método alternativo: {e2}")
            try:
                page.screenshot(path=f"{DEBUG_DIR}/nuevo_vep_failed.png", full_page=True)
                print(f"💾 Captura guardada: {DEBUG_DIR}/nuevo_vep_failed.png")
            except:
                pass
            return False

# ------------------------------------------------------------
# 2️⃣ Datos básicos
# ------------------------------------------------------------
def cargar_datos_basicos(page: Page, cuit="20312252911"):
    print("🧩 Cargando datos básicos...")
    try:
        page.wait_for_selector("text=CUIT/CUIL", timeout=8000)
        seleccionar_multiselect(page, "CUIT/CUIL", cuit)
        seleccionar_multiselect(page, "Organismo Recaudador", "ARCA")
        seleccionar_multiselect(page, "Grupos de Tipos de Pagos", "Obras Sociales")
        seleccionar_multiselect(page, "Tipo de Pago", "Obras Sociales - Desde Julio 1994")
        page.get_by_role("button", name="Siguiente").click()
        print("➡️ Avanzando a Impuesto/Concepto/Subconcepto...")
        page.wait_for_timeout(800)
    except Exception as e:
        print(f"⚠️ Error en datos básicos: {e}")

# ------------------------------------------------------------
# 3️⃣ Impuesto / Concepto / Subconcepto
# ------------------------------------------------------------
def cargar_datos_impuesto(page: Page):
    print("🧮 Cargando Impuesto, Concepto y Subconcepto...")
    try:
        seleccionar_multiselect(page, "Impuesto", "CONTRIBUCIONES OBRA SOCIAL (352)")
        seleccionar_multiselect(page, "Concepto", "OBLIGACION MENSUAL/ANUAL(19)", dependiente=True)
        ok = seleccionar_subconcepto(page, "OBLIGACION MENSUAL/ANUAL(19)")
        if not ok:
            raise RuntimeError("No se pudo fijar Subconcepto.")
        page.get_by_role("button", name="Siguiente").click()
        print("➡️ Avanzando a Período Fiscal...")
        page.wait_for_timeout(700)
    except Exception as e:
        print(f"⚠️ Error en Impuesto/Concepto/Subconcepto: {e}")

# ------------------------------------------------------------
# 4️⃣ Período / Código / Importe
# ------------------------------------------------------------
def cargar_datos_periodo(page: Page,
                         periodo_mes="10",
                         periodo_anio="2025",
                         codigo_os="406",
                         importe="505581.74"):
    print("📆 Cargando Período Fiscal...")
    try:
        seleccionar_multiselect(page, "PERIODO FISCAL Mes", periodo_mes)
        seleccionar_multiselect(page, "PERIODO FISCAL Año", periodo_anio)
        llenar_input_por_label(page, "CODIGO OBRA SOCIAL", codigo_os)
        llenar_input_por_label(page, "CONTRIBUCIONES OBRA SOCIAL (352)", importe)
        page.get_by_role("button", name="Siguiente").click()
        print("➡️ Avanzando a previsualización...")
        page.wait_for_timeout(1000)
    except Exception as e:
        print(f"⚠️ Error en Período: {e}")

# ------------------------------------------------------------
# 5️⃣ Confirmar y generar
# ------------------------------------------------------------
def confirmar_y_generar_vep(page: Page):
    print("🧾 Generando VEP...")
    try:
        page.get_by_role("button", name="Siguiente").click()
        print("✅ VEP generado correctamente.")
        page.wait_for_timeout(800)
    except Exception as e:
        print(f"⚠️ Error al generar VEP: {e}")

# ------------------------------------------------------------
# 6️⃣ Reiniciar para otro VEP
# ------------------------------------------------------------
def reiniciar_para_siguiente_vep(page: Page):
    print("🔁 Verificando lista de VEPs...")
    try:
        btn = page.locator("button:has-text('Agregar otro VEP')")
        btn.wait_for(state="visible", timeout=10000)
        btn.click()
        print("✅ Preparado para siguiente VEP.")
    except Exception as e:
        print(f"⚠️ No se encontró botón 'Agregar otro VEP': {e}")

    # ------------------------------------------------------------
# 7️⃣ Seleccionar método de pago final
# ------------------------------------------------------------
# 7️⃣ Seleccionar método de pago final
def seleccionar_medio_de_pago(page: Page, metodo_pago: str):
    """
    Selecciona el método de pago, confirma el envío y descarga el VEP PDF real.
    """
    print(f"\n💳 Seleccionando método de pago final ({metodo_pago})...")

    try:
        # 1️⃣ Esperar contenedor principal de métodos de pago
        print("🔹 Buscando contenedor de métodos de pago...")
        contenedor = page.locator("div.row.text-center")
        contenedor.wait_for(state="visible", timeout=15000)
        print("✅ Contenedor visible.")

        # 2️⃣ Determinar ID según el método de pago del Excel
        metodo_pago = metodo_pago.strip().upper()
        mapa_metodos = {
            "BANELCO": "0",
            "LINK": "1001",
            "PAGOMISCUENTAS": "1002",
            "INTERBANKING": "1003",
            "MERCADOPAGO": "1005"
        }

        metodo_id = mapa_metodos.get(metodo_pago)
        if not metodo_id:
            raise Exception(f"Método de pago desconocido: {metodo_pago}")

        # 3️⃣ Hacer clic en el botón correspondiente
        print(f"✅ Método '{metodo_pago}' seleccionado (id={metodo_id}).")
        boton = contenedor.locator(f"input[id='{metodo_id}']")
        boton.scroll_into_view_if_needed()
        boton.click(force=True)

        # 4️⃣ Esperar modal de confirmación
        print("📋 Esperando modal de confirmación...")
        try:
            modal = page.locator("div.modal-dialog.modal-sm.modal-dialog-centered").filter(has_text="¿Está seguro")
            modal.wait_for(state="visible", timeout=15000)
            print("✅ Modal de confirmación visible.")

            # Buscar y hacer clic en botón "Aceptar" dentro del modal correcto
            boton_confirmar = modal.locator("button.btn.btn-primary:has-text('Aceptar')")
            if boton_confirmar.count() == 0:
                boton_confirmar = modal.locator("button:has-text('Aceptar')")

            if boton_confirmar.count() > 0:
                boton_confirmar.first.click()
                print("🖱️ Confirmando envío del VEP...")
            else:
                raise Exception("No se encontró el botón 'Aceptar' en el modal de confirmación.")

            # Esperar recarga de la vista posterior a la confirmación
            page.wait_for_load_state("networkidle", timeout=60000)
            print("✅ Confirmación completada, esperando nueva vista de descarga...")

        except Exception as e:
            print(f"⚠️ No se pudo confirmar el modal: {e}")
            _save_debug(page, "confirmar_modal_failed")
            return False

                # 5️⃣ Esperar aparición del ícono PDF tras recarga
        page.wait_for_load_state("networkidle", timeout=20000)
        print("📄 Esperando ícono de descarga PDF (title='Exportar detalle en archivo PDF')...")

        pdf_icon = None
        for i in range(60):
            icons = page.locator("a[title='Exportar detalle en archivo PDF'] span.e-icon.material-icons", has_text="picture_as_pdf")
            if icons.count() > 0:
                pdf_icon = icons.first
                print(f"✅ Ícono PDF detectado tras {i+1}s.")
                break
            time.sleep(1)
        else:
            raise Exception("No se detectó ícono PDF tras 60 segundos.")

        # 6️⃣ Descargar PDF real
        os.makedirs("vep_pdfs", exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        nombre_pdf = f"VEP_{metodo_pago}_{timestamp}.pdf"
        destino = os.path.join("vep_pdfs", nombre_pdf)

        print("💾 Iniciando descarga del PDF...")
        pdf_icon.scroll_into_view_if_needed()
        time.sleep(1)

        # Usa el evento de descarga de Playwright
        with page.expect_download(timeout=60000) as download_info:
            pdf_icon.click(force=True)

        download = download_info.value
        download.save_as(destino)
        print(f"✅ PDF descargado correctamente en: {destino}")

    except Exception as e:
        print(f"❌ Error en seleccionar_medio_de_pago: {e}")
        _save_debug(page, "metodo_pago_failed")
        return False

    print("🎯 Flujo de confirmación y descarga ejecutado correctamente.\n")
    return True
