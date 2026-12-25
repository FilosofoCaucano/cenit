"""Los textos del programa de escritorio en inglés y portugués.

El español está escrito en el código y sirve de clave: t("Hoy") devuelve "Hoy",
"Today" o "Hoje". Una prueba recorre el código y falla si a un texto le falta
alguna de las dos versiones. La página tiene los suyos en web/idiomas.js.
"""

import ctypes
import os
import sys

IDIOMAS = ("es", "en", "pt")
actual = "es"


def poner(codigo):
    global actual
    actual = codigo if codigo in IDIOMAS else "es"


def del_sistema():
    """El idioma del equipo. Si no es ninguno de los tres, inglés; si no se sabe, español."""
    if sys.platform == "win32":
        codigo = {0x0A: "es", 0x09: "en", 0x16: "pt"}
        return codigo.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        valor = os.environ.get(variable, "")
        if valor and not valor.startswith(("C", "POSIX")):
            return valor[:2] if valor[:2] in IDIOMAS else "en"
    return "es"


def t(texto, **datos):
    texto = TEXTOS.get(actual, {}).get(texto, texto)
    return texto.format(**datos) if datos else texto


TEXTOS = {
    "en": {
        "Cenit: el día sin sombra en Colombia": "Cenit: the day without shadows in Colombia",
        "Ver el globo en 3D": "See the globe in 3D",
        "El día sin sombra": "The shadowless day",
        "Departamento": "Department",
        "Municipio": "Town",
        "Otras coordenadas...": "Other coordinates...",
        "Latitud": "Latitude",
        "Longitud": "Longitude",
        "Calcular": "Calculate",
        "Por ejemplo, {ejemplo}": "For example, {ejemplo}",
        "Tu sombra desaparece en": "Your shadow disappears in",
        "Dos veces al año": "Twice a year",
        "Dónde estás": "Where you are",
        "Tu sombra a lo largo del día": "Your shadow through the day",
        "Lo que mide la sombra de una persona de {alto} m, hoy y el día del paso cenital.": "How long the shadow of a person {alto} m tall is, today and on the day of the zenith passage.",
        "Hacia dónde apunta": "Where it points",
        "El cielo visto desde el piso: el centro es el cenit y el borde, el horizonte.": "The sky seen from the ground: the centre is the zenith and the edge is the horizon.",
        "Escribe la latitud y la longitud en grados.": "Type the latitude and the longitude in degrees.",
        "Esas coordenadas quedan fuera de Colombia.": "Those coordinates are outside Colombia.",
        "Elige un municipio de la lista.": "Choose a town from the list.",
        "Entre el {subida} y el {bajada}, el sol del mediodía pasa al norte. El resto del año pasa al sur. Tu sombra desaparece los dos días en que cambia de lado.": "Between {subida} and {bajada}, the noon sun passes to the north. The rest of the year it passes to the south. Your shadow disappears on the two days when it changes sides.",
        "A {km} km del ecuador, en el hemisferio {hemisferio}. Latitud {lat}°, longitud {lon}°.\n\nColombia entera está entre los trópicos. En el 60 % del planeta que queda por fuera, el sol nunca llega al cenit.\n\nEn los Andes, siglos atrás, columnas y pozos verticales servían para reconocer este día y ajustar los calendarios.": "{km} km from the equator, in the {hemisferio}ern hemisphere. Latitude {lat}°, longitude {lon}°.\n\nAll of Colombia is between the tropics. In the 60% of the planet outside them, the sun never reaches the zenith.\n\nIn the Andes, centuries ago, columns and vertical wells were used to recognise this day and adjust the calendars.",
        "norte": "north", "noreste": "northeast", "este": "east", "sureste": "southeast", "sur": "south", "suroeste": "southwest", "oeste": "west", "noroeste": "northwest",
        "N": "N", "E": "E", "S": "S", "O": "W",
        "Hoy": "Today",
        "Día del paso cenital": "Day of the zenith passage",
        "Día del paso": "Day of the passage",
        "Hoy es el día.\n\nAl mediodía solar el sol queda tan cerca de la vertical que la sombra prácticamente desaparece, y por unos instantes no apunta a ninguna parte.\n\nEs el único momento del año en que una sombra no tiene dirección.": "Today is the day.\n\nAt solar noon the sun is so close to the vertical that the shadow practically disappears, and for a few moments it points nowhere.\n\nIt is the only time of the year when a shadow has no direction.",
        "Hoy, a las {hora}, el sol llega a su punto más alto y le faltan {grados}° para el cenit. Queda al {lado}.\n\nLa flecha es tu sombra a esa hora: apunta al {rumbo} y mide {largo} m.": "Today, at {hora}, the sun reaches its highest point, {grados}° short of the zenith. It is to the {lado}.\n\nThe arrow is your shadow at that time: it points {rumbo} and is {largo} m long.",
        "\n\nEl {dia} se da la vuelta. Desde ahí, la sombra del mediodía apunta al {rumbo} hasta el {hasta}.": "\n\nOn {dia} it turns around. From then on, the noon shadow points {rumbo} until {hasta}.",
        "No se pudo abrir el globo: {error}": "The globe could not be opened: {error}",
        "El {semana} {dia} a las {hora}": "On {semana} {dia} at {hora}",
        "Es ahora": "It is now",
        "Sal a mirar tu sombra.": "Go out and look at your shadow.",
        "día": "day", "días": "days", "hora": "hour", "horas": "hours", "minuto": "minute", "minutos": "minutes", "segundo": "second", "segundos": "seconds",
        "Faltan {d} d {h} h {m} min {s} s": "{d} d {h} h {m} min {s} s to go",
        "Ecuador": "Equator", "Trópico de Cáncer": "Tropic of Cancer", "Trópico de Capricornio": "Tropic of Capricorn",
        "El sol al mediodía": "The sun at noon",
        "El sol del mediodía a lo largo del año": "The noon sun through the year",
        "Los días que pasa justo encima de {nombre}, nada tiene sombra": "On the days when it passes right above {nombre}, nothing has a shadow",
        "Ver todo el año": "Play the whole year",
    },
    "pt": {
        "Cenit: el día sin sombra en Colombia": "Cenit: o dia sem sombra na Colômbia",
        "Ver el globo en 3D": "Ver o globo em 3D",
        "El día sin sombra": "O dia sem sombra",
        "Departamento": "Departamento",
        "Municipio": "Município",
        "Otras coordenadas...": "Outras coordenadas...",
        "Latitud": "Latitude",
        "Longitud": "Longitude",
        "Calcular": "Calcular",
        "Por ejemplo, {ejemplo}": "Por exemplo, {ejemplo}",
        "Tu sombra desaparece en": "Sua sombra desaparece em",
        "Dos veces al año": "Duas vezes por ano",
        "Dónde estás": "Onde você está",
        "Tu sombra a lo largo del día": "Sua sombra ao longo do dia",
        "Lo que mide la sombra de una persona de {alto} m, hoy y el día del paso cenital.": "Quanto mede a sombra de uma pessoa de {alto} m, hoje e no dia da passagem zenital.",
        "Hacia dónde apunta": "Para onde aponta",
        "El cielo visto desde el piso: el centro es el cenit y el borde, el horizonte.": "O céu visto do chão: o centro é o zênite e a borda, o horizonte.",
        "Escribe la latitud y la longitud en grados.": "Digite a latitude e a longitude em graus.",
        "Esas coordenadas quedan fuera de Colombia.": "Essas coordenadas ficam fora da Colômbia.",
        "Elige un municipio de la lista.": "Escolha um município da lista.",
        "Entre el {subida} y el {bajada}, el sol del mediodía pasa al norte. El resto del año pasa al sur. Tu sombra desaparece los dos días en que cambia de lado.": "Entre {subida} e {bajada}, o sol do meio-dia passa ao norte. No resto do ano ele passa ao sul. Sua sombra desaparece nos dois dias em que ele muda de lado.",
        "A {km} km del ecuador, en el hemisferio {hemisferio}. Latitud {lat}°, longitud {lon}°.\n\nColombia entera está entre los trópicos. En el 60 % del planeta que queda por fuera, el sol nunca llega al cenit.\n\nEn los Andes, siglos atrás, columnas y pozos verticales servían para reconocer este día y ajustar los calendarios.": "A {km} km do equador, no hemisfério {hemisferio}. Latitude {lat}°, longitude {lon}°.\n\nA Colômbia inteira está entre os trópicos. Nos 60% do planeta que ficam de fora, o sol nunca chega ao zênite.\n\nNos Andes, séculos atrás, colunas e poços verticais serviam para reconhecer este dia e ajustar os calendários.",
        "norte": "norte", "noreste": "nordeste", "este": "leste", "sureste": "sudeste", "sur": "sul", "suroeste": "sudoeste", "oeste": "oeste", "noroeste": "noroeste",
        "N": "N", "E": "L", "S": "S", "O": "O",
        "Hoy": "Hoje",
        "Día del paso cenital": "Dia da passagem zenital",
        "Día del paso": "Dia da passagem",
        "Hoy es el día.\n\nAl mediodía solar el sol queda tan cerca de la vertical que la sombra prácticamente desaparece, y por unos instantes no apunta a ninguna parte.\n\nEs el único momento del año en que una sombra no tiene dirección.": "Hoje é o dia.\n\nAo meio-dia solar o sol fica tão perto da vertical que a sombra praticamente desaparece, e por alguns instantes não aponta para lugar nenhum.\n\nÉ o único momento do ano em que uma sombra não tem direção.",
        "Hoy, a las {hora}, el sol llega a su punto más alto y le faltan {grados}° para el cenit. Queda al {lado}.\n\nLa flecha es tu sombra a esa hora: apunta al {rumbo} y mide {largo} m.": "Hoje, às {hora}, o sol chega ao ponto mais alto e faltam {grados}° para o zênite. Fica ao {lado}.\n\nA seta é a sua sombra nessa hora: aponta para o {rumbo} e mede {largo} m.",
        "\n\nEl {dia} se da la vuelta. Desde ahí, la sombra del mediodía apunta al {rumbo} hasta el {hasta}.": "\n\nEm {dia} ela dá a volta. A partir daí, a sombra do meio-dia aponta para o {rumbo} até {hasta}.",
        "No se pudo abrir el globo: {error}": "Não foi possível abrir o globo: {error}",
        "El {semana} {dia} a las {hora}": "{semana}, {dia}, às {hora}",
        "Es ahora": "É agora",
        "Sal a mirar tu sombra.": "Saia para ver a sua sombra.",
        "día": "dia", "días": "dias", "hora": "hora", "horas": "horas", "minuto": "minuto", "minutos": "minutos", "segundo": "segundo", "segundos": "segundos",
        "Faltan {d} d {h} h {m} min {s} s": "Faltam {d} d {h} h {m} min {s} s",
        "Ecuador": "Equador", "Trópico de Cáncer": "Trópico de Câncer", "Trópico de Capricornio": "Trópico de Capricórnio",
        "El sol al mediodía": "O sol ao meio-dia",
        "El sol del mediodía a lo largo del año": "O sol do meio-dia ao longo do ano",
        "Los días que pasa justo encima de {nombre}, nada tiene sombra": "Nos dias em que ele passa bem em cima de {nombre}, nada tem sombra",
        "Ver todo el año": "Ver o ano inteiro",
    },
}
