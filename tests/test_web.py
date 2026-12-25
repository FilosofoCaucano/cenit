"""La página web, que es también la app de Android.

Lo primero se revisa con Node. Lo demás abre la página en un navegador de
verdad: hace falta `pip install playwright` y `playwright install chromium`
(o CENIT_NAVEGADOR=chrome para usar el Chrome ya instalado).
"""

import functools
import http.server
import json
import os
import re
import subprocess
import threading

import pytest

import lugares
import mapsim

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(RAIZ, "web")


def test_los_municipios_son_los_mismos_del_escritorio():
    guion = 'const fs=require("fs"),vm=require("vm"),c={};vm.createContext(c);vm.runInContext(fs.readFileSync("lugares.js","utf8"),c);console.log(JSON.stringify(c.DEPTOS))'
    salida = subprocess.run(["node", "-e", guion], cwd=WEB, capture_output=True, text=True, encoding="utf-8", check=True)
    web = {d: [(m["n"], m["lat"], m["lon"]) for m in ms] for d, ms in json.loads(salida.stdout).items()}
    assert web == {d: [tuple(m) for m in ms] for d, ms in lugares.DEPARTAMENTOS.items()}


def test_sin_internet_se_guardan_todos_los_archivos():
    """Un archivo nuevo que no esté en la lista de sw.js no abriría sin señal."""
    with open(os.path.join(WEB, "sw.js"), encoding="utf-8") as f:
        guardados = set(re.findall(r"'([\w./-]+\.\w+)'", f.read()))
    with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
        usados = set(re.findall(r'(?:src|href)="([\w./-]+\.\w+)"', f.read()))
    assert usados - guardados == set()
    assert all(os.path.exists(os.path.join(WEB, a)) for a in guardados)


# ------------------------------------------------------------ navegador --


class Callado(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@pytest.fixture(scope="module")
def sitio():
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Callado, directory=WEB))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d/" % servidor.server_address[1]
    servidor.shutdown()


@pytest.fixture(scope="module")
def navegador():
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as p:
        yield (n := p.chromium.launch(channel=os.environ.get("CENIT_NAVEGADOR")))
        n.close()


@pytest.fixture
def pagina(navegador, sitio):
    # En otra zona horaria a propósito: las fechas son siempre las de Colombia.
    contexto = navegador.new_context(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
        locale="es-CO", timezone_id="Asia/Tokyo", reduced_motion="reduce",
    )
    p, errores = contexto.new_page(), []
    p.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
    p.on("pageerror", lambda e: errores.append(str(e)))
    p.goto(sitio + "#cali")
    yield p
    contexto.close()
    assert errores == []


def test_al_mediodia_del_paso_la_sombra_desaparece(pagina):
    assert pagina.inner_text("#lugarNombre") == "Cali, Valle del Cauca"
    assert re.fullmatch(r"0 cm|1 cm", pagina.inner_text("#leeSombra").replace("\xa0", " "))
    assert "desapareció" in pagina.inner_text("#nota")


def test_los_280_municipios_se_dibujan_en_cualquier_ancho(pagina):
    for ancho in (320, 390, 1366):
        pagina.set_viewport_size({"width": ancho, "height": 800})
        pagina.wait_for_timeout(200)
        assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"), ancho
    malos = pagina.evaluate(
        """() => {
          const malos = [];
          for (const boton of Object.values(DEPTOS).flat()) {
            location.hash = boton.id;
            window.dispatchEvent(new HashChangeEvent('hashchange'));
            const dibujo = ['escena', 'curva', 'globo'].map(id => document.getElementById(id).innerHTML).join('');
            if (/NaN|undefined/.test(dibujo + document.body.innerText)) malos.push(boton.id);
            if (!document.getElementById('nota').textContent.includes('desapareció')) malos.push(boton.id + ' con sombra');
          }
          return malos;
        }"""
    )
    assert malos == []


def test_buscar_sin_tildes_y_volver_con_el_boton_atras(pagina):
    pagina.tap("#lugar")
    pagina.fill("#buscar", "POPAYAN")
    assert "Popayán" in pagina.inner_text("#lista")
    pagina.go_back()
    assert pagina.inner_text("#hojaTitulo") == "¿Dónde estás?"
    pagina.go_back()
    assert not pagina.evaluate("document.getElementById('hoja').open")
    assert pagina.url.endswith("#cali")


def test_recuerda_el_municipio(pagina, sitio):
    pagina.tap("#lugar")
    pagina.fill("#buscar", "leticia")
    pagina.tap("#lista button")
    pagina.goto("about:blank")
    pagina.goto(sitio)
    assert pagina.inner_text("#lugarNombre") == "Leticia, Amazonas"


def test_el_archivo_de_calendario_trae_los_dos_dias(pagina):
    ics = pagina.evaluate("() => { const l = Cenit.porId('cali'); return Cenit.calendario(l, Cenit.pasosDesde(l, Date.UTC(2027, 0, 1), 2), 0); }")
    assert ics.count("BEGIN:VEVENT") == 2 and ics.count("BEGIN:VALARM") == 4
    assert "DTSTART:20270329T171" in ics and "DTSTART:20270914T170" in ics
    assert "TRIGGER;VALUE=DATE-TIME:20270329T000000Z" in ics        # 7 p. m. del día anterior en Colombia
    assert all(len(r.encode()) <= 75 for r in ics.split("\r\n")) and "\n" not in ics.replace("\r\n", "")


def test_el_globo_del_escritorio_abre_sin_internet(navegador, tmp_path):
    archivo = tmp_path / "globo.html"
    archivo.write_text(mapsim.pagina(3.43, -76.52, "Cali, Valle del Cauca"), encoding="utf-8")
    contexto = navegador.new_context(offline=True)
    p, pedidos = contexto.new_page(), []
    p.on("request", lambda r: pedidos.append(r.url) if r.url.startswith("http") else None)
    p.goto(archivo.as_uri())
    p.wait_for_selector(".geo .land path", state="attached")
    assert len(p.get_attribute(".geo .land path", "d")) > 5000      # los continentes, no un mapa vacío
    assert pedidos == []
    contexto.close()
