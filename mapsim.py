"""Globo 3D: el sol al mediodía, a lo largo del año, visto sobre un municipio.

Se arma con Plotly y se abre en el navegador del sistema. El mapa va incluido
(recursos/mundo.json, de Natural Earth): Plotly lo descarga de internet cada
vez y sin conexión el globo salía vacío.
"""

import base64
import pathlib
import tempfile
import webbrowser
from datetime import datetime, timedelta, timezone

import plotly.graph_objects as go

import fechas
import solar
import tema
from idiomas import t

TROPICO = 23.437
LETRA = '"Atkinson Hyperlegible Next", "Segoe UI", sans-serif'


def _paralelo(latitud, nombre, trazo):
    lons = list(range(-180, 181, 2))
    return go.Scattergeo(
        lon=lons, lat=[latitud] * len(lons), mode="lines",
        line=dict(width=1.5, color=tema.CREMA, dash=trazo), name=nombre, hoverinfo="name",
    )


def _punto_subsolar(utc):
    """Dónde está el sol en el cenit en ese instante."""
    minutos = utc.hour * 60 + utc.minute + utc.second / 60
    lon = (720 - minutos - solar.equation_of_time(utc)) / 4
    return solar.declination(utc), ((lon + 180) % 360) - 180


def _sol(latitud, longitud):
    return go.Scattergeo(
        lon=[longitud], lat=[latitud], mode="markers", name=t("El sol al mediodía"), hoverinfo="name",
        marker=dict(size=24, color=tema.SOL, line=dict(width=3, color=tema.CREMA)),
    )


def armar_globo(lat, lon, nombre):
    hoy = datetime.now(solar.COLOMBIA_TZ).date()
    dias = [datetime(hoy.year, 1, 1, tzinfo=timezone.utc) + timedelta(days=i) for i in range(0, 365, 3)]
    actual = min(range(len(dias)), key=lambda i: abs((dias[i].date() - hoy).days))

    cuadros, pasos = [], []
    for dia in dias:
        # A la hora en que el sol cruza el meridiano del municipio
        mediodia = solar.solar_noon_utc(dia.date(), lon)
        rotulo = fechas.dia_mes(dia)
        cuadros.append(go.Frame(data=[_sol(*_punto_subsolar(mediodia))], traces=[4], name=rotulo))
        pasos.append(dict(
            method="animate", label=rotulo,
            args=[[rotulo], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))],
        ))

    fig = go.Figure(
        data=[
            _paralelo(0, t("Ecuador"), "solid"),
            _paralelo(TROPICO, t("Trópico de Cáncer"), "dot"),
            _paralelo(-TROPICO, t("Trópico de Capricornio"), "dot"),
            go.Scattergeo(
                lon=[lon], lat=[lat], mode="markers+text", text=[f"<b>{nombre}</b>"], textposition="middle right",
                marker=dict(size=11, color=tema.TEJA, line=dict(width=2, color=tema.CREMA)), name=nombre, hoverinfo="name",
            ),
            cuadros[actual].data[0],
        ],
        frames=cuadros,
    )
    fig.update_geos(
        projection_type="orthographic",
        projection_rotation=dict(lon=lon, lat=lat, roll=0),
        showland=True, landcolor="#4f9f68",
        showocean=True, oceancolor="#2459dd",
        showcoastlines=False, showlakes=False, showframe=False,
        showcountries=True, countrycolor=tema.SOL, countrywidth=2,  # solo trae a Colombia
        bgcolor="rgba(0,0,0,0)",
    )
    fig.update_layout(
        title=dict(
            text=f"<b>{t('El sol del mediodía a lo largo del año')}</b><br>"
            f"<span style='font-size:17px'>{t('Los días que pasa justo encima de {nombre}, nada tiene sombra', nombre=nombre)}</span>",
            x=0.5, y=0.955, xanchor="center", font=dict(size=26),
        ),
        paper_bgcolor=tema.NOCHE,
        font=dict(family=LETRA, size=16, color=tema.CREMA),
        showlegend=False,
        margin=dict(l=20, r=20, t=100, b=20),
        updatemenus=[dict(
            type="buttons", showactive=False, x=0.5, y=0, xanchor="center", yanchor="top", pad=dict(t=112),
            bgcolor=tema.ORO, bordercolor=tema.ORO, font=dict(size=17, color=tema.TINTA),
            buttons=[dict(
                label=t("Ver todo el año"), method="animate",
                args=[None, dict(frame=dict(duration=70, redraw=True), transition=dict(duration=0), mode="immediate")],
            )],
        )],
        sliders=[dict(
            steps=pasos, active=actual, x=0.5, len=0.6, xanchor="center", y=0, pad=dict(t=8),
            currentvalue=dict(prefix="", xanchor="center", offset=14, font=dict(size=20, color=tema.CREMA)),
            bgcolor=tema.CREMA, activebgcolor=tema.SOL, bordercolor=tema.CREMA,
            ticklen=0, minorticklen=0, tickcolor=tema.NOCHE, font=dict(size=1, color=tema.NOCHE),
        )],
    )
    return fig


def pagina(lat, lon, nombre):
    """El globo como una página completa que abre sin conexión."""
    html = armar_globo(lat, lon, nombre).to_html(auto_play=False, config=dict(displayModeBar=False, responsive=True))
    with open(tema.recurso("mundo.json"), encoding="utf-8") as f:
        mundo = f.read()
    letras = "".join(
        '@font-face{font-family:"Atkinson Hyperlegible Next";font-weight:%d;src:url(data:font/ttf;base64,%s)}'
        % (peso, base64.b64encode(pathlib.Path(tema.recurso(archivo)).read_bytes()).decode())
        for peso, archivo in ((400, "Atkinson-Regular.ttf"), (700, "Atkinson-Bold.ttf"))
    )
    # Plotly busca aquí el mapa antes de pedirlo a internet
    cabeza = (
        f"<head><title>Cenit: {nombre}</title><style>{letras}html,body{{margin:0;height:100%;background:{tema.NOCHE}}}</style>"
        f"<script>window.PlotlyGeoAssets={{topojson:{{world_110m:{mundo}}}}}</script>"
    )
    return html.replace("<head>", cabeza, 1)


def abrir_globo(lat, lon, nombre):
    ruta = pathlib.Path(tempfile.gettempdir(), "cenit_globo.html")
    ruta.write_text(pagina(lat, lon, nombre), encoding="utf-8")
    # as_uri() en vez de componer "file:///" + ruta: en Linux la ruta ya
    # empieza por "/" y salía file:////tmp/... con cuatro barras.
    webbrowser.open(ruta.as_uri())
