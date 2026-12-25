"""Las fechas salen en el idioma de la app y sin ceros de sobra en cualquier equipo."""

from datetime import datetime

import fechas
import idiomas

PASO = datetime(2027, 4, 1, 12, 0)


def test_fechas_en_espanol():
    assert fechas.dia_semana(PASO) == "jueves"
    assert fechas.dia_mes(PASO) == "1 de abril"
    assert fechas.dia_mes_corto(PASO) == "1 abr"
    assert fechas.completa(PASO) == "1 de abril de 2027, 12:00 p. m."


def test_hora_de_doce():
    horas = [fechas.solo_hora(PASO.replace(hour=h, minute=5)) for h in (0, 11, 12, 23)]
    assert horas == ["12:05 a. m.", "11:05 a. m.", "12:05 p. m.", "11:05 p. m."]


def test_fechas_en_ingles_y_portugues():
    vistas = {}
    for idioma in ("en", "pt"):
        idiomas.poner(idioma)
        vistas[idioma] = (fechas.dia_semana(PASO), fechas.completa(PASO), fechas.dia_mes_corto(PASO))
    idiomas.poner("es")
    assert vistas["en"] == ("Thursday", "1 April 2027, 12:00 pm", "1 Apr")
    assert vistas["pt"] == ("quinta-feira", "1 de abril de 2027, 12h00", "1 abr")
