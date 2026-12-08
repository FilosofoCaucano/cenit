"""Que el escritorio y el móvil digan siempre lo mismo.

La misma astronomía está escrita dos veces: en Python (solar.py, zenith.py) y
en JavaScript dentro de preview_movil.html. Son dos implementaciones que nadie
obliga a estar de acuerdo, y ya se separaron una vez —San Martín, Meta, 2035—
por algo tan pequeño como que round() redondea distinto en cada lenguaje. El
usuario que consultaba la fecha en el PC y en el celular veía días diferentes.

Aquí se corren los dos motores sobre las mismas entradas y se comparan. Las
tolerancias son deliberadamente severas: medidas, las dos implementaciones
coinciden hasta el último bit del punto flotante (~1e-15), así que cualquier
holgura mayor que eso solo serviría para dejar pasar una divergencia real.

El JavaScript se extrae en vivo del HTML (ver motor_js.py), no de una copia,
así que lo que se valida es el código que se instala en el teléfono.

Se comprobó que estas pruebas fallan de verdad introduciendo a mano, una por
una, tres divergencias en el motor de JavaScript: alterar un coeficiente de la
ecuación del centro, alterar la corrección por nutación, y cambiar la regla de
desempate por "siempre el día previo". Las tres se detectan.

Lo que NO distinguen —y conviene saberlo— es volver a escribir el desempate
con Math.round() sobre la fracción: es aritméticamente equivalente a comparar
|d0| con |d1| salvo en un empate exacto, y con coordenadas reales ese empate no
se da nunca. Esa variante queda cubierta por otra vía: el caso de San Martín
2035 tiene sus fechas fijadas en test_motor_solar.py, y aquí se comprueba que
el móvil coincide con ellas.
"""

from datetime import date, datetime, timedelta, timezone

import pytest

import lugares
import motor_js
import solar
import zenith

UTC = timezone.utc

# Coinciden hasta el ruido del punto flotante; se deja un par de órdenes de
# magnitud de margen sobre lo medido y nada más.
TOL_GRADOS = 1e-12
TOL_MINUTOS = 1e-12
TOL_MS = 0.01  # Python cuantiza a microsegundos vía timedelta; JS no

ANIOS = range(2026, 2031)

# Latitudes de prueba: la franja tropical entera, no solo Colombia. Incluye el
# borde exacto, donde los dos pasos se funden en uno y es fácil que un motor
# cuente dos y el otro uno.
LATITUDES_TROPICALES = [
    -23.437, -23.4, -23.0, -20.0, -15.0, -10.0, -5.0, -1.0,
    0.0,
    1.0, 5.0, 10.0, 15.0, 20.0, 23.0, 23.4, 23.437,
]


def instantes_de_prueba():
    """Una rejilla de instantes con paso primo, para no caer siempre a la misma hora."""
    momentos = []
    d = datetime(2026, 1, 1, tzinfo=UTC)
    while d.year < 2031:
        momentos.append(d)
        d += timedelta(days=17, hours=5, minutes=13, seconds=7)
    return momentos


@pytest.fixture(scope="module")
def instantes():
    return instantes_de_prueba()


# ----------------------------------------------------------- motor básico --


def test_las_constantes_son_las_mismas():
    """Que el límite del trópico y la zona horaria no se cambien en un solo lado."""
    fuente = motor_js.fuente_motor()
    assert "var LIMITE_TROPICO = %s;" % zenith.TROPIC_LIMIT in fuente
    assert "var TZ_COL = %d;" % (solar.COLOMBIA_TZ.utcoffset(None).total_seconds() / 3600) in fuente


def test_declinacion_y_ecuacion_del_tiempo_coinciden(instantes):
    js = motor_js.correr(
        "return ENTRADA.map(function (ms) {"
        "  var p = posicionSolar(diaJuliano(ms));"
        "  return [p.decl, p.eot];"
        "});",
        [d.timestamp() * 1000 for d in instantes],
    )

    for momento, (decl_js, eot_js) in zip(instantes, js):
        assert solar.declination(momento) == pytest.approx(decl_js, abs=TOL_GRADOS), momento
        assert solar.equation_of_time(momento) == pytest.approx(eot_js, abs=TOL_MINUTOS), momento


def test_elevacion_solar_coincide(instantes):
    """En varias latitudes a la vez: la fórmula depende de la latitud y del ángulo horario."""
    lugares_prueba = [(4.6097, -74.0817), (-4.2108, -69.9394), (12.5786, -81.6997)]
    entrada = [
        [d.timestamp() * 1000, lat, lon]
        for lat, lon in lugares_prueba
        for d in instantes
    ]

    js = motor_js.correr(
        "return ENTRADA.map(function (a) { return elevacionSolar(a[0], a[1], a[2]); });",
        entrada,
    )

    for (ms, lat, lon), elevacion_js in zip(entrada, js):
        momento = datetime.fromtimestamp(ms / 1000, UTC)
        esperado = solar.solar_elevation(momento, lat, lon)
        assert esperado == pytest.approx(elevacion_js, abs=TOL_GRADOS), (momento, lat)


def test_azimut_solar_coincide(instantes):
    """El azimut es más delicado que la elevación: sale de un atan2 y de un
    módulo 360, y el % de JavaScript devuelve negativo donde el de Python no.
    Si esa normalización se hace mal en un solo lado, la sombra de la app
    apuntaría al revés medio año."""
    lugares_prueba = [(4.6097, -74.0817), (-4.2108, -69.9394), (12.5786, -81.6997)]
    entrada = [
        [d.timestamp() * 1000, lat, lon]
        for lat, lon in lugares_prueba
        for d in instantes
    ]

    js = motor_js.correr(
        "return ENTRADA.map(function (a) {"
        "  return [azimutSolar(a[0], a[1], a[2]), azimutSombra(a[0], a[1], a[2])];"
        "});",
        entrada,
    )

    for (ms, lat, lon), (azimut_js, sombra_js) in zip(entrada, js):
        momento = datetime.fromtimestamp(ms / 1000, UTC)
        assert solar.solar_azimuth(momento, lat, lon) == pytest.approx(
            azimut_js, abs=TOL_GRADOS
        ), (momento, lat)
        assert solar.shadow_azimuth(momento, lat, lon) == pytest.approx(
            sombra_js, abs=TOL_GRADOS
        ), (momento, lat)
        assert 0.0 <= azimut_js < 360.0, "JS devolvió un azimut fuera del círculo"
        assert 0.0 <= sombra_js < 360.0, "JS devolvió un azimut de sombra fuera del círculo"


def test_los_rumbos_se_llaman_igual():
    """Que las dos apps le pongan el mismo nombre a la misma dirección.

    Se barre el círculo entero con paso fino, y con especial atención a las
    fronteras entre rumbos (22.5°, 67.5°...), que es donde el truncado de
    Python y el Math.floor de JavaScript podrían separarse. También entran
    valores negativos y mayores que 360, porque el % de JavaScript conserva el
    signo y el de Python no.
    """
    grados = [g / 4.0 for g in range(-1440, 2881)]
    grados += [22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5, 359.999]

    js = motor_js.correr("return ENTRADA.map(rumbo);", grados)

    for azimut, nombre_js in zip(grados, js):
        assert solar.rumbo(azimut) == nombre_js, "azimut %s" % azimut


def test_mediodia_solar_coincide():
    dias = [date(2026, 1, 1) + timedelta(days=i * 11) for i in range(120)]
    longitudes = [-66.0, -74.0817, -81.7]

    entrada = [[d.year, d.month, d.day, lon] for lon in longitudes for d in dias]
    js = motor_js.correr(
        # En JavaScript los meses van de 0 a 11; en Python, de 1 a 12.
        "return ENTRADA.map(function (a) { return mediodiaSolar(a[0], a[1] - 1, a[2], a[3]); });",
        entrada,
    )

    for (anio, mes, dia, lon), ms_js in zip(entrada, js):
        esperado = solar.solar_noon_utc(date(anio, mes, dia), lon).timestamp() * 1000
        assert esperado == pytest.approx(ms_js, abs=TOL_MS), (anio, mes, dia, lon)


# ---------------------------------------------------------- paso cenital --


def comparar_pasos(coordenadas, anios, etiquetas=None):
    """Compara los pasos cenitales de los dos motores para cada (lat, lon) y año.

    Es donde de verdad importa: lo único que la app le dice al usuario es una
    fecha, así que además de los instantes se compara el DÍA en hora de
    Colombia, que es lo que se muestra en pantalla. Dos instantes separados por
    milisegundos pueden caer en días distintos si uno queda a cada lado de la
    medianoche, y eso sería un fallo visible aunque los números casi coincidan.
    """
    entrada = [[lat, lon, anio] for lat, lon in coordenadas for anio in anios]
    js = motor_js.correr(
        "return ENTRADA.map(function (a) { return pasosCenitales(a[0], a[1], a[2]); });",
        entrada,
    )

    for indice, ((lat, lon, anio), pasos_js) in enumerate(zip(entrada, js)):
        quien = etiquetas[indice // len(list(anios))] if etiquetas else "lat %.4f" % lat
        contexto = "%s (%.4f, %.4f) en %d" % (quien, lat, lon, anio)

        pasos_py = zenith.find_zenith_passages(lat, lon, anio)
        assert len(pasos_py) == len(pasos_js), "%s: Python vio %d pasos y JS %d" % (
            contexto,
            len(pasos_py),
            len(pasos_js),
        )

        for paso_py, ms_js in zip(pasos_py, pasos_js):
            dia_py = paso_py.astimezone(solar.COLOMBIA_TZ).date()
            dia_js = datetime.fromtimestamp(ms_js / 1000, solar.COLOMBIA_TZ).date()
            assert dia_py == dia_js, "%s: el escritorio dice %s y el móvil %s" % (
                contexto,
                dia_py,
                dia_js,
            )
            assert paso_py.timestamp() * 1000 == pytest.approx(ms_js, abs=TOL_MS), contexto


def test_los_pasos_coinciden_en_todos_los_municipios():
    """Los 280 municipios que trae la app, en cinco años."""
    todos = lugares.todos()
    comparar_pasos(
        [(lat, lon) for _, _, lat, lon in todos],
        ANIOS,
        etiquetas=["%s, %s" % (m, d) for m, d, _, _ in todos],
    )


def test_los_pasos_coinciden_en_san_martin_meta_2035():
    """La regresión concreta que separó a los dos motores.

    Va aparte del barrido general para que, si vuelve a romperse, el nombre
    del test que falla diga exactamente qué pasó.
    """
    comparar_pasos([(3.6964, -73.6996)], [2035], etiquetas=["San Martín, Meta"])


def test_los_pasos_coinciden_fuera_de_los_tropicos():
    """Los dos motores deben coincidir también en que no hay nada que mostrar."""
    comparar_pasos([(40.4, -3.7), (-34.6, -58.4), (23.5, -74.0), (-23.5, -74.0)], [2026])


@pytest.mark.lento
def test_los_pasos_coinciden_en_toda_la_franja_tropical():
    """Barrido ancho: toda la franja, todas las longitudes, veinticinco años.

    Colombia es un recorte pequeño del espacio de entradas. Los empates que
    hacen divergir a los dos motores aparecen en latitudes concretas, y salen
    mucho antes barriendo la franja entera que esperando a que le toque a un
    municipio real.
    """
    coordenadas = [
        (lat, lon)
        for lat in LATITUDES_TROPICALES
        for lon in (-180.0, -81.7, -74.0, -66.0, 0.0, 100.0)
    ]
    comparar_pasos(coordenadas, range(2026, 2051))
