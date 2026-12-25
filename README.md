[![Portada: una maqueta facetada del proyecto](docs/cover.jpg)](https://filosofocaucano.github.io/cenit/)

# Cenit: el día que tu sombra desaparece

[![Probar y compilar](https://github.com/FilosofoCaucano/cenit/actions/workflows/compilar.yml/badge.svg)](https://github.com/FilosofoCaucano/cenit/actions/workflows/compilar.yml)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)
[![Descargas](https://img.shields.io/github/downloads/FilosofoCaucano/cenit/total.svg)](https://github.com/FilosofoCaucano/cenit/releases)

> **English:** Twice a year, at solar noon, the sun passes exactly overhead in every Colombian town and vertical objects cast no shadow. Cenit gives the date and time for 280 municipalities, as a web page, an Android app and a desktop program for Windows and Linux. All of them compute the position of the sun on the device, with no server, and speak Spanish, English and Portuguese. **[Open the page in English](https://filosofocaucano.github.io/cenit/?lang=en)**.
>
> **Português:** duas vezes por ano, ao meio-dia solar, o sol passa bem em cima de cada município da Colômbia e nada tem sombra. O Cenit dá a data e a hora em 280 municípios, em página web, aplicativo de Android e programa para Windows e Linux. **[Abrir a página em português](https://filosofocaucano.github.io/cenit/?lang=pt)**.

**[Abrir la página](https://filosofocaucano.github.io/cenit/)** · [La historia del proyecto](https://main.dvp96gnnlun1.amplifyapp.com/proyectos/cenit.html)

[![La página: una plaza colonial con una persona parada en el centro de una rosa de los vientos, sin sombra](docs/pagina.jpg)](https://filosofocaucano.github.io/cenit/)

Dos veces al año, al mediodía solar, el sol pasa justo por encima de cada municipio de Colombia. En ese momento
un poste, un edificio o una persona de pie no tienen sombra. Solo ocurre entre los trópicos, en menos del 40 % del
planeta, y Colombia entera está ahí.

Cenit te dice cuándo pasa en tu municipio. En la página y en la app puedes mover el sol y ver cómo cambia la sombra
de una persona de 1,70 m: su largo y su dirección salen del cálculo, no del dibujo.

## Descargar

La página funciona en cualquier celular o computador y también sin conexión después de abrirla una vez. Si
prefieres instalarla:

| | Archivo | Qué necesitas |
|---|---|---|
| **Android** | [Cenit-android.apk](https://github.com/FilosofoCaucano/cenit/releases/latest/download/Cenit-android.apk) | Android 6 o posterior |
| **Windows** | [Cenit-windows-x64.exe](https://github.com/FilosofoCaucano/cenit/releases/latest/download/Cenit-windows-x64.exe) | Windows 10 o posterior, 64 bits |
| **Linux** | [Cenit-linux-x64](https://github.com/FilosofoCaucano/cenit/releases/latest/download/Cenit-linux-x64) | Ubuntu 22.04, Mint 21, Debian 12 o posteriores |
| **iPhone** | [La página](https://filosofocaucano.github.io/cenit/) | En Safari: Compartir → Agregar a inicio |

- **Android** te pide permiso para instalar apps de tu navegador, porque el archivo no viene de Play Store.
- **Windows** muestra «Windows protegió su PC», porque el programa no tiene un certificado de pago. Haz clic en
  **Más información** y luego en **Ejecutar de todas formas**.
- **Linux** necesita permiso de ejecución: `chmod +x Cenit-linux-x64 && ./Cenit-linux-x64`
- **Mac** no tiene programa propio. Usa la página o el código fuente.

<img src="docs/android.webp" width="250" align="right" alt="La app en un celular Android">

La app de Android te avisa la noche anterior y el mismo día. En la página, el botón **Guardar la fecha** descarga los
dos días para tu calendario, también con avisos.

El programa de escritorio agrega las gráficas del día completo, la brújula del cielo, un globo en 3D y la opción de
escribir otras coordenadas:

![El programa de escritorio: faltan 97 días para el paso cenital en Bogotá](docs/escritorio.jpg)

<br clear="right">

## Cómo se calcula

El motor calcula la declinación del sol y la ecuación del tiempo con las fórmulas de la NOAA, busca el día en que la
declinación cruza la latitud del lugar y da la hora en que el sol cruza el meridiano. Si el cruce cae entre dos
mediodías, gana el día en que el sol pasa más cerca del cenit.

| Archivo | Qué hace |
|---|---|
| `solar.py`, `zenith.py` | El motor en Python, para el escritorio |
| `web/motor.js` | El mismo motor en JavaScript, para la página y la app |
| `lugares.py`, `web/lugares.js` | Los 280 municipios con sus coordenadas |
| `web/idiomas.js`, `idiomas.py` | Los textos en inglés y portugués, para la página y para el escritorio |
| `web/escena.js` | La plaza: proyecta la sombra con la posición real del sol |
| `main.py`, `tema.py`, `mapsim.py` | El programa de escritorio y su globo |
| `movil/` | El proyecto de Android, que empaqueta `web/` con Capacitor |

La astronomía está escrita dos veces y nada obliga a las dos copias a estar de acuerdo. Ya se separaron una vez:
redondeaban distinto los empates y daban días diferentes para el mismo municipio. Por eso las pruebas corren los dos
motores con las mismas entradas y comparan el instante y el día.

## Desde el código

**La página** no se compila. Sirve la carpeta y ábrela en http://localhost:8000:

```bash
python -m http.server --directory web
```

**El escritorio** necesita Python 3.10 o posterior:

```bash
pip install -r requirements.txt
python main.py
```

**Android** está explicado en [movil/README.md](movil/README.md).

**Las pruebas** necesitan además Node y un navegador:

```bash
pip install -r requirements-dev.txt
playwright install chromium
pytest                  # todo, unos minutos
pytest -m "not lento"   # sin los barridos de 25 años
```

| Archivo | Qué comprueba |
|---|---|
| `tests/test_motor_solar.py` | El motor contra la astronomía: solsticios, equinoccios, ecuación del tiempo, y que a la hora anunciada el sol sí esté en el cenit |
| `tests/test_paridad.py` | Que Python y JavaScript den el mismo resultado en los 280 municipios y en toda la franja tropical durante 25 años |
| `tests/test_web.py` | La página en un navegador: los 280 dibujos en tres anchos, la búsqueda, el botón de volver, los tres idiomas y el archivo de calendario |
| `tests/test_fechas.py`, `tests/test_idiomas.py` | Las fechas en cada idioma, y que al programa no le falte ningún texto en inglés ni en portugués |

## Publicar una versión

Cada cambio en `web/` que llega a `main` se publica solo en la página. Los programas de Windows y Linux se compilan,
se prueban y se publican al subir una etiqueta:

```bash
git tag v1.2.0
git push origin v1.2.0
```

El APK sale sin firmar, porque la llave no está en GitHub. Se firma aparte y se agrega a la misma versión.

## Datos y licencia

[MIT](LICENSE). Los municipios vienen de [GeoNames](https://www.geonames.org/) (CC BY 4.0) y las costas del globo, de
[Natural Earth](https://www.naturalearthdata.com/) (dominio público). Las letras son Rubik y Atkinson Hyperlegible
Next (SIL Open Font License).

Para regenerar `lugares.py`, descarga `CO.txt` de [GeoNames](https://download.geonames.org/export/dump/) en la raíz y
corre `python generar_datos.py`.
