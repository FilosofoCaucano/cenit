"""Colores, letras y rutas de la app de escritorio.

Los colores son los mismos de la página (web/estilos.css), para que las dos se
reconozcan como el mismo programa. customtkinter se importa dentro de las
funciones porque el globo también usa estos colores y no necesita una ventana.
"""

import ctypes
import os
import sys

from PIL import Image, ImageDraw

FONDO = "#f4efe2"
PAPEL = "#fffcf4"
TINTA = "#14231c"
SUAVE = "#55615a"
LINEA = "#d8ceb6"
NOCHE = "#0b1d5c"
CIELO = "#1445d2"
CREMA = "#fff8e7"
NIEBLA = "#c3cdf0"
SOL = "#ffd45c"
ORO = "#e2b23c"
ORO_HONDO = "#a87a17"
TEJA = "#c9562f"

TITULO = "Rubik ExtraBold"
TEXTO = "Atkinson Hyperlegible Next"


def recurso(nombre):
    """Ruta de un archivo de recursos/, también dentro del ejecutable."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "recursos", nombre)


def cargar_letras():
    from customtkinter import FontManager

    for archivo in ("Rubik-ExtraBold.ttf", "Atkinson-Regular.ttf", "Atkinson-Bold.ttf"):
        FontManager.load_font(recurso(archivo))


def titulo(tam):
    from customtkinter import CTkFont

    return CTkFont(family=TITULO, size=tam)


def texto(tam, negrita=False):
    from customtkinter import CTkFont

    return CTkFont(family=TEXTO, size=tam, weight="bold" if negrita else "normal")


def esquinas(imagen, radio):
    """Redondea el lado derecho, para que el dibujo termine igual que su tarjeta."""
    ancho, alto = imagen.size
    mascara = Image.new("L", (ancho, alto), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((-radio, 0, ancho - 1, alto - 1), radio, fill=255)
    return Image.composite(imagen.convert("RGB"), Image.new("RGB", (ancho, alto), FONDO), mascara)


def alto_util(ventana):
    """Alto de la pantalla sin la barra de tareas, en las unidades de la ventana.

    En un portátil de 1366 x 768 la ventana completa no cabría.
    """
    if sys.platform == "win32":
        zona = (ctypes.c_long * 4)()  # izquierda, arriba, derecha, abajo
        ctypes.windll.user32.SystemParametersInfoW(48, 0, zona, 0)  # SPI_GETWORKAREA
        alto = zona[3] - zona[1]
    else:
        alto = ventana.winfo_screenheight() - 60
    return int(alto / ventana._get_window_scaling())
