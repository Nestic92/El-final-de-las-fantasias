# ui_combate.py
import js
import asyncio
import re
import logica
import info_acciones
import sprites
from logica import MotorCombate

class PantallaCombate:
    def __init__(self, heroes, enemigos, consumibles, on_fin, contexto="Combate"):
        self.heroes = heroes
        self.enemigos = enemigos
        self.consumibles = consumibles
        self.on_fin = on_fin
        self.contexto = contexto
        self.motor = MotorCombate(heroes, enemigos, consumibles)
        
        self.container = js.document.getElementById("app-content")
        self._esperando_accion = False
        self._accion_resuelta = False
        
    def render(self):
        js.document.body.classList.add("en-combate")
        clase_jefe = " combate-jefe" if any(e.es_jefe for e in self.enemigos) else ""
        html = f"""
        <div class="panel combate{clase_jefe}">
            <div class="combate-cabecera">
                <h2 class="titulo-combate">{self.contexto}</h2>
                <div class="contador-turno">Turno <span id="combat-turn">{self.motor.turno}</span></div>
            </div>
            <div class="campo-batalla">
                <section class="col-bando">
                    <h3 class="bando bando-heroes">Héroes</h3>
                    <div id="combat-heroes" class="lista-combate"></div>
                </section>
                <section class="col-bando">
                    <h3 class="bando bando-enemigos">Enemigos</h3>
                    <div id="combat-enemies" class="lista-combate"></div>
                </section>
            </div>
            <div class="zona-accion">
                <div id="combat-actions"></div>
                <h3 class="titulo-registro">Registro</h3>
                <div id="combat-log"></div>
            </div>
        </div>
        """
        self.container.innerHTML = html
        self._refrescar_paneles()
        asyncio.ensure_future(self._iniciar_combate())

    def _barra(self, actual, maximo, tipo):
        pct = max(0, min(100, actual / maximo * 100)) if maximo else 0
        return f'<div class="barra-combate"><div class="barra-fill barra-{tipo}" style="width:{pct}%"></div></div>'

    def _retrato(self, ruta, clase_css="retrato"):
        return f'<img class="{clase_css}" src="{ruta}" alt="" onerror="this.hidden=true">'

    def _refrescar_paneles(self):
        # Héroe cuyo turno está activo
        actor_actual = self.motor.actor_actual()
        html_h = ""
        for h in self.heroes:
            avatar = self._retrato(sprites.ruta_heroe(h.clase))
            if not h.vivo:
                html_h += f'<div class="unidad heroe caido">{avatar}<div><strong>{h.nombre}</strong> <span class="estado-caido">MUERTO</span></div></div>'
                continue
            es_turno = actor_actual is h
            cifras = f'HP {h.hp}/{h.hp_max}'
            mp = ""
            if h.mana_max > 0:
                cifras += f'<span class="extra"> · MP {h.mana}/{h.mana_max}</span>'
                mp = self._barra(h.mana, h.mana_max, "mp")
            efectos = logica.efectos_str(h)
            efx = f'<div class="efectos">{efectos}</div>' if efectos else ""
            html_h += f"""<div class="unidad heroe{' activo' if es_turno else ''}">{avatar}
                <div class="unidad-info">
                    <div class="unidad-nombre"><strong>{h.nombre}</strong><span class="nivel">Nv{h.nivel}</span></div>
                    {self._barra(h.hp, h.hp_max, "hp")}{mp}
                    <div class="cifras">{cifras}</div>
                    {efx}
                </div>
            </div>"""
        js.document.getElementById("combat-heroes").innerHTML = html_h

        # Enemigos
        html_e = ""
        for e in self.enemigos:
            img = self._retrato(sprites.ruta_enemigo(e.nombre), "retrato retrato-enemigo")
            jefe = " jefe" if e.es_jefe else ""
            if not e.vivo:
                html_e += f'<div class="unidad enemigo{jefe} caido">{img}<div><strong>{e.nombre}</strong> <span class="estado-caido">CAÍDO</span></div></div>'
                continue
            jefe_tag = '<span class="tag-jefe">★JEFE</span>' if e.es_jefe else ""
            efectos = logica.efectos_str(e)
            efx = f'<div class="efectos">{efectos}</div>' if efectos else ""
            html_e += f"""<div class="unidad enemigo{jefe}">{img}
                <div class="unidad-info">
                    <div class="unidad-nombre"><strong>{e.nombre}</strong>{jefe_tag}</div>
                    {self._barra(e.hp, e.hp_max, "enemigo")}
                    <div class="cifras">HP {e.hp}/{e.hp_max}<span class="extra"> · DEF {e.dfs_efectiva}{' · No-muerto' if e.no_muerto else ''}</span></div>
                    {efx}
                </div>
            </div>"""
        js.document.getElementById("combat-enemies").innerHTML = html_e
        js.document.getElementById("combat-turn").innerText = str(self.motor.turno)

    def _loggear(self, texto):
        log_div = js.document.getElementById("combat-log")
        texto_limpio = re.sub(r'\x1b\[[0-9;]*m', '', texto)
        
        p = js.document.createElement("div")
        p.innerText = texto_limpio
        if "TURNO" in texto_limpio or "Orden" in texto_limpio:
            p.className = "log-turno"
        elif "daño" in texto_limpio or "CAÍDO" in texto_limpio:
            p.className = "log-dano"
        elif "cura" in texto_limpio or "regenera" in texto_limpio or "+" in texto_limpio:
            p.className = "log-cura"
        elif "esquiva" in texto_limpio:
            p.className = "log-esquiva"
        else:
            p.className = "log-info"

        log_div.appendChild(p)
        log_div.scrollTop = log_div.scrollHeight

    async def _iniciar_combate(self):
        self._loggear(f"=== {self.contexto} ===")
        self._loggear(f"Orden de turno: " + " → ".join(
            f"{p.nombre}({p.stat_total('spd')})" for p in self.motor.cola
        ))
        
        while not self.motor.resultado:
            actor = self.motor.actor_actual()
            if actor is None:
                self.motor.avanzar()
                if self.motor.resultado:
                    break
                continue
                
            puede, log_inicio = self.motor.iniciar_turno_actor()
            for l in log_inicio:
                self._loggear(l)
            self._refrescar_paneles()
            
            if not puede:
                post = []
                self.motor.post_turno(post)
                for l in post:
                    self._loggear(l)
                self.motor.avanzar()
                self._refrescar_paneles()
                await asyncio.sleep(0.5)
                continue
                
            if actor.equipo_equipo == "heroes":
                self._loggear(f"\n--- Turno de {actor.nombre} ---")
                await self._esperar_accion_jugador(actor)
            else:
                log = []
                self.motor.ejecutar_turno_enemigo(log)
                self.motor.post_turno(log)
                for l in log:
                    self._loggear(l)
                self._refrescar_paneles()
                self.motor.avanzar()
                await asyncio.sleep(0.7)
        
        self._loggear(f"\n=== COMBATE TERMINADO: {self.motor.resultado.upper()} ===")
        self._refrescar_paneles()
        js.document.getElementById("combat-actions").innerHTML = ""
        await asyncio.sleep(1.5)
        self.on_fin(self.motor.resultado, self.motor.turno)

    async def _esperar_accion_jugador(self, heroe):
        self._mostrar_acciones(heroe)
        while not self._accion_resuelta:
            await asyncio.sleep(0.1)
        self._accion_resuelta = False
        self._esperando_accion = False
        self._refrescar_paneles()

    def _mostrar_acciones(self, heroe):
        self._esperando_accion = True
        self._accion_resuelta = False

        opciones = self.motor.opciones_heroe()
        mana = f" · MP {heroe.mana}/{heroe.mana_max}" if heroe.mana_max > 0 else ""
        html = f'<div class="cabecera-acciones"><span><strong>{heroe.nombre}</strong> ({heroe.clase}) · ATK {heroe.atk_efectivo} · DEF {heroe.dfs_efectiva}{mana}</span><button class="btn-huir" onclick="combat_huir()" title="Retirarse termina el encuentro sin recompensas ni avance de zona.">Huir</button></div>'
        html += '<div class="grilla-acciones">'

        for i, op in enumerate(opciones):
            disabled = "" if op.get("habilitada", True) else "disabled"
            func_name = f"accion_{i}"
            def _cb(idx=i):
                self._procesar_accion(opciones[idx])
            setattr(js.window, func_name, _cb)

            desc, chips, aviso = info_acciones.detalle(op, heroe, self.heroes)
            chips_html = "".join(f'<span class="chip chip-{tipo}">{texto}</span>' for tipo, texto in chips)
            aviso_html = f'<span class="accion-aviso">{aviso}</span>' if aviso else ""
            html += f'<button class="menu-btn accion" onclick="{func_name}()" {disabled}><strong>{op["label"]}</strong><span class="accion-desc">{desc}</span><span class="chips">{chips_html}</span>{aviso_html}</button>'

        html += '</div>'
        setattr(js.window, "combat_huir", self._huir_combate)
        js.document.getElementById("combat-actions").innerHTML = html

    def _huir_combate(self):
        if not self._esperando_accion or self.motor.resultado:
            return
        if not js.confirm("¿Huir del combate? No habrá recompensas ni avance de zona."):
            return
        self.motor.resultado = "huida"
        self._accion_resuelta = True
        self._loggear("El grupo se retira del combate.")
        js.document.getElementById("combat-actions").innerHTML = '<p class="aviso-huida">Retirada en curso...</p>'

    def _procesar_accion(self, op):
        tipo = op["tipo"]
        
        if tipo == "atacar":
            vivos = [e for e in self.enemigos if e.vivo]
            self._pedir_objetivo(vivos, "enemigo", self._ejecutar_ataque, op)
        
        elif tipo == "habilidad":
            hab = op["hab"]
            objetivos, etiqueta = self.motor.objetivos_para(hab)
            if etiqueta:
                self._pedir_objetivo(objetivos, etiqueta, lambda o: self._ejecutar_habilidad(hab, [o]), op)
            else:
                self._ejecutar_habilidad(hab, objetivos)
        
        elif tipo == "pocion_hp":
            vivos = [h for h in self.heroes if h.vivo]
            self._pedir_objetivo(vivos, "aliado a curar", lambda o: self._ejecutar_pocion("hp", o), op)
        
        elif tipo == "pocion_mp":
            vivos = [h for h in self.heroes if h.vivo and h.mana_max > 0]
            self._pedir_objetivo(vivos, "aliado a restaurar maná", lambda o: self._ejecutar_pocion("mp", o), op)
        
        elif tipo == "esencia_fenix":
            caidos = [h for h in self.heroes if not h.vivo]
            self._pedir_objetivo(caidos, "aliado caído", self._ejecutar_esencia, op)
        
        elif tipo == "panacea":
            self._ejecutar_panacea()

    def _pedir_objetivo(self, lista, etiqueta, callback, op):
        actor = self.motor.actor_actual()
        html = f'<div class="cabecera-acciones">{op["label"]}: elegí {etiqueta}</div><div class="grilla-acciones">'

        for i, obj in enumerate(lista):
            func_name = f"objetivo_{i}"
            def _cb(o=obj, cb=callback):
                cb(o)
            setattr(js.window, func_name, _cb)
            info = info_acciones.detalle_objetivo(op, actor, obj)
            html += f'<button class="menu-btn accion" onclick="{func_name}()"><strong>{obj.nombre}</strong><span class="accion-desc objetivo-info">{info}</span></button>'

        setattr(js.window, "objetivo_cancelar", lambda: self._mostrar_acciones(self.motor.actor_actual()))
        html += '<button class="menu-btn accion btn-peligro" onclick="objetivo_cancelar()"><strong>Cancelar</strong></button>'
        html += '</div>'
        js.document.getElementById("combat-actions").innerHTML = html

    def _ejecutar_ataque(self, objetivo):
        log = []
        self.motor.ejecutar_atacar(objetivo, log)
        self._resolver(log)

    def _ejecutar_habilidad(self, hab, objetivos):
        log = []
        ok = self.motor.ejecutar_habilidad(hab, objetivos, log)
        self._resolver(log, ok)

    def _ejecutar_pocion(self, tipo, objetivo):
        log = []
        ok = self.motor.ejecutar_pocion(tipo, objetivo, log)
        self._resolver(log, ok)

    def _ejecutar_esencia(self, aliado):
        log = []
        ok = self.motor.ejecutar_esencia(aliado, log)
        self._resolver(log, ok)

    def _ejecutar_panacea(self):
        log = []
        ok = self.motor.ejecutar_panacea(log)
        self._resolver(log, ok)

    def _resolver(self, log, ok=True):
        if not ok:
            self._loggear("Acción no válida (CD o maná insuficiente).")
            self._mostrar_acciones(self.motor.actor_actual())
            return
        
        self.motor.post_turno(log)
        for l in log:
            self._loggear(l)
        self.motor.avanzar()
        self._accion_resuelta = True
        js.document.getElementById("combat-actions").innerHTML = '<p class="procesando">Procesando...</p>'