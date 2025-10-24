import csv, os, time

LOG_CSV = "logs/runs.csv"
os.makedirs(os.path.dirname(LOG_CSV), exist_ok=True)

# Si el archivo no existe, crear encabezado
if not os.path.exists(LOG_CSV):
    with open(LOG_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "cuit", "status", "step", "message", "screenshot"])


def log_run(cuit, status, step, message="", page=None):
    """
    Registra cada intento o resultado de ejecución.
    Si se pasa una página (page), guarda también screenshot.
    """
    ts = time.strftime("%Y-%m-%d_%H%M%S")
    screenshot = ""
    if page is not None:
        screenshot = f"screenshots/{cuit}_{ts}.png"
        try:
            page.screenshot(path=screenshot, full_page=False)
        except Exception as e:
            screenshot = f"logs/screenshot_error_{ts}.txt"
            with open(screenshot, "w", encoding="utf-8") as f:
                f.write(str(e))

    with open(LOG_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([ts, cuit, status, step, message, screenshot])


def obtener_cuits_completos():
    """
    Devuelve un conjunto con los CUIT que ya tienen status='success' para evitar duplicar.
    """
    done = set()
    if os.path.exists(LOG_CSV):
        with open(LOG_CSV, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r["status"].lower() == "success":
                    done.add(r["cuit"])
    return done
