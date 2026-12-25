"""El programa de escritorio habla español, inglés y portugués, y no le falta ningún texto."""

import ast
import os
import re

import pytest

import idiomas
import solar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def textos_del_codigo():
    """Lo que el código le pasa a t(), que siempre va escrito ahí mismo."""
    textos = set(solar.RUMBOS) | {"Otras coordenadas..."}
    for archivo in ("main.py", "mapsim.py"):
        with open(os.path.join(RAIZ, archivo), encoding="utf-8") as f:
            for nodo in ast.walk(ast.parse(f.read())):
                if isinstance(nodo, ast.Call) and getattr(nodo.func, "id", "") == "t" and isinstance(nodo.args[0], ast.Constant):
                    textos.add(nodo.args[0].value)
    return textos


@pytest.mark.parametrize("idioma", ["en", "pt"])
def test_no_falta_ni_sobra_ningun_texto(idioma):
    traducidos = idiomas.TEXTOS[idioma]
    assert textos_del_codigo() == set(traducidos)
    datos = lambda texto: sorted(set(re.findall(r"{(\w+)}", texto)))
    assert [es for es, otro in traducidos.items() if datos(es) != datos(otro)] == []


def test_t_llena_los_datos_en_cada_idioma():
    dichos = []
    for idioma in idiomas.IDIOMAS:
        idiomas.poner(idioma)
        dichos.append(idiomas.t("Por ejemplo, {ejemplo}", ejemplo="4"))
    idiomas.poner("es")
    assert dichos == ["Por ejemplo, 4", "For example, 4", "Por exemplo, 4"]
