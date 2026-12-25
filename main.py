"""Cenit — Paso Cenital del Sol en Colombia.

Aplicación de escritorio que calcula, para cualquier ubicación de Colombia,
las dos fechas del año en que el sol pasa exactamente por el cenit al
mediodía solar (el momento en que los objetos verticales no proyectan
sombra). Es un fenómeno exclusivo de la franja tropical, que cubre menos
del 40% de la superficie terrestre y del que Colombia goza en su totalidad.
"""

import json
import math
import os
import sys
from datetime import datetime, timedelta

import customtkinter as ctk
from matplotlib import font_manager
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from PIL import Image

import fechas
import idiomas
import lugares
import mapsim
import solar
import tema
import zenith
from idiomas import t

ctk.set_appearance_mode("light")

KM_POR_GRADO = 111.32
ALTURA = 1.70  # metros: la persona de los ejemplos

# Cuánto se sigue mostrando "Es ahora" después del instante exacto, antes de
# pasar a contar hacia el siguiente paso.
SEGUNDOS_AVISO_PASO = 300

# El nombrado de rumbos vive en solar.py: el móvil tiene que llamar igual a
# las mismas direcciones, y así hay una sola tabla que mantener.
def rumbo(azimut):
    return t(solar.rumbo(azimut))


# El último municipio elegido, para no abrir siempre en Bogotá, y el idioma.
CARPETA = os.path.join(os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config"), "Cenit")
MEMORIA = os.path.join(CARPETA, "lugar.json")
MEMORIA_IDIOMA = os.path.join(CARPETA, "idioma.txt")


def coma(numero, decimales):
    """1.7 -> '1,70': en Colombia y en Brasil los decimales van con coma."""
    texto = f"{numero:.{decimales}f}"
    return texto if idiomas.actual == "en" else texto.replace(".", ",")


def idioma_guardado():
    try:
        with open(MEMORIA_IDIOMA, encoding="utf-8") as f:
            guardado = f.read().strip()
        if guardado in idiomas.IDIOMAS:
            return guardado
    except OSError:
        pass
    return idiomas.del_sistema()


def recordar(departamento, municipio):
    try:
        os.makedirs(os.path.dirname(MEMORIA), exist_ok=True)
        with open(MEMORIA, "w", encoding="utf-8") as f:
            json.dump([departamento, municipio], f, ensure_ascii=False)
    except OSError:
        pass  # sin permiso de escritura la app funciona igual


def ultimo_lugar():
    try:
        with open(MEMORIA, encoding="utf-8") as f:
            departamento, municipio = json.load(f)
        if lugares.coordenadas(departamento, municipio):
            return departamento, municipio
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return "Bogotá D.C.", lugares.municipios("Bogotá D.C.")[0]


class CenitApp(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=tema.FONDO)
        tema.cargar_letras()
        for archivo in ("Atkinson-Regular.ttf", "Atkinson-Bold.ttf"):
            font_manager.fontManager.addfont(tema.recurso(archivo))

        self.geometry(f"1200x{min(780, tema.alto_util(self) - 36)}")
        self.minsize(1040, 640)
        try:
            self.iconbitmap(tema.recurso("icono.ico"))
        except Exception:
            pass  # en Linux el gestor de ventanas no acepta .ico

        self.lat = None
        self.lon = None
        self.location_name = None
        self.next_passage = None
        self.countdown_job = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._armar()

    def _armar(self):
        """Pone todo en la ventana, en el idioma actual."""
        self.title(t("Cenit: el día sin sombra en Colombia"))
        self.otras = t(lugares.PERSONALIZADO)
        self._build_sidebar()
        self._build_main()

        departamento, municipio = ultimo_lugar()
        self.depto_menu.set(departamento)
        self._mostrar_municipios(departamento, municipio)
        self._calcular()

    def _cambiar_idioma(self, codigo):
        idiomas.poner(codigo.lower())
        try:
            os.makedirs(CARPETA, exist_ok=True)
            with open(MEMORIA_IDIOMA, "w", encoding="utf-8") as f:
                f.write(idiomas.actual)
        except OSError:
            pass
        if self.countdown_job is not None:
            self.after_cancel(self.countdown_job)
            self.countdown_job = None
        for pieza in self.winfo_children():
            pieza.destroy()
        self._armar()

    # ---------------------------------------------------------- sidebar --

    def _build_sidebar(self):
        lado = ctk.CTkFrame(self, width=270, corner_radius=0, fg_color=tema.NOCHE)
        lado.grid(row=0, column=0, sticky="nsw")
        lado.pack_propagate(False)

        # Va de primero para que nunca se quede sin sitio en una ventana baja
        ctk.CTkButton(
            lado, text=t("Ver el globo en 3D"), command=self._abrir_globo, height=44, corner_radius=12,
            font=tema.texto(16, True), fg_color="#22388f", hover_color="#2c49ad", text_color=tema.CREMA,
        ).pack(side="bottom", padx=24, pady=(8, 22), fill="x")
        idioma = ctk.CTkSegmentedButton(
            lado, values=[codigo.upper() for codigo in idiomas.IDIOMAS], command=self._cambiar_idioma, height=36, corner_radius=12,
            font=tema.texto(15, True), fg_color="#22388f", unselected_color="#22388f", unselected_hover_color="#2c49ad",
            selected_color=tema.CIELO, selected_hover_color=tema.CIELO, text_color=tema.CREMA,
        )
        idioma.set(idiomas.actual.upper())
        idioma.pack(side="bottom", padx=24, pady=(8, 0), fill="x")

        marca = ctk.CTkFrame(lado, fg_color="transparent")
        marca.pack(padx=24, pady=(24, 24), anchor="w")
        icono = ctk.CTkImage(Image.open(tema.recurso("icono.ico")), size=(60, 60))
        ctk.CTkLabel(marca, text="", image=icono).grid(row=0, column=0, rowspan=2, padx=(0, 14))
        ctk.CTkLabel(marca, text="Cenit", font=tema.titulo(30), text_color=tema.CREMA).grid(row=0, column=1, sticky="sw")
        ctk.CTkLabel(marca, text=t("El día sin sombra"), font=tema.texto(16), text_color=tema.NIEBLA).grid(
            row=1, column=1, sticky="nw"
        )

        self.depto_menu = self._menu(lado, t("Departamento"), sorted(lugares.DEPARTAMENTOS) + [self.otras], self._on_depto_change)
        self.city_menu = self._menu(lado, t("Municipio"), ["—"], self._on_city_change)

        # Solo aparece al elegir "Otras coordenadas"
        self.custom_frame = ctk.CTkFrame(lado, fg_color="transparent")
        self.lat_entry = self._casilla(t("Latitud"), coma(4.711, 4))
        self.lon_entry = self._casilla(t("Longitud"), coma(-74.0721, 4))
        ctk.CTkButton(
            self.custom_frame, text=t("Calcular"), command=self._calcular, height=42, corner_radius=12,
            font=tema.texto(16, True), fg_color=tema.ORO, hover_color="#d1a02a", text_color=tema.TINTA,
        ).pack(fill="x", pady=(8, 0))

        self.error_label = ctk.CTkLabel(
            lado, text="", font=tema.texto(14), text_color="#ffb199", wraplength=222, justify="left"
        )
        self.error_label.pack(padx=24, pady=(8, 0), anchor="w")

    def _menu(self, padre, nombre, valores, al_cambiar):
        ctk.CTkLabel(padre, text=nombre, font=tema.texto(15, True), text_color=tema.CREMA).pack(
            padx=24, pady=(0, 4), anchor="w"
        )
        menu = ctk.CTkOptionMenu(
            padre, values=valores, command=al_cambiar, width=222, height=42, corner_radius=12,
            font=tema.texto(16), dropdown_font=tema.texto(15), dynamic_resizing=False,
            fg_color="#22388f", button_color="#22388f", button_hover_color="#2c49ad", text_color=tema.CREMA,
            dropdown_fg_color=tema.PAPEL, dropdown_text_color=tema.TINTA, dropdown_hover_color="#e9e1cb",
        )
        menu.pack(padx=24, pady=(0, 14))
        return menu

    def _casilla(self, nombre, ejemplo):
        ctk.CTkLabel(
            self.custom_frame, text=nombre, font=tema.texto(15, True), text_color=tema.CREMA
        ).pack(anchor="w", pady=(0, 2))
        casilla = ctk.CTkEntry(
            self.custom_frame, placeholder_text=t("Por ejemplo, {ejemplo}", ejemplo=ejemplo), height=40, corner_radius=12,
            font=tema.texto(16), fg_color=tema.PAPEL, text_color=tema.TINTA, border_width=0,
        )
        casilla.pack(fill="x", pady=(0, 10))
        casilla.bind("<Return>", lambda _e: self._calcular())
        return casilla

    def _mostrar_municipios(self, departamento, elegido=None):
        if departamento == self.otras:
            self.city_menu.configure(values=["—"], state="disabled")
            self.city_menu.set("—")
            self.custom_frame.pack(padx=24, pady=(0, 0), fill="x", before=self.error_label)
            return
        self.custom_frame.pack_forget()
        municipios = lugares.municipios(departamento)
        self.city_menu.configure(values=municipios, state="normal")
        self.city_menu.set(elegido or municipios[0])

    def _on_depto_change(self, departamento):
        self._mostrar_municipios(departamento)
        self.error_label.configure(text="")
        if departamento != self.otras:
            self._calcular()

    def _on_city_change(self, _seleccion):
        self._calcular()

    # ------------------------------------------------------------- main --

    def _build_main(self):
        caja = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=tema.LINEA, scrollbar_button_hover_color="#bfb28f",
        )
        caja.grid(row=0, column=1, sticky="nsew", padx=(20, 6), pady=(20, 0))
        caja.grid_columnconfigure((0, 1), weight=1, uniform="mitad")

        # La respuesta: cuánto falta
        portada = ctk.CTkFrame(caja, corner_radius=20, fg_color=tema.CIELO, height=300)
        portada.grid(row=0, column=0, columnspan=2, sticky="ew", padx=(0, 14), pady=(0, 16))
        portada.grid_propagate(False)
        portada.grid_columnconfigure(0, weight=1)
        portada.grid_rowconfigure((0, 6), weight=1)
        self.header_label = self._linea(portada, 1, tema.texto(18, True), tema.CREMA)
        self._linea(portada, 2, tema.titulo(26), tema.CREMA).configure(text=t("Tu sombra desaparece en"))
        self.days_label = self._linea(portada, 3, tema.titulo(62), tema.SOL)
        self.next_date_label = self._linea(portada, 4, tema.texto(18, True), tema.CREMA)
        self.countdown_label = self._linea(portada, 5, tema.texto(17), tema.CREMA)
        dibujo = ctk.CTkImage(tema.esquinas(Image.open(tema.recurso("plaza.jpg")), 48), size=(398, 299))
        ilustracion = ctk.CTkLabel(portada, text="", image=dibujo)
        ilustracion.grid(row=0, column=1, rowspan=7, sticky="ne")
        # En una ventana angosta el dibujo le quitaría el sitio al texto.
        portada.bind(
            "<Configure>",
            lambda e: ilustracion.grid() if e.width / portada._get_widget_scaling() > 780 else ilustracion.grid_remove(),
            add="+",
        )

        # Los dos próximos pasos
        pasos = self._tarjeta(caja, t("Dos veces al año"), row=1, column=0, padx=(0, 8))
        self.passage_labels = []
        fila = ctk.CTkFrame(pasos, fg_color="transparent")
        fila.pack(fill="x", padx=20)
        for i in (0, 1):
            fila.grid_columnconfigure(i, weight=1)
            fecha = ctk.CTkLabel(fila, text="—", font=tema.titulo(22), text_color=tema.TEJA if i == 0 else tema.TINTA, anchor="w")
            fecha.grid(row=0, column=i, sticky="ew")
            detalle = ctk.CTkLabel(fila, text="", font=tema.texto(15), text_color=tema.SUAVE, justify="left", anchor="w")
            detalle.grid(row=1, column=i, sticky="ew")
            self.passage_labels.append((fecha, detalle))
        self.passages_text = self._parrafo(pasos, (14, 20))

        datos = self._tarjeta(caja, t("Dónde estás"), row=1, column=1, padx=(8, 14))
        self.facts_text = self._parrafo(datos, (0, 20))

        # Cuánto mide la sombra a lo largo del día
        curva = self._tarjeta(caja, t("Tu sombra a lo largo del día"), row=2, column=0, columnspan=2, padx=(0, 14))
        self._parrafo(curva, (0, 4)).configure(
            text=t("Lo que mide la sombra de una persona de {alto} m, hoy y el día del paso cenital.", alto=coma(ALTURA, 2))
        )
        self.figure = Figure(figsize=(8, 3.3), dpi=100, facecolor=tema.PAPEL)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=curva)
        self.canvas.get_tk_widget().pack(padx=14, pady=(0, 16), fill="both", expand=True)

        # Brújula: hacia dónde apunta la sombra
        brujula = self._tarjeta(caja, t("Hacia dónde apunta"), row=3, column=0, columnspan=2, padx=(0, 14))
        self._parrafo(brujula, (0, 8)).configure(
            text=t("El cielo visto desde el piso: el centro es el cenit y el borde, el horizonte.")
        )
        fila = ctk.CTkFrame(brujula, fg_color="transparent")
        fila.pack(fill="both", expand=True, padx=14, pady=(0, 16))
        fila.grid_columnconfigure(1, weight=1)
        self.compass_figure = Figure(figsize=(4.1, 4.1), dpi=100, facecolor=tema.PAPEL)
        self.compass_ax = self.compass_figure.add_subplot(111, projection="polar")
        self.compass_canvas = FigureCanvasTkAgg(self.compass_figure, master=fila)
        self.compass_canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self.compass_text = ctk.CTkLabel(
            fila, text="—", font=tema.texto(16), text_color=tema.TINTA, justify="left", anchor="w", wraplength=380
        )
        self.compass_text.grid(row=0, column=1, padx=(16, 14), sticky="ew")

    def _linea(self, padre, fila, letra, color):
        rotulo = ctk.CTkLabel(padre, text="", font=letra, text_color=color, anchor="w")
        rotulo.grid(row=fila, column=0, sticky="w", padx=(30, 0))
        return rotulo

    def _tarjeta(self, padre, nombre, **sitio):
        tarjeta = ctk.CTkFrame(padre, corner_radius=20, fg_color=tema.PAPEL, border_width=1, border_color=tema.LINEA)
        tarjeta.grid(sticky="nsew", pady=(0, 16), **sitio)
        ctk.CTkLabel(tarjeta, text=nombre, font=tema.titulo(20), text_color=tema.TINTA).pack(
            padx=20, pady=(18, 8), anchor="w"
        )
        return tarjeta

    def _parrafo(self, padre, espacio):
        """Texto corrido que se acomoda al ancho de su tarjeta."""
        rotulo = ctk.CTkLabel(padre, text="", font=tema.texto(16), text_color=tema.TINTA, justify="left", anchor="w")
        rotulo.pack(padx=20, pady=espacio, fill="x")
        padre.bind(
            "<Configure>",
            lambda e, r=rotulo: r.configure(wraplength=max(200, e.width / r._get_widget_scaling() - 44)),
            add="+",
        )
        return rotulo

    # --------------------------------------------------------------- logic --

    def _calcular(self):
        self.error_label.configure(text="")
        departamento = self.depto_menu.get()

        if departamento == self.otras:
            try:
                lat = float(self.lat_entry.get().replace(",", "."))
                lon = float(self.lon_entry.get().replace(",", "."))
            except ValueError:
                self.error_label.configure(text=t("Escribe la latitud y la longitud en grados."))
                return
            if not (-4.5 <= lat <= 13.5 and -82 <= lon <= -66):
                self.error_label.configure(
                    text=t("Esas coordenadas quedan fuera de Colombia.")
                )
                return
            name = f"{coma(lat, 4)}°, {coma(lon, 4)}°"
        else:
            municipio = self.city_menu.get()
            coords = lugares.coordenadas(departamento, municipio)
            if coords is None:
                self.error_label.configure(text=t("Elige un municipio de la lista."))
                return
            lat, lon = coords
            name = departamento if departamento == "Bogotá D.C." else f"{municipio}, {departamento}"
            recordar(departamento, municipio)

        self.lat, self.lon, self.location_name = lat, lon, name

        self.next_passage = zenith.next_zenith_passage(lat, lon, datetime.now(solar.COLOMBIA_TZ))

        self._update_header()
        self._update_passages_panel()
        self._update_facts_panel()
        self._update_chart()
        self._update_compass()
        self._start_countdown()

    def _update_header(self):
        self.header_label.configure(text=self.location_name)

    def _update_passages_panel(self):
        primero = self.next_passage
        segundo = zenith.next_zenith_passage(self.lat, self.lon, primero + timedelta(days=1))
        for (fecha, detalle), paso in zip(self.passage_labels, (primero, segundo)):
            local = paso.astimezone(solar.COLOMBIA_TZ)
            fecha.configure(text=f"{fechas.dia_mes_corto(local)} {local.year}")
            detalle.configure(text=f"{fechas.dia_semana(local)}\n{fechas.solo_hora(local)}")

        # Entre el paso de la primera mitad del año y el de la segunda, el sol
        # del mediodía queda al norte; el resto del año, al sur.
        subida, bajada = sorted(
            (p.astimezone(solar.COLOMBIA_TZ) for p in (primero, segundo)), key=lambda p: p.month
        )
        self.passages_text.configure(
            text=t(
                "Entre el {subida} y el {bajada}, el sol del mediodía pasa al norte. El resto del año pasa al sur. "
                "Tu sombra desaparece los dos días en que cambia de lado.",
                subida=fechas.dia_mes(subida), bajada=fechas.dia_mes(bajada),
            )
        )

    def _update_facts_panel(self):
        distancia = f"{abs(self.lat) * KM_POR_GRADO:.0f}"
        hemisferio = t("norte") if self.lat >= 0 else t("sur")
        self.facts_text.configure(
            text=t(
                "A {km} km del ecuador, en el hemisferio {hemisferio}. Latitud {lat}°, longitud {lon}°.\n\n"
                "Colombia entera está entre los trópicos. En el 60 % del planeta que queda por fuera, "
                "el sol nunca llega al cenit.\n\n"
                "En los Andes, siglos atrás, columnas y pozos verticales servían para reconocer este día "
                "y ajustar los calendarios.",
                km=distancia, hemisferio=hemisferio, lat=coma(self.lat, 2), lon=coma(self.lon, 2),
            )
        )

    def _update_chart(self):
        self.ax.clear()

        today = datetime.now(solar.COLOMBIA_TZ).date()
        target_date = None
        if self.next_passage:
            target_date = self.next_passage.astimezone(solar.COLOMBIA_TZ).date()

        self._plot_shadow_curve(today, label=t("Hoy"), color=tema.CIELO)
        if target_date and target_date != today:
            self._plot_shadow_curve(target_date, label=t("Día del paso cenital"), color=tema.ORO_HONDO)

        self.ax.set_ylim(0, 5)
        self.ax.set_xlim(6, 18)
        self.ax.set_xticks(range(6, 19, 2))
        self.ax.set_xticklabels([self._hora_en_punto(h) for h in range(6, 19, 2)])
        self.ax.set_yticks(range(0, 6))
        self.ax.set_yticklabels([f"{m} m" for m in range(0, 6)])
        self._vestir(self.ax)
        self.ax.grid(axis="y", color=tema.LINEA, linewidth=0.8)
        for borde in ("top", "left", "right"):
            self.ax.spines[borde].set_visible(False)
        self.ax.spines["bottom"].set_color(tema.LINEA)
        self.ax.legend(loc="upper center", ncol=2, frameon=False, prop={"family": tema.TEXTO, "size": 12}, labelcolor=tema.TINTA)
        self.figure.tight_layout()
        self.canvas.draw()

    @staticmethod
    def _hora_en_punto(h):
        if idiomas.actual == "pt":
            return f"{h}h"
        letra = "a" if h < 12 else "p"
        return f"{h % 12 or 12} {letra}m" if idiomas.actual == "en" else f"{h % 12 or 12} {letra}. m."

    def _vestir(self, ax):
        """Letra y colores de la app en los ejes de una gráfica."""
        ax.set_facecolor(tema.PAPEL)
        ax.tick_params(length=0, pad=7)
        for rotulo in ax.get_xticklabels() + ax.get_yticklabels():
            rotulo.set(family=tema.TEXTO, fontsize=12, color=tema.SUAVE)

    def _plot_shadow_curve(self, day, label, color):
        hours, shadows = [], []
        for minute in range(6 * 60, 18 * 60 + 1, 5):
            local_dt = datetime(day.year, day.month, day.day, tzinfo=solar.COLOMBIA_TZ) + timedelta(
                minutes=minute
            )
            elev = solar.solar_elevation(local_dt, self.lat, self.lon)
            length = solar.shadow_length(ALTURA, elev)
            hours.append(minute / 60)
            shadows.append(min(length, 5) if length is not None else None)

        self.ax.plot(hours, shadows, label=label, color=color, linewidth=2.5)

    # ------------------------------------------------------------ brújula --

    def _update_compass(self):
        """Recorrido del sol por el cielo y aguja de la sombra al mediodía.

        Es un diagrama de trayectoria solar: el cielo visto desde abajo, con el
        cenit en el centro y el horizonte en el borde. El día del paso cenital
        la curva pasa justo por el centro, y ahí se ve de un golpe lo que el
        resto de la aplicación cuenta con números.
        """
        ax = self.compass_ax
        ax.clear()

        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)  # como una brújula: el este a la derecha
        ax.set_ylim(0, 90)
        ax.set_yticks([30, 60, 90])
        ax.set_yticklabels([])  # los anillos se explican en el subtítulo
        ax.set_xticks([math.radians(grados) for grados in (0, 90, 180, 270)])
        ax.set_xticklabels([t("N"), t("E"), t("S"), t("O")])
        self._vestir(ax)
        for rotulo in ax.get_xticklabels():
            rotulo.set(fontsize=15, weight="bold", color=tema.TEJA)
        ax.spines["polar"].set(color=tema.TEJA, linewidth=2.5)
        ax.grid(color=tema.LINEA, linewidth=0.8)

        hoy = datetime.now(solar.COLOMBIA_TZ).date()
        dia_paso = None
        if self.next_passage:
            dia_paso = self.next_passage.astimezone(solar.COLOMBIA_TZ).date()

        # El cenit es el centro exacto. Sin marcarlo, que la curva del día del
        # paso pase justo por ahí —que es TODA la historia— no se ve: cerca del
        # cenit el azimut se dispara y el trazo se vuelve una espiga finísima.
        ax.plot([0], [0], marker="+", markersize=13, color=tema.SUAVE, zorder=2)

        cima_hoy = self._plot_sun_track(hoy, t("Hoy"), tema.CIELO)
        if dia_paso and dia_paso != hoy:
            cima_paso = self._plot_sun_track(dia_paso, t("Día del paso"), tema.ORO_HONDO)
            # Lo más alto que llega el sol ese día: encima del cenit, o casi.
            ax.plot(
                [cima_paso[0]], [cima_paso[1]],
                marker="o", markersize=9, color=tema.ORO_HONDO, zorder=6,
            )

        # Aguja de la sombra al mediodía de hoy, del centro al borde.
        mediodia = solar.solar_noon_utc(hoy, self.lon)
        elevacion, azimut = solar.horizontal_position(mediodia, self.lat, self.lon)
        azimut_sombra = (azimut + 180) % 360

        ax.annotate(
            "",
            xy=(math.radians(azimut_sombra), 88),
            xytext=(0, 0),
            arrowprops=dict(arrowstyle="-|>", color=tema.TINTA, linewidth=2),
        )
        ax.plot(
            [cima_hoy[0]], [cima_hoy[1]],
            marker="o", markersize=11, color=tema.ORO, markeredgecolor=tema.PAPEL, markeredgewidth=2, zorder=6,
        )

        ax.legend(
            frameon=False,
            labelcolor=tema.TINTA,
            loc="lower center",
            bbox_to_anchor=(0.5, -0.24),
            ncol=2,
            prop={"family": tema.TEXTO, "size": 12},
        )
        self.compass_figure.tight_layout()
        self.compass_canvas.draw()

        self._update_compass_text(hoy, elevacion, azimut, azimut_sombra)

    def _plot_sun_track(self, day, label, color):
        """El camino del sol por el cielo ese día, de la salida a la puesta.

        Se dibuja por tramos porque el sol se pone: unir la puesta con la
        salida siguiente trazaría una raya recta cruzando el disco que no
        corresponde a ningún recorrido real.

        Devuelve (theta, radio) del punto más alto del día, para marcarlo.
        """
        tramos, actual = [], []
        for minuto in range(0, 24 * 60, 4):
            momento = datetime(
                day.year, day.month, day.day, tzinfo=solar.COLOMBIA_TZ
            ) + timedelta(minutes=minuto)
            elevacion, azimut = solar.horizontal_position(momento, self.lat, self.lon)
            if elevacion <= 0:
                if actual:
                    tramos.append(actual)
                    actual = []
                continue
            actual.append((math.radians(azimut), 90 - elevacion))
        if actual:
            tramos.append(actual)

        for indice, tramo in enumerate(tramos):
            self.compass_ax.plot(
                [angulo for angulo, _ in tramo],
                [r for _, r in tramo],
                color=color,
                linewidth=2.5,
                # Una sola entrada en la leyenda por día, no una por tramo.
                label=label if indice == 0 else "_nolegend_",
            )

        return min((punto for tramo in tramos for punto in tramo), key=lambda p: p[1])

    def _update_compass_text(self, hoy, elevacion, azimut, azimut_sombra):
        if elevacion > 89.5:
            self.compass_text.configure(
                text=t(
                    "Hoy es el día.\n\n"
                    "Al mediodía solar el sol queda tan cerca de la vertical que "
                    "la sombra prácticamente desaparece, y por unos instantes no "
                    "apunta a ninguna parte.\n\n"
                    "Es el único momento del año en que una sombra no tiene dirección."
                )
            )
            return

        local = solar.solar_noon_utc(hoy, self.lon).astimezone(solar.COLOMBIA_TZ)
        largo = solar.shadow_length(ALTURA, elevacion)
        texto = t(
            "Hoy, a las {hora}, el sol llega a su punto más alto y le faltan {grados}° para el cenit. Queda al {lado}.\n\n"
            "La flecha es tu sombra a esa hora: apunta al {rumbo} y mide {largo} m.",
            hora=fechas.solo_hora(local), grados=coma(90 - elevacion, 1), lado=rumbo(azimut),
            rumbo=rumbo(azimut_sombra), largo=coma(largo, 2),
        )
        if self.next_passage:
            paso = self.next_passage.astimezone(solar.COLOMBIA_TZ)
            siguiente = zenith.next_zenith_passage(self.lat, self.lon, self.next_passage + timedelta(days=1))
            texto += t(
                "\n\nEl {dia} se da la vuelta. Desde ahí, la sombra del mediodía apunta al {rumbo} hasta el {hasta}.",
                dia=fechas.dia_mes(paso), rumbo=rumbo((azimut_sombra + 180) % 360),
                hasta=fechas.dia_mes(siguiente.astimezone(solar.COLOMBIA_TZ)),
            )
        self.compass_text.configure(text=texto)

    def _abrir_globo(self):
        if self.lat is None:
            return
        self.error_label.configure(text="")
        try:
            mapsim.abrir_globo(self.lat, self.lon, self.location_name)
        except Exception as exc:
            self.error_label.configure(text=t("No se pudo abrir el globo: {error}", error=exc))

    def _start_countdown(self):
        if self.countdown_job is not None:
            self.after_cancel(self.countdown_job)
        self._tick_countdown()

    @staticmethod
    def _mayuscula(texto):
        return texto[0].upper() + texto[1:]

    def _tick_countdown(self):
        ahora = datetime.now(solar.COLOMBIA_TZ)
        falta = self.next_passage - ahora
        if falta.total_seconds() <= -SEGUNDOS_AVISO_PASO:
            # Ya pasó hace rato: se busca el siguiente. Sin esto la cuenta se
            # quedaba clavada en "Es ahora" hasta que el usuario cambiara de
            # municipio, y es justo el día del paso cuando la gente la abre.
            self._calcular()
            return

        local = self.next_passage.astimezone(solar.COLOMBIA_TZ)
        self.next_date_label.configure(
            text=self._mayuscula(t(
                "El {semana} {dia} a las {hora}",
                semana=fechas.dia_semana(local), dia=fechas.dia_mes(local), hora=fechas.solo_hora(local),
            ))
        )
        if falta.total_seconds() <= 0:
            self.days_label.configure(text=t("Es ahora"))
            self.countdown_label.configure(text=t("Sal a mirar tu sombra."))
        else:
            horas, resto = divmod(falta.seconds, 3600)
            minutos, segundos = divmod(resto, 60)
            for cantidad, uno, varios in (
                (falta.days, t("día"), t("días")), (horas, t("hora"), t("horas")),
                (minutos, t("minuto"), t("minutos")), (segundos, t("segundo"), t("segundos")),
            ):
                if cantidad:
                    self.days_label.configure(text=f"{cantidad} {uno if cantidad == 1 else varios}")
                    break
            self.countdown_label.configure(
                text=t("Faltan {d} d {h} h {m} min {s} s", d=falta.days, h=f"{horas:02d}", m=f"{minutos:02d}", s=f"{segundos:02d}")
            )
        self.countdown_job = self.after(1000, self._tick_countdown)


def revisar(app):
    """Recorre la app entera y la cierra. Lo usa CI con el ejecutable ya armado.

    Se hace por fuera de mainloop a propósito: ahí dentro Tk se traga los
    errores y la app parecería sana.
    """
    for departamento in lugares.DEPARTAMENTOS:
        app.depto_menu.set(departamento)
        app._on_depto_change(departamento)
        app.update()
    for codigo in idiomas.IDIOMAS:
        app._cambiar_idioma(codigo)
        app.update()
        mapsim.pagina(app.lat, app.lon, app.location_name)
    app.destroy()


if __name__ == "__main__":
    idiomas.poner(idioma_guardado())
    ventana = CenitApp()
    if "--revisar" in sys.argv:
        revisar(ventana)
    else:
        ventana.mainloop()
