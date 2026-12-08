"""Corre el motor solar del móvil (JavaScript) desde Python, con Node.

El motor vive dentro de preview_movil.html porque ese archivo es la única
fuente de verdad de la app: si el JS se copiara a un .js aparte para poder
testearlo, habría dos copias y el test estaría validando la copia muerta.

En vez de eso se extrae en caliente el bloque delimitado por /*MOTOR*/ y
/*FINMOTOR*/, se le pega un envoltorio y se ejecuta en Node. Lo que se prueba
es exactamente el código que se le instala al usuario.
"""

import json
import os
import re
import subprocess
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(RAIZ, "preview_movil.html")

_INICIO = "/*MOTOR*/"
_FIN = "/*FINMOTOR*/"


def fuente_motor():
    """El bloque de JavaScript del motor solar, tal cual está en el HTML."""
    with open(HTML, encoding="utf-8-sig") as f:
        html = f.read()

    # Si alguien borra o duplica las marcas, mejor un error ruidoso que un
    # test que se queda probando medio motor y pasa igual.
    if html.count(_INICIO) != 1 or html.count(_FIN) != 1:
        raise RuntimeError(
            "esperaba exactamente una marca %s y una %s en preview_movil.html "
            "(encontré %d y %d)"
            % (_INICIO, _FIN, html.count(_INICIO), html.count(_FIN))
        )

    bloque = html.split(_INICIO, 1)[1].split(_FIN, 1)[0]

    # Comprobación de contenido: que las marcas no hayan quedado abrazando
    # un bloque vacío o el trozo equivocado del archivo.
    for funcion in ("posicionSolar", "mediodiaSolar", "elevacionSolar", "pasosCenitales"):
        if not re.search(r"function\s+%s\s*\(" % funcion, bloque):
            raise RuntimeError("el bloque del motor no contiene %s()" % funcion)

    return bloque


def correr(cuerpo, entrada=None):
    """Ejecuta `cuerpo` con el motor cargado y devuelve lo que retorne, ya en Python.

    Dentro de `cuerpo` está disponible `ENTRADA` (el argumento `entrada`
    convertido a JSON) y todo lo que define el motor. Lo que `cuerpo`
    retorne se serializa a JSON y vuelve como estructura de Python.
    """
    script = "%s\nvar ENTRADA = %s;\nconsole.log(JSON.stringify((function () {\n%s\n})()));\n" % (
        fuente_motor(),
        json.dumps(entrada if entrada is not None else None),
        cuerpo,
    )

    # delete=False + borrado a mano: en Windows un archivo abierto no se
    # puede volver a abrir desde otro proceso, y Node necesita abrirlo.
    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".js", encoding="utf-8", delete=False
    )
    try:
        tmp.write(script)
        tmp.close()
        try:
            proceso = subprocess.run(
                ["node", tmp.name], capture_output=True, text=True, encoding="utf-8"
            )
        except FileNotFoundError:
            raise RuntimeError(
                "no encuentro Node. El test de paridad compara el motor de Python "
                "contra el de JavaScript y sin Node no puede correr: instalá Node "
                "(https://nodejs.org) o corré pytest con -k 'not paridad'."
            )
    finally:
        os.unlink(tmp.name)

    if proceso.returncode != 0:
        raise RuntimeError("Node falló:\n%s" % proceso.stderr.strip())

    return json.loads(proceso.stdout)
