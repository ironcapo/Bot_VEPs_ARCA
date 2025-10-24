import tkinter as tk
from tkinter import simpledialog

def pedir_credenciales():
    """
    Muestra un cuadro para ingresar CUIT y Clave fiscal (enmascarada).
    Retorna (CUIT, CLAVE)
    """
    root = tk.Tk()
    root.withdraw()  # no queremos ventana principal
    CUIT = simpledialog.askstring("Credenciales", "CUIT (ej: 20312252911):", parent=root)
    CLAVE = simpledialog.askstring("Credenciales", "Clave fiscal:", show="*", parent=root)
    root.destroy()

    if CUIT is None or CLAVE is None:
        raise SystemExit("❌ No se ingresaron credenciales. Saliendo.")
    return CUIT.strip(), CLAVE.strip()
