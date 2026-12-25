"""Corre el motor solar de la web y del celular (JavaScript) desde Python, con Node.

Se carga web/motor.js tal cual, el mismo archivo que abre el navegador y que va
dentro de la app: lo que se prueba es lo que recibe el usuario, no una copia.
"""

import json
import os
import subprocess
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOTOR = os.path.join(RAIZ, "web", "motor.js")


def fuente_motor():
    with open(MOTOR, encoding="utf-8") as f:
        return f.read()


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
                "contra el de JavaScript y sin Node no puede correr: instala Node "
                "(https://nodejs.org) o corre pytest con -k 'not paridad'."
            )
    finally:
        os.unlink(tmp.name)

    if proceso.returncode != 0:
        raise RuntimeError("Node falló:\n%s" % proceso.stderr.strip())

    return json.loads(proceso.stdout)
