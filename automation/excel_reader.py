import openpyxl
import os
from tkinter import Tk, filedialog

def seleccionar_archivo_excel():
    print("📂 Seleccioná el archivo Excel con las hojas 'Nómina' y 'Ppto'")
    root = Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    archivo = filedialog.askopenfilename(
        title="Seleccionar archivo Excel",
        filetypes=[("Archivos Excel", "*.xlsx *.xls")]
    )
    root.destroy()

    if not archivo:
        raise FileNotFoundError("No se seleccionó ningún archivo Excel.")
    print(f"✅ Archivo seleccionado: {archivo}")
    return archivo


def leer_datos_excel(ruta_excel=None):
    """
    Lee:
    - Celda A1 → Período (MM-YYYY)
    - Celda A2 → Método de pago (texto, ej. 'PAGOMISCUENTAS')
    - Desde fila 19 → Códigos de OS e importes
    """
    if not ruta_excel:
        ruta_excel = seleccionar_archivo_excel()
    if not os.path.exists(ruta_excel):
        raise FileNotFoundError(f"El archivo '{ruta_excel}' no existe.")

    print(f"📘 Leyendo archivo Excel: {ruta_excel}")
    wb = openpyxl.load_workbook(ruta_excel, data_only=True)

    if "Ppto" not in wb.sheetnames:
        raise ValueError("El archivo Excel debe contener la hoja 'Ppto'.")

    hoja_pp = wb["Ppto"]

    # --- A1: período ---
    periodo_str = str(hoja_pp["A1"].value).strip()
    if "-" not in periodo_str:
        raise ValueError("La celda A1 de 'Ppto' debe tener formato 'MM-YYYY'.")
    mes_str, anio_str = periodo_str.split("-")
    mes = mes_str.zfill(2)
    anio = anio_str

    # --- A2: método de pago ---
    metodo_pago = str(hoja_pp["A2"].value).strip().upper() if hoja_pp["A2"].value else None
    if metodo_pago:
        print(f"💳 Método de pago detectado: {metodo_pago}")
    else:
        print("⚠️ No se detectó método de pago en A2 (se solicitará manualmente luego).")

    # --- Fila 19 en adelante: códigos e importes ---
    codigos = []
    for fila in hoja_pp.iter_rows(min_row=19, values_only=True):
        codigo = fila[0]
        importe = fila[1]
        if not codigo or not importe:
            continue
        importe_redondeado = round(float(importe), 2)
        codigos.append({
            "CODIGO_OS": str(codigo).strip(),
            "IMPORTE": str(importe_redondeado)
        })

    wb.close()

    print(f"📑 Códigos leídos desde PPTO: {len(codigos)} registros válidos.")
    return codigos, mes, anio, metodo_pago
