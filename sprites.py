# sprites.py
"""Rutas de las miniaturas de héroes y enemigos.

Los archivos usan el nombre en minúsculas, con guiones bajos y sin tildes
(p. ej. "Alacran Titán" -> imagenes/bestiario/alacran_titan.png).
"""
import unicodedata


def _slug(texto):
    texto = unicodedata.normalize("NFKD", texto.split("#")[0].strip())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().replace(" ", "_")


def ruta_heroe(clase):
    return f"imagenes/{_slug(clase)}.png"


def ruta_enemigo(nombre):
    return f"imagenes/bestiario/{_slug(nombre)}.png"


def img_heroe(clase, css="miniatura"):
    return f'<img class="{css}" src="{ruta_heroe(clase)}" alt="{clase}" loading="lazy" onerror="this.hidden=true">'


def img_enemigo(nombre, css="miniatura"):
    return f'<img class="{css}" src="{ruta_enemigo(nombre)}" alt="{_nombre(nombre)}" loading="lazy" onerror="this.hidden=true">'


def _nombre(nombre):
    return nombre.split("#")[0].strip()
