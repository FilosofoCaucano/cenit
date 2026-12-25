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


def test_los_tres_idiomas_tienen_los_mismos_textos():
    guion = """const fs=require("fs"),vm=require("vm"),nada=()=>{},e={setAttribute:nada};
      const c={location:{search:""},localStorage:{getItem:nada},navigator:{language:"es"},URLSearchParams,document:{documentElement:e}};
      vm.createContext(c);vm.runInContext(fs.readFileSync("idiomas.js","utf8"),c);
      const forma=o=>Object.keys(o).map(k=>k+":"+(typeof o[k]==="object"?Object.keys(o[k]).length:typeof o[k])).sort();
      console.log(JSON.stringify({f:Object.values(c.FRASES).map(forma),h:Object.values(c.FIJOS).map(forma),claves:Object.keys(c.FIJOS.en)}))"""
    salida = subprocess.run(["node", "-e", guion], cwd=WEB, capture_output=True, text=True, encoding="utf-8", check=True)
    d = json.loads(salida.stdout)
    assert d["f"][0] == d["f"][1] == d["f"][2] and d["h"][0] == d["h"][1]
    with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
        usadas = set(re.findall(r'data-t(?:-aria|-pista)?="(\w+)"', f.read()))
    assert usadas | {"titulo", "resumen"} == set(d["claves"])


@pytest.mark.parametrize("idioma, titulo, nota, frase", [
    ("en", "Why it happens", "Your shadow disappeared", "On Monday 29 March at 12:"),
    ("pt", "Por que acontece", "Sua sombra desapareceu", "Segunda-feira, 29 de março, às 12h"),
])
def test_habla_otros_idiomas(pagina, sitio, idioma, titulo, nota, frase):
    pagina.select_option("#idioma", idioma)
    pagina.wait_for_function("idioma => IDIOMA === idioma", arg=idioma)
    assert pagina.inner_text(".porque h2") == titulo
    assert nota in pagina.inner_text("#nota")
    assert pagina.url.endswith("#cali")
    assert pagina.evaluate("T.cuando(T.semana[1], T.larga(29, T.mesesLargo[2]), T.hora(12, '10'))").startswith(frase)
    for ancho in (320, 390, 1366):
        pagina.set_viewport_size({"width": ancho, "height": 800})
        pagina.wait_for_timeout(200)
        assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"), ancho
    assert "undefined" not in pagina.inner_text("body")
    pagina.goto(sitio + "?lang=es#cali")
    assert pagina.inner_text(".porque h2") == "Por qué pasa"


# Lo que la app de Android le pone a la página, con las notificaciones de mentira
COMO_APP = """
window.puestos = JSON.parse(sessionStorage.puestos || '{}'); window.quitados = [];
const guardar = () => { sessionStorage.puestos = JSON.stringify(puestos); };
window.Capacitor = { isNativePlatform: () => true, Plugins: { LocalNotifications: {
  requestPermissions: async () => ({ display: 'granted' }),
  getPending: async () => ({ notifications: Object.keys(puestos).map(id => ({ id: +id })) }),
  schedule: async o => { o.notifications.forEach(n => { puestos[n.id] = { texto: n.title + ' ' + n.body, hora: +n.schedule.at }; }); guardar(); },
  cancel: async o => { o.notifications.forEach(n => { delete puestos[n.id]; quitados.push(n.id); }); guardar(); },
} } };
"""


def test_los_avisos_de_la_app(pagina):
    """Dos por fecha, para dos años, y siempre con las fechas del lugar elegido."""
    puestos = "Object.values(puestos).sort((a, b) => a.hora - b.hora)"
    pagina.add_init_script(COMO_APP)
    pagina.reload()
    pagina.tap("#aviso")
    pagina.wait_for_function("Object.keys(puestos).length === 8")
    antes = pagina.evaluate(
        puestos + ".map(a => (Cenit.pasosDesde(Cenit.porId('cali'), a.hora, 1)[0] - a.hora) / 3600000)"
    )
    assert all(12 < h < 18 for h in antes[0::2]) and antes[1::2] == pytest.approx([2, 2, 2, 2])
    assert "Cali" in pagina.evaluate(puestos + "[0].texto")
    assert pagina.evaluate(puestos + ".every(a => !a.texto.includes('..'))")     # «12:00 p. m..»

    # Al volver a abrirla no se quita nada: un aviso que va tarde se perdería
    pagina.reload()
    pagina.wait_for_timeout(200)
    assert pagina.evaluate("quitados.length") == 0
    assert pagina.evaluate("Object.keys(puestos).length") == 8

    # Al cambiar de lugar se reemplazan todos
    pagina.tap("#lugar")
    pagina.fill("#buscar", "leticia")
    pagina.tap("#lista button")
    pagina.wait_for_function("quitados.length === 8 && Object.keys(puestos).length === 8")
    assert pagina.evaluate(puestos + ".every(a => a.texto.includes('Leticia'))")

    pagina.tap("#aviso")
    pagina.wait_for_function("Object.keys(puestos).length === 0")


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
