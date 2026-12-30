import logica


DANO = {
    "Pugios":          {"mult": 0.50},
    "Golpe de Escudo": {"mult": 1.0},
    "Robar Vida":      {"mult": 1.0},
    "Quebrar Almas":   {"mult": 0.30},
    "Golpe Sacro":     {"mult": 1.0, "bonus": 2.0},
    "Frenesí":         {"mult": 0.8, "golpes": 2},
    "Parte Armaduras": {"mult": 1.5, "ignora": 0.5},
    "Fuego Sacro":     {"mult": 1.0, "bonus": 2.0},
}
ATAQUE = {"mult": 1.0}


CURA = {"Forma de Oso": 0.15, "Pulso del Bosque": 0.15, "Bálsamo": 0.10, "Sanar Heridas": 0.15}

OBJETIVOS = {
    "self": "Propio", "enemy": "1 enemigo", "aoe_enemy": "Todos los enemigos",
    "ally": "1 aliado", "aoe_ally": "Todo el grupo",
}


def rango_dano(usuario, objetivo, mult=1.0, ignora=0.0, bonus=1.0):
    
    valores = []
    for tirada in (usuario.atk_efectivo - 3, usuario.atk_efectivo + 3):
        bruto = int(tirada * mult)
        dfs = objetivo.dfs_efectiva * (1 - ignora)
        dano = max(1, int(bruto * (1 - dfs / (dfs + logica.DEF_K))))
        if bonus > 1 and objetivo.no_muerto:
            dano = int(dano * bonus)
        valores.append(dano)
    return valores[0], valores[1]


def _poder(usuario, datos):
    atk, mult = usuario.atk_efectivo, datos["mult"]
    texto = f"Poder {max(0, int((atk - 3) * mult))}–{int((atk + 3) * mult)}"
    if datos.get("golpes", 1) > 1:
        texto += f" ×{datos['golpes']}"
    return texto


def detalle(op, heroe, grupo):
    
    tipo = op["tipo"]
    if tipo == "atacar":
        return "Golpe básico con el arma.", [("objetivo", "1 enemigo"), ("dano", _poder(heroe, ATAQUE)), ("mp", "Sin coste")], ""
    if tipo == "pocion_hp":
        return "Restaura 30% del HP máximo.", [("objetivo", "1 aliado"), ("cura", "+30% HP")], ""
    if tipo == "pocion_mp":
        return "Restaura 40% del MP máximo.", [("objetivo", "1 aliado con maná"), ("mp", "+40% MP")], ""
    if tipo == "esencia_fenix":
        return "Revive a un caído y limpia sus efectos.", [("objetivo", "1 caído"), ("cura", "Revive con 50% HP")], ""
    if tipo == "panacea":
        return "Quita aturdimiento, quemadura, veneno y penalizaciones.", [("objetivo", "Propio")], ""

    hab = op["hab"]
    chips = [("objetivo", OBJETIVOS.get(hab.targeting, hab.targeting))]
    if hab.nombre in DANO:
        chips.append(("dano", _poder(heroe, DANO[hab.nombre])))
    if hab.nombre in CURA:
        receptores = [a for a in grupo if a.vivo] if hab.targeting == "aoe_ally" else [heroe]
        if hab.targeting == "ally":
            chips.append(("cura", f"+{int(CURA[hab.nombre] * 100)}% HP"))
        else:
            real = sum(min(int(a.hp_max * CURA[hab.nombre]), a.hp_max - a.hp) for a in receptores)
            chips.append(("cura", f"Cura ahora: {real} HP"))
    chips.append(("mp", f"{hab.mana_cost} MP" if hab.mana_cost else "Sin coste"))
    # El CD baja 1 al terminar el mismo turno, por eso la espera real es CD - 1.
    espera = max(0, hab.cooldown - 1)
    chips.append(("cd", f"Espera {espera} turno{'s' if espera != 1 else ''}" if espera else "Sin espera"))

    avisos = []
    if hab.cd_actual > 0:
        avisos.append(f"En recarga: falta{'n' if hab.cd_actual != 1 else ''} {hab.cd_actual} turno{'s' if hab.cd_actual != 1 else ''}")
    if hab.mana_cost > heroe.mana:
        avisos.append(f"Faltan {hab.mana_cost - heroe.mana} MP")
    return hab.desc, chips, " · ".join(avisos)


def detalle_objetivo(op, actor, objetivo):
   
    tipo = op["tipo"]
    hp = f"HP {objetivo.hp}/{objetivo.hp_max}"
    if tipo == "pocion_hp":
        return f"{hp} · +{min(int(objetivo.hp_max * 0.30), objetivo.hp_max - objetivo.hp)} HP"
    if tipo == "pocion_mp":
        return f"MP {objetivo.mana}/{objetivo.mana_max} · +{min(int(objetivo.mana_max * 0.40), objetivo.mana_max - objetivo.mana)} MP"
    if tipo == "esencia_fenix":
        return f"Revive con {int(objetivo.hp_max * 0.50)} HP"

    nombre = op["hab"].nombre if tipo == "habilidad" else None
    if nombre in CURA:
        return f"{hp} · +{min(int(objetivo.hp_max * CURA[nombre]), objetivo.hp_max - objetivo.hp)} HP"
    datos = ATAQUE if tipo == "atacar" else DANO.get(nombre)
    if datos is None:
        if nombre == "Marchitar":
            return f"{hp} · DEF {objetivo.dfs_efectiva}"
        return hp
    minimo, maximo = rango_dano(actor, objetivo, datos["mult"], datos.get("ignora", 0.0), datos.get("bonus", 1.0))
    acierto = round(min(1.0, logica.probabilidad_acierto(actor, objetivo)) * 100)
    por_golpe = " por golpe" if datos.get("golpes", 1) > 1 else ""
    return f"{hp} · Acierto {acierto}% · Daño {minimo}–{maximo}{por_golpe}"
