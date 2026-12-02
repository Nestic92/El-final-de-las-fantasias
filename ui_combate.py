# ui_combate.py
import js
import asyncio
import re
import logica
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
        html = f"""
        <div class="panel">
            <h2 style="text-align: center; color: #ffcc00;">{self.contexto}</h2>
            <div style="text-align: center; color: #888; margin-bottom: 15px;">Turno {self.motor.turno}</div>
            
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px;">
                <div>
                    <h3 style="color: #00e0ff; text-align: center;">Héroes</h3>
                    <div id="combat-heroes" style="display: flex; flex-direction: column; gap: 8px;"></div>
                </div>
                <div>
                    <h3 style="color: #ff5555; text-align: center;">Enemigos</h3>
                    <div id="combat-enemies" style="display: flex; flex-direction: column; gap: 8px;"></div>
                </div>
            </div>
            
            <div id="combat-actions" style="margin-top: 15px; min-height: 80px;"></div>
            
            <h3 style="margin-top: 20px;">Registro</h3>
            <div id="combat-log" style="background: #000; border: 1px solid #333; padding: 10px; height: min(30vh, 220px); min-height: 120px; overflow-y: auto; font-family: monospace; font-size: 13px;"></div>
        </div>
        """
        self.container.innerHTML = html
        self._refrescar_paneles()
        asyncio.ensure_future(self._iniciar_combate())

    def _refrescar_paneles(self):
        # Héroe cuyo turno está activo
        actor_actual = self.motor.actor_actual()
        html_h = ""
        for h in self.heroes:
            if not h.vivo:
                html_h += f"""
                <div style="background:#1a1a1a; border:1px solid #333; padding:8px; border-radius:4px; opacity:0.5; display:flex; align-items:center; gap:10px;">
                    <img src="imagenes/{h.clase.lower().replace(' ', '_')}.png" style="width:30px; height:30px; flex:0 0 30px; border-radius:50%; border:2px solid #444;" onerror="this.style.display='none';">
                    <div><strong>{h.nombre}</strong> <span style="color:red;">MUERTO</span></div>
                </div>
                """
                continue
            
            avatar = f"imagenes/{h.clase.lower().replace(' ', '_')}.png"
            pct_hp = (h.hp / h.hp_max) * 100
            pct_mp = (h.mana / h.mana_max) * 100 if h.mana_max > 0 else 0
            mp_bar = f'<div style="background:#000; height:6px; border-radius:2px; margin-top:2px;"><div style="background:#3a6ad0; height:100%; width:{pct_mp}%;"></div></div>' if h.mana_max > 0 else ""
            efectos = logica.efectos_str(h)
            efx_html = f'<div style="color:#66d9ff; font-size:0.8em; margin-top:2px;">{efectos}</div>' if efectos else ""
            
            es_turno = actor_actual is h
            borde = "2px solid #ffcc00" if es_turno else "1px solid #333"
            brillo = "0 0 10px rgba(255,204,0,.28)" if es_turno else "none"
            etiqueta_turno = '<span style="color:#ffcc00;font-size:.75em;font-weight:bold">TURNO ACTIVO</span>' if es_turno else ""
            html_h += f"""
            <div style="background:#1a1a1a; border:{borde}; box-shadow:{brillo}; padding:7px; border-radius:4px; display:flex; gap:8px; align-items:center;">
                <img src="{avatar}" style="width:30px; height:30px; flex:0 0 30px; border-radius:50%; border:2px solid #444;" onerror="this.style.display='none';">
                <div style="flex:1;">
                    <div style="display:flex; justify-content:space-between;">
                        <strong style="font-size:.92em">{h.nombre}</strong>
                        <span style="color:#aaa;font-size:.8em">Nv{h.nivel}</span>
                    </div>
                    <div>{etiqueta_turno}</div>
                    <div style="background:#000; height:7px; border-radius:2px; margin-top:4px;"><div style="background:#44cc44; height:100%; width:{pct_hp}%;"></div></div>
                    <div style="font-size:0.8em; color:#aaa; margin-top:2px;">HP: {h.hp}/{h.hp_max}</div>
                    {mp_bar}
                    {efx_html}
                </div>
            </div>
            """
        js.document.getElementById("combat-heroes").innerHTML = html_h
        
        # Enemigos
        html_e = ""
        for i, e in enumerate(self.enemigos):
            if not e.vivo:
                html_e += f"""
                <div style="background:#1a1a1a; border:1px solid #333; padding:8px; border-radius:4px; opacity:0.5; display:flex; align-items:center; gap:10px;">
                    <img src="imagenes/bestiario/{e.nombre.split('#')[0].strip().lower().replace(' ', '_')}.png" style="width:30px; height:30px; flex:0 0 30px; border-radius:50%; border:2px solid #444;" onerror="this.style.display='none';">
                    <div><strong>{e.nombre}</strong> <span style="color:red;">CAÍDO</span></div>
                </div>
                """
                continue
            
            ruta_img = f"imagenes/bestiario/{e.nombre.split('#')[0].strip().lower().replace(' ', '_')}.png"
            pct_hp = (e.hp / e.hp_max) * 100
            efectos = logica.efectos_str(e)
            efx_html = f'<div style="color:#ff66aa; font-size:0.8em; margin-top:2px;">{efectos}</div>' if efectos else ""
            jefe_tag = ' <span style="color:#ffcc00;">★JEFE</span>' if e.es_jefe else ""
            
            html_e += f"""
            <div style="background:#1a1a1a; border:1px solid #333; padding:8px; border-radius:4px; display:flex; gap:10px; align-items:center;">
                <img src="{ruta_img}" style="width:30px; height:30px; flex:0 0 30px; border-radius:50%; border:2px solid #444;" onerror="this.style.display='none';">
                <div style="flex:1;">
                    <div style="display:flex; justify-content:space-between;">
                        <strong>{e.nombre}</strong>{jefe_tag}
                    </div>
                    <div style="background:#000; height:8px; border-radius:2px; margin-top:4px;"><div style="background:#cc3333; height:100%; width:{pct_hp}%;"></div></div>
                    <div style="font-size:0.8em; color:#aaa; margin-top:2px;">HP: {e.hp}/{e.hp_max}</div>
                    {efx_html}
                </div>
            </div>
            """
        js.document.getElementById("combat-enemies").innerHTML = html_e

    def _loggear(self, texto):
        log_div = js.document.getElementById("combat-log")
        texto_limpio = re.sub(r'\x1b\[[0-9;]*m', '', texto)
        
        p = js.document.createElement("div")
        p.innerText = texto_limpio
        if "TURNO" in texto_limpio or "Orden:" in texto_limpio:
            p.style.color = "#ffcc00"
            p.style.fontWeight = "bold"
        elif "daño" in texto_limpio or "CAÍDO" in texto_limpio:
            p.style.color = "#ff5555"
        elif "cura" in texto_limpio or "regenera" in texto_limpio or "+" in texto_limpio:
            p.style.color = "#55ff55"
        elif "esquiva" in texto_limpio:
            p.style.color = "#ffaa00"
        else:
            p.style.color = "#ccc"
            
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
        html = '<div style="display: flex; flex-wrap: wrap; gap: 8px;">'
        
        for i, op in enumerate(opciones):
            habilitada = op.get("habilitada", True)
            disabled = "" if habilitada else "disabled"
            estilo = "" if habilitada else "opacity:0.4; cursor:not-allowed;"
            
            func_name = f"accion_{i}"
            def _cb(idx=i):
                self._procesar_accion(opciones[idx])
            setattr(js.window, func_name, _cb)
            
            descripcion = op.get("desc", "")
            meta = []
            if op.get("mana_cost", 0): meta.append(f"{op['mana_cost']} MP")
            if op.get("cd", 0): meta.append(f"CD {op['cd']}")
            detalle = " · ".join(meta)
            sub = f'<small style="display:block;color:#aaa;font-size:.78em;margin-top:4px;white-space:normal">{descripcion or detalle}</small>' if (descripcion or detalle) else ""
            html += f'<button class="menu-btn" title="{descripcion}" style="flex:1 1 180px;padding:9px 10px;font-size:.95em;{estilo}" onclick="{func_name}()" {disabled}><strong>{op["label"]}</strong>{sub}</button>' 
            
        html += '</div>'
        html += '<div style="margin-top:10px;border-top:1px solid #333;padding-top:10px"><button class="menu-btn" style="border-color:#c55;color:#e88;padding:9px 12px;font-size:.95em" onclick="combat_huir()">Huir del combate</button><small style="display:block;color:#888">Retirarse termina el encuentro sin recompensas ni avance de zona.</small></div>'
        setattr(js.window, "combat_huir", self._huir_combate)
        js.document.getElementById("combat-actions").innerHTML = html

    def _huir_combate(self):
        if not self._esperando_accion or self.motor.resultado:
            return
        self.motor.resultado = "huida"
        self._accion_resuelta = True
        self._loggear("El grupo se retira del combate.")
        js.document.getElementById("combat-actions").innerHTML = '<p style="color:#e88">Retirada en curso...</p>'

    def _procesar_accion(self, op):
        tipo = op["tipo"]
        
        if tipo == "atacar":
            vivos = [e for e in self.enemigos if e.vivo]
            self._pedir_objetivo(vivos, "enemigo", self._ejecutar_ataque)
        
        elif tipo == "habilidad":
            hab = op["hab"]
            objetivos, etiqueta = self.motor.objetivos_para(hab)
            if etiqueta:
                self._pedir_objetivo(objetivos, etiqueta, lambda o: self._ejecutar_habilidad(hab, [o]))
            else:
                self._ejecutar_habilidad(hab, objetivos)
        
        elif tipo == "pocion_hp":
            vivos = [h for h in self.heroes if h.vivo]
            self._pedir_objetivo(vivos, "aliado a curar", lambda o: self._ejecutar_pocion("hp", o))
        
        elif tipo == "pocion_mp":
            vivos = [h for h in self.heroes if h.vivo and h.mana_max > 0]
            self._pedir_objetivo(vivos, "aliado a restaurar maná", lambda o: self._ejecutar_pocion("mp", o))
        
        elif tipo == "esencia_fenix":
            caidos = [h for h in self.heroes if not h.vivo]
            self._pedir_objetivo(caidos, "aliado caído", self._ejecutar_esencia)
        
        elif tipo == "panacea":
            self._ejecutar_panacea()

    def _pedir_objetivo(self, lista, etiqueta, callback):
        html = f'<div style="margin-bottom: 8px; color: #ffcc00;"><strong>Elegí {etiqueta}:</strong></div><div style="display: flex; flex-wrap: wrap; gap: 8px;">'
        
        for i, obj in enumerate(lista):
            func_name = f"objetivo_{i}"
            def _cb(o=obj, cb=callback):
                cb(o)
            setattr(js.window, func_name, _cb)
            html += f'<button class="menu-btn" style="flex: 1 1 150px;" onclick="{func_name}()">{obj.nombre}</button>'
        
        setattr(js.window, "objetivo_cancelar", lambda: self._mostrar_acciones(self.motor.actor_actual()))
        html += '<button class="menu-btn" style="flex: 1 1 150px; color: #cc5555;" onclick="objetivo_cancelar()">Cancelar</button>'
        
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
        js.document.getElementById("combat-actions").innerHTML = '<p style="color:#888; font-style:italic;">Procesando...</p>'