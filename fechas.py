"""Fechas en el idioma de la app, sin depender del locale de la máquina.

strftime("%B") devuelve el mes en el idioma que tenga configurado el sistema, y
Python arranca sin locale: en un equipo cualquiera salía "01 de April de 2026".
En un ejecutable que se reparte a desconocidos eso además es inconsistente —
cada quien vería una cosa—, y setlocale no sirve de red de seguridad porque el
nombre del locale español cambia entre Windows y Linux y puede no estar
instalado. Con una tabla propia el resultado es el mismo en todas partes.
"""

import idiomas

MESES = {
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
    "en": "January February March April May June July August September October November December".split(),
    "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
}

SEMANA = {
    "es": "lunes martes miércoles jueves viernes sábado domingo".split(),
    "en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
    "pt": "segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo".split(),
}


def _hora12(dt):
    """Hora en formato de 12 horas, como se escribe en Colombia. En Brasil van 24."""
    if idiomas.actual == "pt":
        return f"{dt.hour}h{dt.minute:02d}"
    hora = dt.hour % 12 or 12
    if idiomas.actual == "en":
        return f"{hora}:{dt.minute:02d} {'am' if dt.hour < 12 else 'pm'}"
    sufijo = "a. m." if dt.hour < 12 else "p. m."
    return f"{hora}:{dt.minute:02d} {sufijo}"


def solo_hora(dt):
    """'12:00 p. m.'"""
    return _hora12(dt)


def dia_semana(dt):
    """'jueves'"""
    return SEMANA[idiomas.actual][dt.weekday()]


def dia_mes(dt):
    """'1 de abril'"""
    mes = MESES[idiomas.actual][dt.month - 1]
    return f"{dt.day} {mes}" if idiomas.actual == "en" else f"{dt.day} de {mes}"


def dia_mes_anio(dt):
    """'1 de abril de 2026'"""
    return f"{dia_mes(dt)} {dt.year}" if idiomas.actual == "en" else f"{dia_mes(dt)} de {dt.year}"


def completa(dt):
    """'1 de abril de 2026, 12:00 p. m.'"""
    return f"{dia_mes_anio(dt)}, {_hora12(dt)}"


def dia_mes_corto(dt):
    """'1 abr'"""
    return f"{dt.day} {MESES[idiomas.actual][dt.month - 1][:3]}"
