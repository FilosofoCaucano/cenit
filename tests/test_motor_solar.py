"""El motor solar de Python contra la astronomía, no contra sí mismo.

Estas pruebas no comparan con una salida grabada de una corrida anterior (eso
solo detecta cambios, no errores): comparan con valores que se pueden verificar
en cualquier efeméride —solsticios, equinoccios, la ecuación del tiempo— y con
la definición física del fenómeno, que es que en el instante calculado el sol
esté de verdad en el cenit.
"""

from datetime import date, datetime, timedelta, timezone

import pytest

import lugares
import solar
import zenith

UTC = timezone.utc

# En qué años se prueba. Se empieza más allá del año de escritura a propósito:
# lo que se quiere garantizar es que la app no caduque.
ANIOS = range(2026, 2036)


def mediodia(y, m, d):
    return datetime(y, m, d, 12, tzinfo=UTC)


# --------------------------------------------------------------- efemérides --


def test_dia_juliano_en_j2000():
    """J2000.0 es, por definición, el 1 de enero de 2000 a las 12:00 UTC."""
    assert solar.julian_day(mediodia(2000, 1, 1)) == pytest.approx(2451545.0)


def test_dia_juliano_avanza_un_dia_por_dia():
    uno = solar.julian_day(mediodia(2026, 3, 20))
    otro = solar.julian_day(mediodia(2026, 3, 21))
    assert otro - uno == pytest.approx(1.0)


@pytest.mark.parametrize(
    "fecha, declinacion_esperada",
    [
        ((2026, 3, 20), 0.0),      # equinoccio de marzo
        ((2026, 6, 21), 23.44),    # solsticio de junio: sol sobre Cáncer
        ((2026, 9, 22), 0.0),      # equinoccio de septiembre
        ((2026, 12, 21), -23.44),  # solsticio de diciembre: sol sobre Capricornio
    ],
)
def test_declinacion_en_solsticios_y_equinoccios(fecha, declinacion_esperada):
    """La declinación al mediodía UTC de las cuatro fechas ancla del año.

    El margen de 0.2° absorbe que el instante exacto del solsticio o el
    equinoccio no cae a las 12:00 UTC de ese día, sino a cualquier hora.
    """
    assert solar.declination(mediodia(*fecha)) == pytest.approx(
        declinacion_esperada, abs=0.2
    )


def test_la_declinacion_nunca_sale_de_los_tropicos():
    """La declinación solar está acotada por la oblicuidad de la eclíptica."""
    dia = date(2026, 1, 1)
    while dia.year == 2026:
        assert abs(solar.declination(mediodia(dia.year, dia.month, dia.day))) <= 23.44
        dia += timedelta(days=1)


@pytest.mark.parametrize(
    "fecha, minutos_esperados",
    [
        ((2026, 2, 11), -14.2),  # el sol va lo más atrasado del año
        ((2026, 5, 14), 3.7),
        ((2026, 7, 26), -6.5),
        ((2026, 11, 3), 16.5),   # el sol va lo más adelantado del año
    ],
)
def test_ecuacion_del_tiempo_en_sus_extremos(fecha, minutos_esperados):
    """Los cuatro extremos del analema, que es donde más se nota el error si lo hay."""
    assert solar.equation_of_time(mediodia(*fecha)) == pytest.approx(
        minutos_esperados, abs=0.3
    )


def test_el_mediodia_solar_es_el_momento_mas_alto_del_dia():
    """Definición de mediodía solar: no hay instante del día con el sol más alto.

    Se comprueba de verdad, barriendo el día minuto a minuto, en vez de confiar
    en la fórmula que lo calcula.
    """
    lat, lon = 4.6097, -74.0817  # Bogotá
    dia = date(2026, 8, 15)
    noon = solar.solar_noon_utc(dia, lon)
    altura_al_mediodia = solar.solar_elevation(noon, lat, lon)

    for minuto in range(-360, 361, 1):
        if abs(minuto) < 1:
            continue
        otra = solar.solar_elevation(noon + timedelta(minutes=minuto), lat, lon)
        assert otra < altura_al_mediodia


# ----------------------------------------------------------- paso cenital --


def test_fuera_de_los_tropicos_no_hay_paso_cenital():
    """Madrid, Nueva York o Buenos Aires nunca ven el sol en el cenit."""
    for lat in (40.4, -34.6, 23.5, -23.5, 89.0):
        assert zenith.find_zenith_passages(lat, -74.0, 2026) == []


def test_todo_municipio_de_colombia_tiene_dos_pasos_al_anio():
    """Colombia entera está dentro de la franja tropical, sin rozar el borde."""
    for municipio, depto, lat, lon in lugares.todos():
        for anio in ANIOS:
            pasos = zenith.find_zenith_passages(lat, lon, anio)
            assert len(pasos) == 2, "%s, %s en %d dio %d pasos" % (
                municipio,
                depto,
                anio,
                len(pasos),
            )


def test_en_el_instante_calculado_el_sol_esta_en_el_cenit():
    """La prueba de fondo: que el fenómeno ocurra de verdad cuando se anuncia.

    No llega a 90° exactos porque el paso cae en el día en que el sol pasa MÁS
    cerca del cenit, no en el instante exacto del cruce, que casi siempre cae
    entre dos mediodías. Ese redondeo a día entero deja hasta ~0.2° de resto:
    es la mitad de lo que la declinación se mueve en un día.
    """
    for municipio, depto, lat, lon in lugares.todos():
        for anio in ANIOS:
            for paso in zenith.find_zenith_passages(lat, lon, anio):
                elevacion = solar.solar_elevation(paso, lat, lon)
                assert elevacion > 89.7, "%s, %s en %d: el sol solo llegó a %.3f°" % (
                    municipio,
                    depto,
                    anio,
                    elevacion,
                )


def test_los_dos_pasos_caen_en_mitades_opuestas_del_anio():
    """Uno con el sol subiendo hacia junio y otro bajando hacia diciembre.

    Es lo que promete la interfaz al etiquetarlos, y solo se cumple porque
    Colombia está al norte del ecuador o muy cerca.
    """
    for municipio, depto, lat, lon in lugares.todos():
        if lat < 0:
            continue  # los pocos municipios al sur del ecuador van al revés
        for anio in ANIOS:
            primero, segundo = zenith.find_zenith_passages(lat, lon, anio)
            assert primero < segundo
            assert solar.declination(primero + timedelta(days=1)) > solar.declination(primero)
            assert solar.declination(segundo + timedelta(days=1)) < solar.declination(segundo)


def test_en_el_ecuador_los_pasos_caen_en_los_equinoccios():
    """A latitud 0 el paso cenital ES el equinoccio: la declinación vale 0 en ambos."""
    primero, segundo = zenith.find_zenith_passages(0.0, -74.0, 2026)
    assert (primero.month, primero.day) == (3, 20)
    assert (segundo.month, segundo.day) == (9, 22)


def test_cuanto_mas_al_norte_mas_juntos_los_pasos_alrededor_de_junio():
    """Cerca del trópico de Cáncer los dos pasos se acercan hasta casi fundirse.

    En el trópico exacto serían uno solo, el solsticio. Es la razón de que el
    fenómeno solo exista entre los trópicos, y conviene que el código lo
    refleje y no solo el texto de la interfaz.
    """
    separaciones = []
    for lat in (0.0, 5.0, 10.0, 13.0, 20.0, 23.0):
        primero, segundo = zenith.find_zenith_passages(lat, -74.0, 2026)
        separaciones.append((segundo - primero).days)

    assert separaciones == sorted(separaciones, reverse=True)
    assert separaciones[-1] < 30  # a 23° ya están a menos de un mes


def test_el_proximo_paso_siempre_esta_en_el_futuro():
    lat, lon = 4.6097, -74.0817
    for dias in range(0, 400, 7):
        ahora = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=dias)
        siguiente = zenith.next_zenith_passage(lat, lon, ahora)
        assert siguiente is not None
        assert siguiente > ahora


def test_el_proximo_paso_cruza_bien_el_fin_de_anio():
    """El segundo paso de Bogotá es en septiembre: en octubre ya hay que ir al año siguiente."""
    ahora = datetime(2026, 10, 15, tzinfo=UTC)
    siguiente = zenith.next_zenith_passage(4.6097, -74.0817, ahora)
    assert siguiente.year == 2027


def test_sin_paso_cenital_no_hay_proximo_paso():
    assert zenith.next_zenith_passage(40.4, -3.7, datetime(2026, 1, 1, tzinfo=UTC)) is None


def test_regresion_san_martin_meta_2035():
    """El caso que rompió la paridad entre escritorio y móvil.

    Los dos días candidatos quedan a 0.1943° del cenit y los separa 1.4e-5°.
    round() de Python redondea al par y Math.round() de JS redondea hacia
    arriba, así que cada plataforma elegía un día distinto. Ahora se comparan
    distancias, que no depende del modo de redondeo. Si alguien vuelve a meter
    un round() aquí, esta prueba lo caza.
    """
    pasos = zenith.find_zenith_passages(3.6964, -73.6996, 2035)
    fechas_locales = [p.astimezone(solar.COLOMBIA_TZ).date() for p in pasos]
    assert fechas_locales == [date(2035, 3, 29), date(2035, 9, 13)]


# ------------------------------------------------------- dónde está el sol --


def azimut_al_mediodia(lat, lon, dia):
    return solar.solar_azimuth(solar.solar_noon_utc(dia, lon), lat, lon)


def test_por_la_mañana_el_sol_esta_al_este_y_por_la_tarde_al_oeste():
    lat, lon = 4.6097, -74.0817
    noon = solar.solar_noon_utc(date(2026, 3, 20), lon)

    for horas in (1, 2, 3, 4, 5):
        assert 0 < solar.solar_azimuth(noon - timedelta(hours=horas), lat, lon) < 180
        assert 180 < solar.solar_azimuth(noon + timedelta(hours=horas), lat, lon) < 360


def test_en_el_solsticio_de_junio_el_sol_del_mediodia_queda_al_norte():
    """Toda Colombia está al sur del trópico de Cáncer, así que en junio el sol
    del mediodía se pasa de largo por el norte y las sombras apuntan al sur."""
    for municipio, depto, lat, lon in lugares.todos():
        azimut = azimut_al_mediodia(lat, lon, date(2026, 6, 21))
        assert min(azimut, 360 - azimut) < 1.0, "%s, %s: azimut %.2f°" % (
            municipio,
            depto,
            azimut,
        )


def test_en_el_solsticio_de_diciembre_el_sol_del_mediodia_queda_al_sur():
    for municipio, depto, lat, lon in lugares.todos():
        azimut = azimut_al_mediodia(lat, lon, date(2026, 12, 21))
        assert abs(azimut - 180) < 1.0, "%s, %s: azimut %.2f°" % (municipio, depto, azimut)


def test_la_sombra_del_mediodia_se_da_vuelta_en_el_paso_cenital():
    """El hecho que hace reconocible el fenómeno a simple vista.

    Entre los dos pasos el sol del mediodía queda al norte y la sombra apunta
    al sur; fuera de ese intervalo, al revés. El día del paso es la frontera.

    Se mira a diez días de cada paso y no justo en el borde: pegado al paso el
    sol está tan cerca del cenit que la sombra es de milímetros y su dirección,
    aunque bien calculada, no significa nada en la práctica.
    """
    for municipio, depto, lat, lon in lugares.todos():
        primero, segundo = zenith.find_zenith_passages(lat, lon, 2026)
        dia_primero = primero.astimezone(solar.COLOMBIA_TZ).date()
        dia_segundo = segundo.astimezone(solar.COLOMBIA_TZ).date()

        entre = solar.shadow_azimuth(
            solar.solar_noon_utc(dia_primero + timedelta(days=10), lon), lat, lon
        )
        antes = solar.shadow_azimuth(
            solar.solar_noon_utc(dia_primero - timedelta(days=10), lon), lat, lon
        )
        despues = solar.shadow_azimuth(
            solar.solar_noon_utc(dia_segundo + timedelta(days=10), lon), lat, lon
        )

        contexto = "%s, %s" % (municipio, depto)
        assert abs(entre - 180) < 20, "%s: entre los pasos la sombra apunta a %.1f°, no al sur" % (
            contexto,
            entre,
        )
        for nombre, azimut in (("antes", antes), ("después", despues)):
            assert min(azimut, 360 - azimut) < 20, (
                "%s: %s del paso la sombra apunta a %.1f°, no al norte"
                % (contexto, nombre, azimut)
            )


def test_la_sombra_apunta_justo_al_contrario_que_el_sol():
    lat, lon = 4.6097, -74.0817
    noon = solar.solar_noon_utc(date(2026, 8, 15), lon)

    for minutos in range(-300, 301, 37):
        momento = noon + timedelta(minutes=minutos)
        sol = solar.solar_azimuth(momento, lat, lon)
        sombra = solar.shadow_azimuth(momento, lat, lon)
        assert (sombra - sol) % 360 == pytest.approx(180.0)


def test_el_azimut_siempre_cae_en_el_circulo():
    lat, lon = 4.6097, -74.0817
    inicio = datetime(2026, 1, 1, tzinfo=UTC)
    for horas in range(0, 24 * 365, 7):
        azimut = solar.solar_azimuth(inicio + timedelta(hours=horas), lat, lon)
        assert 0.0 <= azimut < 360.0


def test_en_el_equinoccio_el_sol_sale_por_el_este_y_se_pone_por_el_oeste():
    """Los dos únicos días del año en que eso es verdad en cualquier parte del mundo."""
    lat, lon = 4.6097, -74.0817
    noon = solar.solar_noon_utc(date(2026, 3, 20), lon)

    def azimut_al_cruzar_el_horizonte(paso):
        momento = noon
        while solar.solar_elevation(momento, lat, lon) > 0:
            momento += timedelta(minutes=paso)
        return solar.solar_azimuth(momento, lat, lon)

    assert azimut_al_cruzar_el_horizonte(-1) == pytest.approx(90, abs=1.0)   # salida
    assert azimut_al_cruzar_el_horizonte(+1) == pytest.approx(270, abs=1.0)  # puesta


# ---------------------------------------------------------------- sombras --


def test_sin_sombra_con_el_sol_en_el_cenit():
    assert solar.shadow_length(1.7, 90.0) == pytest.approx(0.0, abs=1e-9)


def test_la_sombra_crece_a_medida_que_baja_el_sol():
    largos = [solar.shadow_length(1.7, grados) for grados in (80, 60, 45, 30, 10)]
    assert largos == sorted(largos)


def test_a_45_grados_la_sombra_mide_lo_mismo_que_el_objeto():
    assert solar.shadow_length(1.7, 45.0) == pytest.approx(1.7)


def test_no_hay_sombra_con_el_sol_bajo_el_horizonte():
    assert solar.shadow_length(1.7, -5.0) is None
    assert solar.shadow_length(1.7, 0.0) is None


def test_el_dia_del_paso_la_sombra_del_mediodia_es_despreciable():
    """Lo que la app promete: ese día, al mediodía, no proyectás sombra.

    Menos de un centímetro para una persona de 1.70 m.
    """
    for municipio, depto, lat, lon in lugares.todos():
        paso = zenith.find_zenith_passages(lat, lon, 2026)[0]
        largo = solar.shadow_length(1.7, solar.solar_elevation(paso, lat, lon))
        assert largo < 0.01, "%s, %s: sombra de %.3f m" % (municipio, depto, largo)
