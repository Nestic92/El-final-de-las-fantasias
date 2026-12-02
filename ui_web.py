# ui_web.py
import logica
from logica import DIALOGOS, titulo_acto, EQUIPOS, ZONAS_JEFE, VICTORIA_JEFE
from logica import CATALOGO, JEFES, UNDEAD


def renderizar_barra(actual, maximo, tipo="hp"):
    pct = max(0, min(100, (actual / maximo) * 100)) if maximo else 0
    clase_fill = "barra-hp" if tipo == "hp" else "barra-mp"
    return f"""<div class="barra-container"><div class="barra-fill {clase_fill}" style="width:{pct}%;"></div><div class="barra-text">{actual}/{maximo}</div></div>"""


def renderizar_heroe(h):
    if not h.vivo:
        return f"""<div class="hero-card" style="opacity:.5"><div class="header"><span>{h.nombre}</span><span style="color:#f55">FUERA DE COMBATE</span></div><div class="clase">{h.clase} Nv{h.nivel}</div></div>"""
    mp_bar = renderizar_barra(h.mana, h.mana_max, "mp") if h.mana_max > 0 else ""
    return f"""<div class="hero-card"><div class="header"><span>{h.nombre}</span><span style="color:#fc0">Nv{h.nivel}</span></div><div class="clase">{h.clase} {logica.tag_equipo(h)}</div><div style="margin-top:8px">{renderizar_barra(h.hp,h.hp_max)}{mp_bar}</div></div>"""


def renderizar_campana(estado, resultados_pendientes=None):
    if resultados_pendientes:
        return renderizar_resultados(estado, resultados_pendientes)
    z = estado.zona
    if z > 33:
        return "<div class='panel'><h2>¡Has completado el juego!</h2></div>"
    acto, dialogo = titulo_acto(z), DIALOGOS.get(z, "")
    banter_html = ""
    banter = logica.obtener_banter(z)
    if banter:
        a, la, b, lb = banter
        banter_html = f"<div class='camp-dialog' style='border-left-color:#888;color:#bbb;font-size:.95em;font-style:italic'><p><strong>{a}:</strong> \"{la}\"</p><p><strong>{b}:</strong> \"{lb}\"</p></div>"
    heroes = "".join(renderizar_heroe(h) for h in estado.heroes)
    texto = f"¡Enfrentar a {ZONAS_JEFE[z]}!" if z in ZONAS_JEFE else "Avanzar al Combate"
    c = estado.consumibles
    return f"""<div class="panel"><div class="camp-header"><h2>{acto}</h2><h3>Zona {z}/33</h3></div><div class="camp-dialog">\"{dialogo}\"</div>{banter_html}<h3>Tu Grupo</h3><div class="party-grid">{heroes}</div><h3>Recursos del Grupo</h3><p style="color:#aaa">Pociones Vida: <span style="color:#5f5">{c.get('pocion_hp',0)}</span> | Pociones Maná: <span style="color:#59f">{c.get('pocion_mp',0)}</span> | Esencia Fénix: <span style="color:#fd5">{c.get('esencia_fenix',0)}</span> | Panacea: <span style="color:#5dd">{c.get('panacea',0)}</span></p><div class="actions-row" style="margin-top:20px"><button class="menu-btn" onclick="ui_ver_inventario()">Inventario</button><button class="menu-btn" onclick="ui_ver_bestiario()">Bestiario</button><button class="menu-btn" onclick="ui_ver_estadisticas()">Personajes y habilidades</button><button class="menu-btn" style="color:#fc0;border-color:#fc0" onclick="ui_iniciar_combate()">{texto}</button><button class="menu-btn" onclick="ui_guardar_salir()" style="color:#c55;border-color:#c55">Guardar y Salir</button></div></div>"""


def renderizar_resultados(estado, r):
    z, resumen = r["zona_completada"], r["resumen"]
    if r["es_jefe"]:
        jefe = ZONAS_JEFE.get(z)
        dialogo = f"<div class='camp-dialog' style='border-left-color:#fc0;color:#fc0'>{VICTORIA_JEFE.get(jefe,'El jefe ha caído.')}</div>"
    else:
        dialogo = f"<div class='camp-dialog'>El grupo sigue adelante. Próxima parada: zona {z+1}.</div>"
    logros = f"<p><strong>Turnos:</strong> {r['turnos']}</p><p><strong>Daño hecho:</strong> {resumen['dano_hecho']} | <strong>Recibido:</strong> {resumen['dano_recibido']}</p>"
    if resumen.get("mvp"):
        h = resumen["mvp"]; logros += f"<p><strong>MVP:</strong> {h.nombre} ({h.dano_hecho_combate} daño)</p>"
    if resumen.get("peor_hp"):
        h = resumen["peor_hp"]; logros += f"<p><strong>Menor HP:</strong> {h.nombre} ({h.hp_minimo_combate}/{h.hp_max} HP)</p>"
    if resumen.get("muertos"):
        logros += f"<p style='color:#f55'><strong>Caídos:</strong> {', '.join(h.nombre for h in resumen['muertos'])}</p>"
    if resumen.get("pociones", 0): logros += f"<p><strong>Pociones usadas:</strong> {resumen['pociones']}</p>"
    if r.get("exp_msgs"):
        import re
        logros += "<h4>Experiencia</h4>"
        for msg in r["exp_msgs"]:
            limpio = re.sub(r"\x1b\[[0-9;]*m", "", msg)
            logros += f"<p style='color:#fd5'>{limpio}</p>"
    if r.get("loot_eq") or r.get("loot_cons"):
        logros += "<h4>Botín</h4>"
        if r.get("loot_eq"):
            partes = [f"{it} (Tier {EQUIPOS[it]['tier']})" for it in r["loot_eq"]]
            logros += f"<p style='color:#fc0'>Equipo: {', '.join(partes)}</p>"
        if r.get("loot_cons"): logros += f"<p style='color:#5dd'>Consumibles: {', '.join(r['loot_cons'])}</p>"
    return f"""<div class="panel"><div class="camp-header"><h2>ZONA {z}/33 COMPLETADA</h2></div>{dialogo}<div style="background:#111;padding:15px;border-radius:6px">{logros}</div><div class="actions-row" style="margin-top:20px"><button class="menu-btn" onclick="ui_ver_inventario()">Inventario</button><button class="menu-btn" style="color:#fc0;border-color:#fc0" onclick="ui_avanzar_zona()">Ir a Zona {z+1}</button></div></div>"""


def renderizar_inventario(estado):
    import js
    if not estado.stash:
        html_stash = "<p style='color:#888'>(vacío)</p>"
    else:
        html_stash = "<div style='display:flex;flex-direction:column;gap:7px'>"
        for i, item in enumerate(estado.stash):
            eq = EQUIPOS[item]
            bonus = ", ".join(f"{k.upper()} +{v}" for k,v in eq["bonus"].items()) or "Sin bonus"
            clases = "/".join(eq.get("clases") or ["todas"])
            desc = logica.DESCRIPCIONES_ITEMS.get(item,"Sin descripción.")
            html_stash += f"<div class='inv-item'><div><strong>{item}</strong> <span style='color:#888'>(Tier {eq['tier']})</span><br><small>{bonus} | [{clases}]</small><br><small style='color:#999;font-style:italic'>{desc}</small></div><div class='inv-buttons'><button class='btn-mini' onclick='inventario_equipar_{i}()'>Equipar</button><button class='btn-mini' style='color:#c55;border-color:#c55' onclick='inventario_tirar_{i}()'>Tirar</button></div></div>"
            def equipar(idx=i):
                import main; main.ui_equipar_item(idx)
            def tirar(idx=i):
                import main; main.ui_tirar_item(idx)
            setattr(js.window,f"inventario_equipar_{i}",equipar); setattr(js.window,f"inventario_tirar_{i}",tirar)
        html_stash += "</div>"
    html_heroes = ""
    for i,h in enumerate(estado.heroes):
        slots = " | ".join(f"{s}: {h.equipo.get(s) or '—'}" for s in ("arma","armadura","amuleto"))
        html_heroes += f"<div class='inv-item'><div><strong>{h.nombre}</strong> <small>({h.clase} Nv{h.nivel})</small><div><small>{slots}</small></div></div><button class='btn-mini' onclick='inventario_desequipar_{i}()'>Desequipar</button></div>"
        def desequipar(idx=i):
            import main; main.ui_desequipar_heroe(idx)
        setattr(js.window,f"inventario_desequipar_{i}",desequipar)
    c=estado.consumibles
    def usar_hp(e=None):
        import main; main.ui_usar_pocion("hp")
    def usar_mp(e=None):
        import main; main.ui_usar_pocion("mp")
    setattr(js.window,"inventario_usar_pocion_hp",usar_hp); setattr(js.window,"inventario_usar_pocion_mp",usar_mp)
    return f"""<div class="panel"><div class="camp-header"><h2>INVENTARIO</h2></div><div class="inventory-grid"><section><h3>Equipo Guardado</h3>{html_stash}</section><section><h3>Héroes y equipo</h3>{html_heroes}</section></div><h3 style="margin-top:20px">Consumibles del Grupo</h3><p>Pociones Vida: <span style="color:#5f5">{c.get('pocion_hp',0)}</span> <button class="btn-mini" onclick="inventario_usar_pocion_hp()">Usar</button> | Pociones Maná: <span style="color:#59f">{c.get('pocion_mp',0)}</span> <button class="btn-mini" onclick="inventario_usar_pocion_mp()">Usar</button></p><p style="color:#888">Esencia Fénix: {c.get('esencia_fenix',0)} | Panacea: {c.get('panacea',0)}</p><div class="actions-row"><button class="menu-btn" onclick="ui_volver_campana()">Volver a la Campaña</button></div></div>"""


def _pasiva(clase):
    return {
        "Gladiador": "Instinto de Arena: obtiene ATK adicional por cada enemigo derrotado durante el combate.",
        "Nigromante": "Cosecha de Almas: recupera 10% de su HP máximo y 10% de su MP máximo cada vez que derrota a un enemigo.",
        "Druida": "Regeneración: al comenzar su turno, recupera 5% de HP si está por debajo del 40% de vida.",
        "Paladín": "Temple sagrado: obtiene +20% DEF cuando su HP cae por debajo del 30%.",
        "Berserker": "Furia: obtiene +10% ATK cuando su HP cae por debajo del 30%.",
        "Mago Blanco": "Aura Sagrada: al comenzar su turno, cura 5% HP y 5% MP a aliados vivos por debajo del 25% de HP.",
    }.get(clase,"Sin pasiva especial descrita.")


def renderizar_estadisticas(estado):
    tarjetas=""
    for h in estado.heroes:
        stats = [("HP",f"{h.hp_max}"),("ATK",str(h.stat_total('atk'))),("DEF",str(h.stat_total('dfs'))),("VEL",str(h.stat_total('spd'))),("PREC",str(h.stat_total('prec'))),("EVA",str(h.stat_total('eva')))]
        if h.mana_max: stats.append(("MP",str(h.mana_max)))
        stat_html="".join(f"<div class='stat-chip'><b>{v}</b><small>{k}</small></div>" for k,v in stats)
        habilidades="".join(f"<div class='skill-row'><b>{hab.nombre}</b><p>{hab.desc or 'Sin descripción.'}</p><small>Objetivo: {hab.targeting} | Coste: {hab.mana_cost} MP | CD: {hab.cooldown}</small></div>" for hab in h.habilidades)
        equipo=" | ".join(f"{slot.title()}: {h.equipo.get(slot) or '—'}" for slot in ("arma","armadura","amuleto"))
        tarjetas += f"<article class='hero-stat-card'><header><div><h3>{h.nombre}</h3><span>{h.clase} · Nivel {h.nivel}</span></div><span style='color:{'#5d5' if h.vivo else '#f55'}'>{'EN PIE' if h.vivo else 'CAÍDO'}</span></header><div class='stats-grid'>{stat_html}</div><h4>Pasiva</h4><p>{_pasiva(h.clase)}</p><h4>Habilidades</h4>{habilidades or '<p>Sin habilidades.</p>'}<h4>Equipo</h4><small>{equipo}</small><p class='xp-line'>EXP: {h.exp}/{h.exp_siguiente}</p></article>"
    return f"""<div class="panel"><div class="camp-header"><h2>PERSONAJES</h2><p>Estadísticas, pasivas y habilidades del grupo</p></div><div class="character-grid">{tarjetas}</div><div class="actions-row" style="margin-top:20px"><button class="menu-btn" onclick="ui_volver_campana()">Volver a la Campaña</button></div></div>"""


def renderizar_bestiario(estado):
    bestiario=getattr(estado,"bestiario",{})
    if not bestiario:
        return "<div class='panel'><h2>BESTIARIO</h2><p style='text-align:center;color:#888'>Aún no has derrotado a ningún enemigo.</p><button class='menu-btn' onclick='ui_volver_campana()'>Volver a la Campaña</button></div>"
    datos_db={**CATALOGO,**JEFES}; cartas=""
    for nombre,veces in bestiario.items():
        d=datos_db.get(nombre)
        if not d: continue
        jefe=nombre in JEFES; undead=nombre in UNDEAD
        tipo="JEFE" if jefe else ("No-Muerto" if undead else "Común")
        color="#fd5" if jefe else ("#f5f" if undead else "#aaa")
        archivo=nombre.lower().replace(" ","_")
        cartas += f"<article class='bestiary-card'><h3>{nombre}</h3><img src='imagenes/bestiario/{archivo}.png' alt='{nombre}' onerror='this.style.display=\"none\"'><b style='color:{color}'>{tipo}</b><p>Derrotado: {veces} veces</p><small>HP: {d['hp']} | ATK: {d['atk']} | DEF: {d['dfs']}</small></article>"
    return f"<div class='panel'><div class='camp-header'><h2>BESTIARIO</h2></div><div class='bestiary-grid'>{cartas}</div><div class='actions-row' style='margin-top:20px'><button class='menu-btn' onclick='ui_volver_campana()'>Volver a la Campaña</button></div></div>"
