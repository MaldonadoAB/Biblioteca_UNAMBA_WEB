
import cv2
import traceback
from pathlib import Path

from app.reconocimiento_facial.deteccion import detectar_rostros, mejorar_iluminacion
from app.reconocimiento_facial.verificacion import comparar_fotografias

# ==========================================
# CONFIGURACION
# ==========================================

CARPETA = Path(__file__).resolve().parents[2] / "media" / "rostros_demo"

REGISTRO = CARPETA / "registro.jpg"
VERIFICACION = CARPETA / "verificacion.jpg"

# ==========================================
# GUARDAR FOTOGRAFIA
# ==========================================

def guardar_fotografia(imagen, ruta):
    imagen_mejorada = mejorar_iluminacion(imagen)

    rostros = detectar_rostros(imagen_mejorada)

    if len(rostros) == 0:
        print("No se detecto ningun rostro.")
        print("Mejora la iluminacion y mira a la camara.")
        return False

    if len(rostros) > 1:
        print("Se detectaron varios rostros.")
        print("Debe aparecer solamente una persona.")
        return False

    if not cv2.imwrite(str(ruta), imagen_mejorada):
        print("No se pudo guardar la fotografia.")
        return False

    print("Fotografia guardada:", ruta.name)
    return True


# ==========================================
# COMPARACION FACIAL
# ==========================================

def verificar_rostro():
    print("\nAnalizando rostros...")

    try:
        resultado = comparar_fotografias(str(REGISTRO), str(VERIFICACION))

        distancia = resultado["distance"]
        umbral = resultado["threshold"]

        print("\n========== RESULTADO ==========")

        if resultado["verified"]:
            print("ROSTRO RECONOCIDO")
            print("Probablemente es la misma persona.")
        else:
            print("ROSTRO NO RECONOCIDO")
            print("No se encontro coincidencia.")

        print(f"Distancia facial: {distancia:.4f}")
        print(f"Umbral: {umbral:.4f}")
        print("===============================\n")

    except Exception:
        print("\nERROR DURANTE LA VERIFICACION")
        traceback.print_exc()
        print(
            "\nRevisa el error anterior para identificar "
            "si fallo la deteccion o alguna dependencia."
        )


# ==========================================
# INICIAR CAMARA
# ==========================================

def main():
    CARPETA.mkdir(parents=True, exist_ok=True)
    camara = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camara.isOpened():
        camara = cv2.VideoCapture(0)

    if not camara.isOpened():
        print("ERROR: No se pudo abrir la camara.")
        raise SystemExit(1)

    camara.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camara.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    print("\n===== RECONOCIMIENTO FACIAL UNAMBA =====")
    print("R = Registrar rostro")
    print("V = Verificar rostro")
    print("Q = Salir")
    print("=======================================\n")

    try:
        while True:
            correcto, imagen = camara.read()

            if not correcto:
                print("No se pudo capturar la imagen.")
                break

            imagen_mejorada = mejorar_iluminacion(imagen)

            rostros = detectar_rostros(imagen_mejorada)

            vista = imagen_mejorada.copy()

            if len(rostros) == 1:
                x, y, w, h = rostros[0]

                cv2.rectangle(
                    vista,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

                mensaje = "Rostro detectado"
                color = (0, 255, 0)

            elif len(rostros) > 1:
                mensaje = "Multiples rostros detectados"
                color = (0, 0, 255)

            else:
                mensaje = "No se detecta rostro"
                color = (0, 0, 255)

            cv2.putText(
                vista,
                mensaje,
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                color,
                2
            )

            cv2.putText(
                vista,
                "R: Registrar | V: Verificar | Q: Salir",
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            cv2.imshow(
                "Reconocimiento Facial - UNAMBA",
                vista
            )

            tecla = cv2.waitKey(1) & 0xFF

            if tecla == ord("r"):
                if guardar_fotografia(imagen, REGISTRO):
                    print("Registro facial completado.")

            elif tecla == ord("v"):
                if not REGISTRO.exists() or REGISTRO.stat().st_size == 0:
                    print("Primero registra tu rostro con R.")
                    continue

                if guardar_fotografia(imagen, VERIFICACION):
                    verificar_rostro()

            elif tecla == ord("q"):
                print("Cerrando programa...")
                break

    finally:
        camara.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
