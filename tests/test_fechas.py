"""Las fechas salen en español y sin ceros de sobra en cualquier equipo."""

from datetime import datetime

import fechas

PASO = datetime(2027, 4, 1, 12, 0)


def test_fechas_en_espanol():
    assert fechas.dia_semana(PASO) == "jueves"
    assert fechas.dia_mes(PASO) == "1 de abril"
    assert fechas.dia_mes_corto(PASO) == "1 abr"
    assert fechas.completa(PASO) == "1 de abril de 2027, 12:00 p. m."


def test_hora_de_doce():
    horas = [fechas.solo_hora(PASO.replace(hour=h, minute=5)) for h in (0, 11, 12, 23)]
    assert horas == ["12:05 a. m.", "11:05 a. m.", "12:05 p. m.", "11:05 p. m."]
