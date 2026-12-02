# main.py
import js
import asyncio
import random
import sys

# PyScript ejecuta este archivo como modulo de entrada (normalmente __main__).
# Las acciones del inventario importan "main" al pulsar sus botones; registramos
# este mismo modulo con ese nombre para que esos callbacks encuentren las funciones
# de la interfaz sin volver a ejecutar el archivo.
sys.modules["main"] = sys.modules[__name__]

import logica
import persistencia_web as db
import ui_web
from ui_combate import PantallaCombate

loading = js.document.getElementById("loading")
app_content = js.document.getElementById("app-content")

ESTADO_ACTUAL = None
RESULTADOS_PENDIENTES = None

def mostrar_loading():
    loading.style.display = "block"
    app_content.style.display = "none"

def mostrar_contenido(html):
    loading.style.display = "none"
    app_content.style.display = "block"
    app_content.innerHTML = html

# ============================================================
#  MENÚ PRINCIPAL
# ============================================================

def render_menu():
    partidas = db.listar_partidas()
    if not partidas:
        lista_html = "<p>No hay partidas guardadas.</p>"
    else:
        lista_html = ""
        for pid, nombre, zona, _ in partidas:
            lista_html += f"""
            <div class="partida-item">
                <div><strong>{nombre}</strong> (Zona {zona}/33)</div>
                <div style="display: flex; gap: 5px;">
                    <button class="btn-mini" onclick="cargar_partida_{pid}()">Cargar</button>
                    <button class="btn-mini" onclick="borrar_partida_{pid}()">X</button>
                </div>
            </div>
            """
            def _cargar(p=pid):
                cargar_partida(p)
            def _borrar(p=pid):
                db.borrar_partida(p)
                render_menu()
            setattr(js.window, f"cargar_partida_{pid}", _cargar)
            setattr(js.window, f"borrar_partida_{pid}", _borrar)
    html = f"""
    <div class="panel">
        <h2>Partidas Guardadas</h2>
        <div>{lista_html}</div>
    </div>
    <div class="panel">
        <button class="menu-btn" onclick="nueva_partida_click()">Nueva Partida</button>
    </div>
    """
    mostrar_contenido(html)

def nueva_partida_click(e=None):
    heroes = logica.crear_heroes()
    stash = []
    consumibles = {"pocion_hp": 4, "pocion_mp": 2, "esencia_fenix": 0, "panacea": 0}
    pid = db.guardar_partida(None, heroes, 1, "Los Sin Nombre", stash, consumibles)
    cargar_partida(pid)

def cargar_partida(pid):
    global ESTADO_ACTUAL, RESULTADOS_PENDIENTES
    datos = db.cargar_partida(pid)
    if not datos:
        js.alert("Error al cargar la partida")
        return
    heroes, stash = logica.heroes_desde_dicts(datos["heroes"], datos["stash"])
    class Estado: pass
    e = Estado()
    e.partida_id = pid
    e.heroes = heroes
    e.zona = datos["zona_actual"]
    e.nombre = datos["nombre_grupo"]
    e.stash = stash
    e.consumibles = datos["consumibles"]
    e.bestiario = datos.get("bestiario", {})
    e.cofre_abierto_zona = 0
    ESTADO_ACTUAL = e
    RESULTADOS_PENDIENTES = None
    render_campana()

# ============================================================
#  CAMPAÑA
# ============================================================

def render_campana():
    if not ESTADO_ACTUAL:
        render_menu()
        return
    html = ui_web.renderizar_campana(ESTADO_ACTUAL, RESULTADOS_PENDIENTES)
    mostrar_contenido(html)

def ui_iniciar_combate(e=None):
    if not ESTADO_ACTUAL:
        return
    z = ESTADO_ACTUAL.zona
    if z in logica.ZONAS_JEFE:
        nombre_jefe = logica.ZONAS_JEFE[z]
        enemigos = logica.crear_grupo_jefe(nombre_jefe, z)
        contexto = f"{nombre_jefe} (Zona {z})"
    else:
        enemigos = logica.crear_grupo_enemigo(z)
        contexto = f"Zona {z}"
    def on_fin(resultado, turnos):
        procesar_fin_combate(resultado, turnos, enemigos)
    pantalla = PantallaCombate(
        ESTADO_ACTUAL.heroes, enemigos, ESTADO_ACTUAL.consumibles,
        on_fin=on_fin, contexto=contexto
    )
    pantalla.render()

def procesar_fin_combate(resultado, turnos, enemigos):
    global ESTADO_ACTUAL, RESULTADOS_PENDIENTES
    estado = ESTADO_ACTUAL
    z = estado.zona
    db.registrar_combate(estado.partida_id, z, enemigos, resultado)
    if resultado == "huida":
        # La retirada no concede botín, EXP ni avance de zona.
        for h in estado.heroes:
            h.efectos.clear()
            h.shield = 0
            h.stun = 0
            h.quemadura = 0
            h.veneno = 0
            for hab in h.habilidades:
                hab.cd_actual = 0
        db.guardar_partida(
            estado.partida_id, estado.heroes, estado.zona,
            estado.nombre, estado.stash, estado.consumibles
        )
        RESULTADOS_PENDIENTES = None
        mostrar_contenido("""
        <div class="panel" style="text-align:center">
            <h2 style="color:#e8a060">RETIRADA</h2>
            <p>El grupo logró retirarse del combate.</p>
            <p style="color:#aaa">No se obtuvieron recompensas y la zona no avanzó. La partida quedó guardada.</p>
            <div class="actions-row" style="margin-top:20px">
                <button class="menu-btn" onclick="ui_volver_campana()">Volver a la Campaña</button>
                <button class="menu-btn" onclick="ui_ver_inventario()">Revisar Inventario</button>
            </div>
        </div>
        """)
        return
    if resultado in ("derrota", "empate"):
        if z in logica.ZONAS_JEFE:
            jefe = logica.ZONAS_JEFE[z]
            texto_derrota = logica.DERROTAS_JEFES.get(jefe, "El grupo ha caído. La Joya sigue perdida.")
        else:
            texto_derrota = "El grupo ha caído. La Joya sigue perdida."
        mostrar_contenido(f"""
        <div class="panel" style="text-align: center;">
            <h2 style="color: #ff5555;">DERROTA TOTAL</h2>
            <p style="font-style: italic; color: #ccc;">{texto_derrota}</p>
            <button class="menu-btn" onclick="ui_volver_menu()" style="margin-top: 20px;">Volver al Menú</button>
        </div>
        """)
        return
    loot_eq, loot_cons = [], []
    for e in enemigos:
        if not e.vivo:
            eq, cons = logica.tirar_loot_data(e, z, estado.stash, estado.heroes, estado.consumibles)
            if eq: loot_eq.append(eq)
            if cons: loot_cons.append(cons)
            nombre_limpio = e.nombre.split("#")[0].strip()
            db.registrar_enemigo(estado.partida_id, nombre_limpio)
            estado.bestiario[nombre_limpio] = estado.bestiario.get(nombre_limpio, 0) + 1
    exp_msgs = logica.repartir_exp_data(estado.heroes, enemigos)
    resumen = logica._resumen_diario(estado.heroes, enemigos, turnos)
    for h in estado.heroes:
        h.efectos.clear()
        h.shield = 0
        h.stun = 0
        h.quemadura = 0
        h.veneno = 0
        h.enemigos_matados = 0
        for hab in h.habilidades:
            hab.cd_actual = 0
        if h.mana_max > 0 and h.vivo:
            h.mana = min(h.mana + int(h.mana_max * 0.50), h.mana_max)
    estado.zona = z + 1
    db.guardar_partida(
        estado.partida_id, estado.heroes, estado.zona,
        estado.nombre, estado.stash, estado.consumibles
    )
    if estado.zona > 33:
        mostrar_contenido("""
        <div class="panel" style="text-align: center;">
            <h2 style="color: #ffcc00;">¡LA JOYA HA SIDO RECUPERADA!</h2>
            <p>Malzareth cae. La luz regresa a Lumen. Los héroes son leyenda.</p>
            <button class="menu-btn" onclick="ui_volver_menu()" style="margin-top: 20px;">Volver al Menú</button>
        </div>
        """)
        return
    RESULTADOS_PENDIENTES = {
        "zona_completada": z,
        "turnos": turnos,
        "loot_eq": loot_eq,
        "loot_cons": loot_cons,
        "exp_msgs": exp_msgs,
        "resumen": resumen,
        "es_jefe": z in logica.ZONAS_JEFE,
    }
    render_campana()

def ui_avanzar_zona(e=None):
    global RESULTADOS_PENDIENTES
    RESULTADOS_PENDIENTES = None
    render_campana()

def ui_volver_menu(e=None):
    global ESTADO_ACTUAL, RESULTADOS_PENDIENTES
    ESTADO_ACTUAL = None
    RESULTADOS_PENDIENTES = None
    render_menu()

def ui_guardar_salir(e=None):
    global ESTADO_ACTUAL, RESULTADOS_PENDIENTES
    if ESTADO_ACTUAL:
        db.guardar_partida(
            ESTADO_ACTUAL.partida_id, ESTADO_ACTUAL.heroes, ESTADO_ACTUAL.zona,
            ESTADO_ACTUAL.nombre, ESTADO_ACTUAL.stash, ESTADO_ACTUAL.consumibles
        )
    ESTADO_ACTUAL = None
    RESULTADOS_PENDIENTES = None
    render_menu()

# ============================================================
#  INVENTARIO
# ============================================================

def ui_ver_inventario(e=None):
    if not ESTADO_ACTUAL:
        return
    html = ui_web.renderizar_inventario(ESTADO_ACTUAL)
    mostrar_contenido(html)

def ui_volver_campana(e=None):
    render_campana()

def ui_equipar_item(idx):
    if not ESTADO_ACTUAL:
        return
    estado = ESTADO_ACTUAL
    if idx < 0 or idx >= len(estado.stash):
        return
    item = estado.stash[idx]
    eq = logica.EQUIPOS[item]
    tipo = eq["tipo"]
    clases = eq.get("clases") or []
    compat = [h for h in estado.heroes if h.clase in clases]
    if not compat:
        js.alert(f"Ningún héroe puede usar {item}.")
        return
    heroe = compat[0]
    if heroe.equipo.get(tipo):
        estado.stash.append(heroe.equipo[tipo])
    heroe.equipo[tipo] = item
    estado.stash.pop(idx)
    ui_ver_inventario()

def ui_tirar_item(idx):
    if not ESTADO_ACTUAL:
        return
    if idx < 0 or idx >= len(ESTADO_ACTUAL.stash):
        return
    item = ESTADO_ACTUAL.stash[idx]
    if js.confirm(f"¿Tirar {item}?"):
        ESTADO_ACTUAL.stash.pop(idx)
        ui_ver_inventario()

def ui_desequipar_heroe(idx):
    if not ESTADO_ACTUAL:
        return
    if idx < 0 or idx >= len(ESTADO_ACTUAL.heroes):
        return
    heroe = ESTADO_ACTUAL.heroes[idx]
    for tipo in ("arma", "armadura", "amuleto"):
        if heroe.equipo.get(tipo):
            ESTADO_ACTUAL.stash.append(heroe.equipo[tipo])
            heroe.equipo[tipo] = None
            break
    ui_ver_inventario()

def ui_usar_pocion(tipo):
    if not ESTADO_ACTUAL:
        return
    estado = ESTADO_ACTUAL
    if tipo == "hp" and estado.consumibles.get("pocion_hp", 0) <= 0:
        js.alert("No quedan Pociones de Vida.")
        return
    if tipo == "mp" and estado.consumibles.get("pocion_mp", 0) <= 0:
        js.alert("No quedan Pociones de Maná.")
        return
    for h in estado.heroes:
        if not h.vivo:
            continue
        if tipo == "hp" and h.hp < h.hp_max:
            heal = int(h.hp_max * 0.30)
            real = h.curar_hp(heal)
            estado.consumibles["pocion_hp"] -= 1
            js.alert(f"{h.nombre} recuperó {real} HP.")
            ui_ver_inventario()
            return
        if tipo == "mp" and h.mana_max > 0 and h.mana < h.mana_max:
            heal = int(h.mana_max * 0.40)
            real = h.curar_mp(heal)
            estado.consumibles["pocion_mp"] -= 1
            js.alert(f"{h.nombre} recuperó {real} MP.")
            ui_ver_inventario()
            return
    js.alert("Ningún héroe necesita esa poción.")

# ============================================================
#  BESTIARIO
# ============================================================

def ui_ver_bestiario(e=None):
    if not ESTADO_ACTUAL:
        return
    best_db = db.cargar_bestiario(ESTADO_ACTUAL.partida_id)
    ESTADO_ACTUAL.bestiario = best_db
    html = ui_web.renderizar_bestiario(ESTADO_ACTUAL)
    mostrar_contenido(html)


def ui_ver_estadisticas(e=None):
    if not ESTADO_ACTUAL:
        return
    mostrar_contenido(ui_web.renderizar_estadisticas(ESTADO_ACTUAL))

# ============================================================
#  REGISTRO DE CALLBACKS GLOBALES
# ============================================================

setattr(js.window, "nueva_partida_click", nueva_partida_click)
setattr(js.window, "ui_iniciar_combate", ui_iniciar_combate)
setattr(js.window, "ui_avanzar_zona", ui_avanzar_zona)
setattr(js.window, "ui_volver_menu", ui_volver_menu)
setattr(js.window, "ui_ver_inventario", ui_ver_inventario)
setattr(js.window, "ui_ver_bestiario", ui_ver_bestiario)
setattr(js.window, "ui_ver_estadisticas", ui_ver_estadisticas)
setattr(js.window, "ui_guardar_salir", ui_guardar_salir)
setattr(js.window, "ui_volver_campana", ui_volver_campana)

# ============================================================
#  ARRANQUE
# ============================================================

mostrar_loading()
render_menu()