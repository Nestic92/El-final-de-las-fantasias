# logica.py
import colorama
from colorama import Fore, Style
import random

colorama.init(autoreset=True)

# ============================================================
#  INTERFAZ (Utilidades de color)
# ============================================================

def color_dano(dano):
    if dano < 10:
        return Style.DIM + str(dano) + Style.RESET_ALL
    elif dano < 30:
        return Style.BRIGHT + str(dano) + Style.RESET_ALL
    elif dano < 60:
        return Fore.YELLOW + Style.BRIGHT + str(dano) + Style.RESET_ALL
    elif dano < 100:
        return Fore.LIGHTRED_EX + Style.BRIGHT + str(dano) + Style.RESET_ALL
    else:
        return Fore.RED + Style.BRIGHT + str(dano) + Style.RESET_ALL

def tag_equipo(p):
    a = "A" if p.equipo.get("arma") else "-"
    r = "R" if p.equipo.get("armadura") else "-"
    m = "M" if p.equipo.get("amuleto") else "-"
    return f"[{a}{r}{m}]"


# ============================================================
#  PERSONAJE
# ============================================================

class Personaje:
    def __init__(self, nombre, equipo, hp, atk, dfs, spd, prec, eva,
                 clase=None, exp_reward=0, es_jefe=False, no_muerto=False,
                 mana=0, mana_max=0,
                 aplica_veneno=0.0, aplica_quemadura=0.0, aplica_stun=0.0,
                 lifesteal_pct=0.0):
        self.nombre = nombre
        self.equipo_equipo = equipo
        self.equipo = {"arma": None, "armadura": None, "amuleto": None}
        self.hp = hp
        self.hp_max = hp
        self.atk = atk
        self.dfs = dfs
        self.spd = spd
        self.prec = prec
        self.eva = eva
        self.clase = clase
        self.exp_reward = exp_reward
        self.es_jefe = es_jefe
        self.no_muerto = no_muerto
        self.mana = mana
        self.mana_max = mana_max
        self.aplica_veneno = aplica_veneno
        self.aplica_quemadura = aplica_quemadura
        self.aplica_stun = aplica_stun
        self.lifesteal_pct = lifesteal_pct
        self.nivel = 1
        self.exp = 0
        self.exp_siguiente = 100
        self.habilidades = []
        self.efectos = {}
        self.shield = 0
        self.stun = 0
        self.quemadura = 0
        self.veneno = 0
        self.enemigos_matados = 0
        self.contador_turnos = 0
        # Stats de combate
        self.dano_hecho_combate = 0
        self.dano_recibido_combate = 0
        self.kills_combate = 0
        self.hp_minimo_combate = hp
        self.pociones_usadas_combate = 0

    @property
    def vivo(self):
        return self.hp > 0

    def stat_total(self, stat):
        total = getattr(self, stat)
        for item_name in self.equipo.values():
            if item_name and item_name in EQUIPOS:
                total += EQUIPOS[item_name]["bonus"].get(stat, 0)
        # Los efectos temporales también pueden modificar la evasión.
        if stat == "eva":
            for ef in self.efectos.values():
                if "eva_mult" in ef:
                    total = int(total * ef["eva_mult"])
        return total

    @property
    def atk_efectivo(self):
        base = self.stat_total("atk")
        if self.clase == "Gladiador":
            base += self.enemigos_matados
        if self.clase == "Berserker" and self.hp < self.hp_max * 0.30:
            base = int(base * 1.10)
        for ef in self.efectos.values():
            if "atk_mult" in ef:
                base = int(base * ef["atk_mult"])
        return max(1, base)

    @property
    def dfs_efectiva(self):
        base = self.stat_total("dfs")
        if self.clase == "Paladín" and self.hp < self.hp_max * 0.30:
            base = int(base * 1.20)
        for ef in self.efectos.values():
            if "def_mult" in ef:
                base = int(base * ef["def_mult"])
        return base

    def ganar_exp(self, cant):
        self.exp += cant
        subio = False
        while self.exp >= self.exp_siguiente:
            self.exp -= self.exp_siguiente
            self.subir_nivel()
            subio = True
        return subio

    def subir_nivel(self):
        self.nivel += 1
        self.hp_max += 25
        self.atk += 3
        self.dfs += 2
        self.spd += 1
        self.prec += 1
        self.hp = min(self.hp + 25, self.hp_max)
        if self.mana_max > 0:
            crec = 5 if self.clase == "Nigromante" else 8
            self.mana_max += crec
            self.mana = self.mana_max
        self.exp_siguiente = 100 + (self.nivel - 1) * 60

    def curar_hp(self, cantidad):
        antes = self.hp
        self.hp = min(self.hp + cantidad, self.hp_max)
        return self.hp - antes

    def curar_mp(self, cantidad):
        if self.mana_max <= 0:
            return 0
        antes = self.mana
        self.mana = min(self.mana + cantidad, self.mana_max)
        return self.mana - antes


# ============================================================
#  HABILIDADES
# ============================================================

class Habilidad:
    def __init__(self, nombre, targeting, cooldown, efecto, desc="", mana_cost=0):
        self.nombre = nombre
        self.targeting = targeting
        self.cooldown = cooldown
        self.cd_actual = 0
        self.efecto = efecto
        self.desc = desc
        self.mana_cost = mana_cost

    def tick(self):
        if self.cd_actual > 0:
            self.cd_actual -= 1


def ef_pugios(u, objetivos, aliados, log):
    for o in objetivos:
        if o.vivo: golpe(u, o, 0.50, log, "Pugios")

def ef_golpe_escudo(u, objetivos, aliados, log):
    golpe(u, objetivos[0], 1.0, log, "Golpe de Escudo", stun=1)

def ef_gloria_coliseo(u, objetivos, aliados, log):
    u.efectos["gloria"] = {"turnos": 3, "atk_mult": 1.20}
    log.append(Fore.YELLOW + Style.BRIGHT + f"    {u.nombre} entra en la GLORIA DEL COLISEO: +20% ATK por 3 turnos." + Style.RESET_ALL)

def ef_robar_vida(u, objetivos, aliados, log):
    golpe(u, objetivos[0], 1.0, log, "Robar Vida", lifesteal=0.5)

def ef_marchitar(u, objetivos, aliados, log):
    o = objetivos[0]
    o.efectos["marchitar"] = {"turnos": 3, "def_mult": 0.7}
    log.append(Fore.MAGENTA + Style.BRIGHT + f"    {u.nombre} MARCHITA a {o.nombre}: -30% DEF por 3 turnos." + Style.RESET_ALL)

def ef_quebrar_almas(u, objetivos, aliados, log):
    for o in objetivos:
        if o.vivo:
            dmg = golpe(u, o, 0.30, log, "Quebrar Almas")
            if dmg > 0 and o.vivo:
                o.efectos["alma_rota"] = {"turnos": 2, "atk_mult": 0.85}
    log.append(Fore.MAGENTA + Style.BRIGHT + "    Las almas se quiebran: -15% ATK a todos los enemigos por 2 turnos." + Style.RESET_ALL)

def ef_forma_oso(u, objetivos, aliados, log):
    u.efectos["forma_oso"] = {"turnos": 2, "def_mult": 1.15}
    heal = int(u.hp_max * 0.15)
    u.hp = min(u.hp + heal, u.hp_max)
    log.append(Fore.GREEN + Style.BRIGHT + f"    {u.nombre} adopta la FORMA DE OSO: +15% DEF y +{heal} HP por 2 turnos." + Style.RESET_ALL)

def ef_espinas(u, objetivos, aliados, log):
    u.efectos["espinas"] = {"turnos": 2, "reflect": 0.5}
    log.append(Fore.GREEN + Style.BRIGHT + f"    {u.nombre} eriza sus ESPINAS: refleja 50% del daño por 2 turnos." + Style.RESET_ALL)

def ef_pulso_bosque(u, objetivos, aliados, log):
    o = objetivos[0]
    heal = int(o.hp_max * 0.15)
    o.hp = min(o.hp + heal, o.hp_max)
    log.append(Fore.GREEN + Style.BRIGHT + f"    {u.nombre} canaliza el PULSO DEL BOSQUE sobre {o.nombre}: +{heal} HP ({o.hp}/{o.hp_max})." + Style.RESET_ALL)

def ef_golpe_sacro(u, objetivos, aliados, log):
    o = objetivos[0]
    stun_val = 1 if o.no_muerto else 0
    golpe(u, o, 1.0, log, "Golpe Sacro", stun=stun_val, bonus_undead=2.0)

def ef_escudo_divino(u, objetivos, aliados, log):
    u.efectos["escudo_divino"] = {"turnos": 1, "def_mult": 1.40}
    log.append(Fore.WHITE + Style.BRIGHT + f"    {u.nombre} se blinda con el ESCUDO DIVINO: +40% DEF por 1 turno." + Style.RESET_ALL)

def ef_balsamo(u, objetivos, aliados, log):
    heal = int(u.hp_max * 0.10)
    u.hp = min(u.hp + heal, u.hp_max)
    removed = None
    for key in list(u.efectos.keys()):
        ef = u.efectos[key]
        if ("atk_mult" in ef and ef["atk_mult"] < 1) or ("def_mult" in ef and ef["def_mult"] < 1):
            removed = key; del u.efectos[key]; break
    u.stun = 0; u.quemadura = 0; u.veneno = 0
    extra = f" y limpia {removed}" if removed else ""
    log.append(Fore.WHITE + Style.BRIGHT + f"    {u.nombre} usa BÁLSAMO: +{heal} HP{extra}." + Style.RESET_ALL)

def ef_frenesi(u, objetivos, aliados, log):
    o = objetivos[0]
    for _ in range(2):
        if o.vivo: golpe(u, o, 0.8, log, "Frenesí")

def ef_parte_armaduras(u, objetivos, aliados, log):
    golpe(u, objetivos[0], 1.5, log, "Parte Armaduras", ignora_def_pct=0.5)

def ef_grito_guerra(u, objetivos, aliados, log):
    u.efectos["grito"] = {"turnos": 3, "atk_mult": 1.20}
    log.append(Fore.RED + Style.BRIGHT + f"    {u.nombre} lanza GRITO DE GUERRA: +20% ATK por 3 turnos." + Style.RESET_ALL)

def ef_sanar_heridas(u, objetivos, aliados, log):
    total = 0
    for a in aliados:
        if a.vivo:
            h = int(a.hp_max * 0.15)
            a.hp = min(a.hp + h, a.hp_max)
            total += h
    log.append(Fore.CYAN + Style.BRIGHT + f"    {u.nombre} reza SANAR HERIDAS: el grupo recupera {total} HP." + Style.RESET_ALL)

def ef_fuego_sacro(u, objetivos, aliados, log):
    golpe(u, objetivos[0], 1.0, log, "Fuego Sacro", bonus_undead=2.0)

def ef_barrera(u, objetivos, aliados, log):
    for a in aliados:
        if a.vivo:
            a.efectos["barrera"] = {
                "turnos": 3,
                "def_mult": 1.25,
                "eva_mult": 1.25,
            }
    log.append(Fore.CYAN + Style.BRIGHT + f"    {u.nombre} alza una BARRERA sobre el grupo: +25% DEF y +25% EVA por 3 turnos." + Style.RESET_ALL)


HABILIDADES_POR_CLASE = {
    "Gladiador": [
        ("Pugios",             "aoe_enemy", 1, ef_pugios,          "0.50x ATK a todos",             0),
        ("Golpe de Escudo",    "enemy",     2, ef_golpe_escudo,   "Daño + aturde 1 turno",         0),
        ("Gloria del Coliseo", "self",      2, ef_gloria_coliseo, "+20% ATK por 3 turnos",         0),
    ],
    "Nigromante": [
        ("Robar Vida",    "enemy",     0, ef_robar_vida,    "Daño + 50% robo de vida",       20),
        ("Marchitar",     "enemy",     0, ef_marchitar,     "-30% DEF por 3 turnos",         20),
        ("Quebrar Almas", "aoe_enemy", 2, ef_quebrar_almas, "0.30x ATK + -15% ATK 2 turnos", 30),
    ],
    "Druida": [
        ("Forma de Oso",     "self", 2, ef_forma_oso,     "+15% DEF y +15% HP por 2 turnos",   0),
        ("Espinas",          "self", 1, ef_espinas,       "Refleja 50% del daño por 2 turnos", 0),
        ("Pulso del Bosque", "ally", 2, ef_pulso_bosque,  "Cura 15% HP a un aliado",           0),
    ],
    "Paladín": [
        ("Golpe Sacro",   "enemy", 2, ef_golpe_sacro,   "×2 daño y stun vs no-muertos", 0),
        ("Escudo Divino", "self",  2, ef_escudo_divino, "+40% DEF por 1 turno",         0),
        ("Bálsamo",       "self",  2, ef_balsamo,       "Cura 10% y limpia 1 debuff",   0),
    ],
    "Berserker": [
        ("Frenesí",         "enemy", 2, ef_frenesi,         "2 golpes a un enemigo",       0),
        ("Parte Armaduras", "enemy", 2, ef_parte_armaduras, "Ignora 50% DEF del objetivo", 0),
        ("Grito de Guerra", "self",  2, ef_grito_guerra,    "+20% ATK por 3 turnos",       0),
    ],
    "Mago Blanco": [
        ("Sanar Heridas", "aoe_ally", 0, ef_sanar_heridas, "Cura 15% HP a todo el grupo",   15),
        ("Fuego Sacro",   "enemy",    0, ef_fuego_sacro,   "×2 daño vs no-muertos",         30),
        ("Barrera",       "aoe_ally", 0, ef_barrera,       "+25% DEF y +25% EVA a todos por 3 turnos", 20),
    ],
}


def asignar_habilidades(p):
    p.habilidades = [
        Habilidad(n, t, cd, ef, d, m)
        for n, t, cd, ef, d, m in HABILIDADES_POR_CLASE.get(p.clase, [])
    ]


# ============================================================
#  EQUIPAMIENTO
# ============================================================

EQUIPOS = {
    "Gladius":             {"tipo": "arma",     "tier": 1, "bonus": {"atk": 2},                        "clases": ["Gladiador"]},
    "Peto de Cuero":       {"tipo": "armadura", "tier": 1, "bonus": {"dfs": 2},                        "clases": ["Gladiador"]},
    "Rutius":              {"tipo": "amuleto",  "tier": 1, "bonus": {"atk": 1},                        "clases": ["Gladiador"]},
    "Tridente de Arena":   {"tipo": "arma",     "tier": 2, "bonus": {"atk": 3, "prec": 1},             "clases": ["Gladiador"]},
    "Manica":              {"tipo": "armadura", "tier": 2, "bonus": {"dfs": 3, "spd": 1},              "clases": ["Gladiador"]},
    "Medallón del Campeón":{"tipo": "amuleto",  "tier": 2, "bonus": {"atk": 2, "spd": 1},              "clases": ["Gladiador"]},
    "Gladius del Campeón": {"tipo": "arma",     "tier": 3, "bonus": {"atk": 5, "prec": 2, "spd": 1},   "clases": ["Gladiador"]},
    "Lorica":              {"tipo": "armadura", "tier": 3, "bonus": {"dfs": 5, "eva": 2},              "clases": ["Gladiador"]},
    "Corona de Laureles":  {"tipo": "amuleto",  "tier": 3, "bonus": {"atk": 3, "dfs": 2, "prec": 2},   "clases": ["Gladiador"]},
    "Espada Larga":        {"tipo": "arma",     "tier": 1, "bonus": {"atk": 2},                        "clases": ["Paladín"]},
    "Cota de Malla":       {"tipo": "armadura", "tier": 1, "bonus": {"dfs": 2},                        "clases": ["Paladín"]},
    "Cruz de Plata":       {"tipo": "amuleto",  "tier": 1, "bonus": {"dfs": 1},                        "clases": ["Paladín"]},
    "Maza de Guerra":      {"tipo": "arma",     "tier": 2, "bonus": {"atk": 3, "prec": 1},             "clases": ["Paladín"]},
    "Malla de Placas":     {"tipo": "armadura", "tier": 2, "bonus": {"dfs": 4, "spd": 1},              "clases": ["Paladín"]},
    "Reliquia":            {"tipo": "amuleto",  "tier": 2, "bonus": {"prec": 2, "dfs": 1},             "clases": ["Paladín"]},
    "Espada Divina":       {"tipo": "arma",     "tier": 3, "bonus": {"atk": 4, "prec": 3, "dfs": 1},   "clases": ["Paladín"]},
    "Armadura Sagrada":    {"tipo": "armadura", "tier": 3, "bonus": {"dfs": 6, "spd": 1},              "clases": ["Paladín"]},
    "Gracia Divina":       {"tipo": "amuleto",  "tier": 3, "bonus": {"atk": 2, "dfs": 4, "prec": 2},   "clases": ["Paladín"]},
    "Hacha de Leñador":    {"tipo": "arma",     "tier": 1, "bonus": {"atk": 2},                        "clases": ["Berserker"]},
    "Pieles":              {"tipo": "armadura", "tier": 1, "bonus": {"dfs": 2},                        "clases": ["Berserker"]},
    "Colmillo de Lobo":    {"tipo": "amuleto",  "tier": 1, "bonus": {"atk": 1},                        "clases": ["Berserker"]},
    "Hacha de Guerra":     {"tipo": "arma",     "tier": 2, "bonus": {"atk": 4},                        "clases": ["Berserker"]},
    "Piel de Oso":         {"tipo": "armadura", "tier": 2, "bonus": {"dfs": 3, "eva": 2},              "clases": ["Berserker"]},
    "Runas de Fuerza":     {"tipo": "amuleto",  "tier": 2, "bonus": {"atk": 2, "spd": 1},              "clases": ["Berserker"]},
    "Hacha de los Dioses": {"tipo": "arma",     "tier": 3, "bonus": {"atk": 6, "spd": 2},              "clases": ["Berserker"]},
    "Piel de Oso con Cota de Hierro": {"tipo": "armadura", "tier": 3, "bonus": {"dfs": 4, "eva": 2, "spd": 2}, "clases": ["Berserker"]},
    "Cuervo de Odín":      {"tipo": "amuleto",  "tier": 3, "bonus": {"atk": 3, "spd": 3, "eva": 1},   "clases": ["Berserker"]},
    "Bastón de Madera":    {"tipo": "arma",     "tier": 1, "bonus": {"atk": 1, "prec": 1},             "clases": ["Druida", "Nigromante", "Mago Blanco"]},
    "Túnica de Lana":      {"tipo": "armadura", "tier": 1, "bonus": {"dfs": 1, "prec": 1},             "clases": ["Druida", "Nigromante", "Mago Blanco"]},
    "Amuleto Mágico":      {"tipo": "amuleto",  "tier": 1, "bonus": {"prec": 1},                       "clases": ["Druida", "Nigromante", "Mago Blanco"]},
    "Bastón de Hueso":     {"tipo": "arma",     "tier": 2, "bonus": {"atk": 2, "prec": 2},             "clases": ["Nigromante"]},
    "Túnica de Seda Negra":{"tipo": "armadura", "tier": 2, "bonus": {"dfs": 2, "prec": 1},             "clases": ["Nigromante"]},
    "Medallón Oscuro":     {"tipo": "amuleto",  "tier": 2, "bonus": {"prec": 2},                       "clases": ["Nigromante"]},
    "Cetro de Almas":      {"tipo": "arma",     "tier": 3, "bonus": {"atk": 4, "prec": 3, "spd": 1},   "clases": ["Nigromante"]},
    "Manto de Sombras":    {"tipo": "armadura", "tier": 3, "bonus": {"dfs": 4, "eva": 3},              "clases": ["Nigromante"]},
    "Talismán de Muerte":  {"tipo": "amuleto",  "tier": 3, "bonus": {"atk": 2, "prec": 3, "eva": 1},   "clases": ["Nigromante"]},
    "Bastón de Roble":     {"tipo": "arma",     "tier": 2, "bonus": {"atk": 1, "prec": 2},             "clases": ["Druida"]},
    "Manto de Espinas":    {"tipo": "armadura", "tier": 2, "bonus": {"dfs": 3},                        "clases": ["Druida"]},
    "Tótem del Bosque":    {"tipo": "amuleto",  "tier": 2, "bonus": {"dfs": 2, "prec": 1},             "clases": ["Druida"]},
    "Báculo del Bosque":   {"tipo": "arma",     "tier": 3, "bonus": {"atk": 3, "dfs": 3, "prec": 2},   "clases": ["Druida"]},
    "Manto del Guardián":  {"tipo": "armadura", "tier": 3, "bonus": {"dfs": 6, "eva": 2},              "clases": ["Druida"]},
    "Corazón del Roble":   {"tipo": "amuleto",  "tier": 3, "bonus": {"dfs": 4, "prec": 3, "eva": 1},   "clases": ["Druida"]},
    "Bastón Arcano":       {"tipo": "arma",     "tier": 2, "bonus": {"atk": 2, "prec": 2},             "clases": ["Mago Blanco"]},
    "Túnica Arcana":       {"tipo": "armadura", "tier": 2, "bonus": {"dfs": 2, "prec": 1},             "clases": ["Mago Blanco"]},
    "Medallón de Luz":     {"tipo": "amuleto",  "tier": 2, "bonus": {"prec": 2},                       "clases": ["Mago Blanco"]},
    "Cetro de Luz":        {"tipo": "arma",     "tier": 3, "bonus": {"atk": 2, "prec": 4, "dfs": 1},   "clases": ["Mago Blanco"]},
    "Manto de Arcángel":   {"tipo": "armadura", "tier": 3, "bonus": {"dfs": 4, "prec": 3},             "clases": ["Mago Blanco"]},
    "Anillo Sagrado":      {"tipo": "amuleto",  "tier": 3, "bonus": {"dfs": 2, "prec": 4},             "clases": ["Mago Blanco"]},
}

EQUIPO_INICIAL = {
    "Gladiador":   {"arma": "Gladius",          "armadura": "Peto de Cuero", "amuleto": "Rutius"},
    "Paladín":     {"arma": "Espada Larga",     "armadura": "Cota de Malla", "amuleto": "Cruz de Plata"},
    "Berserker":   {"arma": "Hacha de Leñador", "armadura": "Pieles",        "amuleto": "Colmillo de Lobo"},
    "Nigromante":  {"arma": "Bastón de Madera", "armadura": "Túnica de Lana","amuleto": "Amuleto Mágico"},
    "Druida":      {"arma": "Bastón de Madera", "armadura": "Túnica de Lana","amuleto": "Amuleto Mágico"},
    "Mago Blanco": {"arma": "Bastón de Madera", "armadura": "Túnica de Lana","amuleto": "Amuleto Mágico"},
}

def item_compatible(item_name, clase):
    item = EQUIPOS.get(item_name)
    if not item: return False
    clases = item.get("clases")
    return True if clases is None else clase in clases

def roll_tier(zona):
    if zona <= 12: return random.choices([1, 2], weights=[85, 15])[0]
    if zona <= 22: return random.choices([1, 2, 3], weights=[40, 50, 10])[0]
    return random.choices([2, 3], weights=[60, 40])[0]

def roll_item(zona, heroes):
    tier = roll_tier(zona)
    clases_vivas = {h.clase for h in heroes if h.vivo}
    candidatos = [
        n for n, d in EQUIPOS.items()
        if d["tier"] == tier and set(d["clases"]) & clases_vivas
    ]
    return random.choice(candidatos) if candidatos else None


# ============================================================
#  CATÁLOGOS DE ENEMIGOS
# ============================================================

BUFF_ENEMIGO = 2.00

CATALOGO = {
    "Trasgo Infernal":     dict(hp=44,  atk=8,  dfs=3,  spd=6,  prec=9,  eva=4, exp=22),
    "Cerbero":             dict(hp=63,  atk=10, dfs=4,  spd=8,  prec=11, eva=6, exp=32),
    "Osario":              dict(hp=75,  atk=14, dfs=5,  spd=5,  prec=10, eva=4, exp=48),
    "Necrófago":           dict(hp=75,  atk=14, dfs=4,  spd=3,  prec=9,  eva=3, exp=48, aplica_veneno=0.25),
    "Orco de Guerra":      dict(hp=113, atk=19, dfs=8,  spd=5,  prec=12, eva=3, exp=72),
    "Viuda Negra":         dict(hp=100, atk=18, dfs=6,  spd=9,  prec=13, eva=8, exp=62, aplica_veneno=0.25),
    "Cobra":               dict(hp=119, atk=21, dfs=6,  spd=7,  prec=13, eva=7, exp=88, aplica_veneno=0.20),
    "Troll de 3 Cabezas":  dict(hp=163, atk=25, dfs=10, spd=4,  prec=11, eva=2, exp=105),
    "Vampiro Maestro":     dict(hp=163, atk=28, dfs=8,  spd=9,  prec=13, eva=7, exp=130, lifesteal_pct=0.30),
    "Alacran Titán":       dict(hp=144, atk=26, dfs=9,  spd=7,  prec=12, eva=4, exp=115, aplica_veneno=0.30),
    "Ojo del Abismo":      dict(hp=188, atk=30, dfs=11, spd=3,  prec=10, eva=2, exp=145),
    "Tejedor de Almas":    dict(hp=150, atk=31, dfs=8,  spd=8,  prec=14, eva=7, exp=135, aplica_stun=0.15),
    "Dragón de la Muerte": dict(hp=238, atk=38, dfs=13, spd=7,  prec=15, eva=5, exp=200, aplica_quemadura=0.25),
    "Espectro":            dict(hp=63,  atk=15, dfs=4,  spd=10, prec=13, eva=11, exp=55),
    "Gárgola":             dict(hp=163, atk=18, dfs=15, spd=3,  prec=9,  eva=2, exp=100),
    "Sabueso Ígneo":       dict(hp=88,  atk=19, dfs=5,  spd=9,  prec=11, eva=7, exp=65, aplica_quemadura=0.30),
    "Banshee":             dict(hp=94,  atk=20, dfs=5,  spd=7,  prec=14, eva=6, exp=90, aplica_stun=0.20),
    "Golem de Magma":      dict(hp=225, atk=23, dfs=18, spd=2,  prec=8,  eva=1, exp=150),
    "Devorador de Almas":  dict(hp=131, atk=25, dfs=6,  spd=8,  prec=12, eva=5, exp=130, lifesteal_pct=0.25),
    "Basilisco":           dict(hp=113, atk=18, dfs=6,  spd=10, prec=12, eva=9, exp=95, aplica_veneno=0.35),
    "Caballero Caído":     dict(hp=188, atk=24, dfs=14, spd=5,  prec=11, eva=3, exp=145),
    "Elemental de Ceniza": dict(hp=125, atk=23, dfs=8,  spd=8,  prec=13, eva=8, exp=125, aplica_quemadura=0.25),
    "Ogro de Guerra":      dict(hp=200, atk=28, dfs=8,  spd=4,  prec=10, eva=2, exp=155),
    "Vidente Oscuro":      dict(hp=100, atk=26, dfs=4,  spd=9,  prec=15, eva=7, exp=135, aplica_stun=0.15),
    "Titán de Ceniza":     dict(hp=325, atk=33, dfs=16, spd=4,  prec=11, eva=2, exp=220, aplica_quemadura=0.30),
}

UNDEAD = {"Osario", "Necrófago", "Vampiro Maestro", "Tejedor de Almas",
          "Espectro", "Devorador de Almas", "Caballero Caído"}

JEFES = {
    "Ashkar":    dict(hp=688,  atk=28, dfs=13, spd=9,  prec=15, eva=8,  exp=450,  aplica_quemadura=0.25),
    "Sorgul":    dict(hp=1125, atk=38, dfs=15, spd=13, prec=17, eva=18, exp=900,  aplica_veneno=0.35),
    "Vorthan":   dict(hp=1750, atk=50, dfs=23, spd=7,  prec=16, eva=6,  exp=1400, lifesteal_pct=0.20),
    "Malzareth": dict(hp=3750, atk=65, dfs=25, spd=11, prec=18, eva=10, exp=3200, aplica_quemadura=0.30),
}

ZONAS_ENEMIGOS = {
    1:  ["Trasgo Infernal", "Cerbero"], 2:  ["Trasgo Infernal", "Cerbero", "Osario"],
    3:  ["Cerbero", "Osario", "Necrófago"], 4:  ["Osario", "Necrófago", "Espectro"],
    5:  ["Necrófago", "Espectro", "Orco de Guerra"], 6:  ["Orco de Guerra", "Viuda Negra", "Sabueso Ígneo"],
    7:  ["Viuda Negra", "Sabueso Ígneo", "Cobra"], 8:  ["Cobra", "Troll de 3 Cabezas", "Gárgola"],
    9:  ["Troll de 3 Cabezas", "Gárgola", "Caballero Caído"], 10: ["Caballero Caído", "Ogro de Guerra", "Banshee"],
    11: ["Ogro de Guerra", "Banshee", "Elemental de Ceniza"], 12: ["Caballero Caído", "Ogro de Guerra", "Elemental de Ceniza"],
    13: ["Vampiro Maestro", "Devorador de Almas", "Basilisco"], 14: ["Devorador de Almas", "Basilisco", "Alacran Titán"],
    15: ["Alacran Titán", "Ojo del Abismo", "Vidente Oscuro"], 16: ["Ojo del Abismo", "Vidente Oscuro", "Tejedor de Almas"],
    17: ["Tejedor de Almas", "Dragón de la Muerte", "Golem de Magma"], 18: ["Dragón de la Muerte", "Golem de Magma", "Devorador de Almas"],
    19: ["Dragón de la Muerte", "Caballero Caído", "Vidente Oscuro"], 20: ["Dragón de la Muerte", "Tejedor de Almas", "Elemental de Ceniza"],
    21: ["Dragón de la Muerte", "Golem de Magma", "Devorador de Almas"], 22: ["Tejedor de Almas", "Vidente Oscuro", "Espectro"],
    23: ["Dragón de la Muerte", "Caballero Caído", "Ogro de Guerra"], 24: ["Dragón de la Muerte", "Titán de Ceniza", "Devorador de Almas"],
    25: ["Titán de Ceniza", "Golem de Magma", "Elemental de Ceniza"], 26: ["Titán de Ceniza", "Dragón de la Muerte", "Vidente Oscuro"],
    27: ["Titán de Ceniza", "Dragón de la Muerte", "Caballero Caído"], 28: ["Titán de Ceniza", "Golem de Magma", "Devorador de Almas"],
    29: ["Titán de Ceniza", "Dragón de la Muerte", "Elemental de Ceniza"], 30: ["Titán de Ceniza", "Dragón de la Muerte", "Banshee"],
    31: ["Titán de Ceniza", "Dragón de la Muerte", "Golem de Magma"], 32: ["Titán de Ceniza", "Dragón de la Muerte", "Devorador de Almas"],
    33: ["Titán de Ceniza", "Dragón de la Muerte", "Elemental de Ceniza"],
}

ZONAS_JEFE = {12: "Ashkar", 22: "Sorgul", 31: "Vorthan", 33: "Malzareth"}

DIALOGOS = {
    1:  "Las puertas de Lumen crujen al abrirse. El viento arrastra ceniza gris por las calles. Nadie te recibe.",
    2:  "El mercado central. Los puestos están cubiertos de polvo y las mercancías se han podrido en sus cestas.",
    3:  "El barrio de los artesanos. Los martillos cuelgan quietos. En las paredes, marcas de garras recientes.",
    4:  "Las cloacas desbordan agua negra. Algo se arrastra bajo las piedras y no emite sonido alguno.",
    5:  "La muralla exterior. Desde aquí se ve la grieta que parte la tierra hacia el inframundo.",
    6:  "Un templo abandonado a la Joya del Alba. El altar está vacío, cubierto de ceniza y de ofrendas sin nombre.",
    7:  "El río que cruzaba la ciudad se ha secado. Solo queda barro oscuro y restos de barcas varadas.",
    8:  "Los jardines colgantes del palacio. Las plantas se han convertido en espinas negras que gotean.",
    9:  "El archivo real. Los pergaminos están escritos en una lengua que no es humana.",
    10: "El observatorio real. El cielo está tan negro que no se ven las estrellas.",
    11: "Las escaleras al trono. Cada escalón está cubierto de una ceniza que pesa como plomo.",
    12: "El Palacio Real. En el trono, envuelto en ceniza, una figura con corona calcinada... ASHKAR, el Jinete de Ceniza.",
    13: "La grieta desciende en espiral. Las paredes están talladas con símbolos que no reconocés.",
    14: "Una caverna de raíces petrificadas. Gotas de hollín caen del techo y forman pequeños charcos negros.",
    15: "Un desfiladero de obsidiana. El viento aúlla como un animal herido y trae susurros en lenguas muertas.",
    16: "Una cámara de ecos. Cada paso tuyo retumba tres veces, como si te siguieran.",
    17: "Un puente sobre un abismo de humo. Al fondo, una fortaleza arde en llamas que no emiten calor.",
    18: "El primer círculo del inframundo. El aire pesa, la luz no existe, y las almas susurran tu nombre.",
    19: "Un río de ceniza líquida. Las sombras de los condenados se arrastran por sus orillas.",
    20: "Un bosque de estatuas de sal. Cada una tiene el rostro de alguien que conociste.",
    21: "La puerta de los susurros. Las voces te llaman por tu nombre, pero no son las de tus compañeros.",
    22: "Una llanura de niebla eterna. Entre la bruma, un jinete sin rostro alza su espada... SORGUL, el Jinete de Niebla.",
    23: "Las fauces de la Ciudadela Oscura. Cada paso resuena como un tambor funerario.",
    24: "Una armería abandonada. Las armas flotan en el aire, apuntando hacia ti.",
    25: "Un río de obsidiana líquida. El reflejo no es tu rostro: es alguien que sonríe.",
    26: "La cámara de los trofeos. Cabezas de héroes antiguos cuelgan de las paredes.",
    27: "Un laberinto de espejos negros. En cada uno, un Malzareth distinto te observa.",
    28: "La sala de los juramentos. Los heraldos cayeron aquí hace mil años. Sus cadenas aún humean.",
    29: "El puente de hueso. Los barrotes están hechos de vértebras de titanes.",
    30: "Las puertas de la Ciudadela Oscura. El silencio es absoluto. Al otro lado, algo te espera desde hace siglos.",
    31: "Una cámara helada. Del techo cuelgan estalactitas de vidrio negro. En el centro, una figura inmóvil... VORTHAN, el Jinete de Obsidiana.",
    32: "Las escaleras al trono. La Joya del Alba late al final del camino, viva y prisionera.",
    33: "El trono de Malzareth. La Joya del Alba late prisionera en su pecho. El Ocaso Eterno abre los ojos.",
}

ACTOS = {
    "Acto I — La Capital Marchita":    (1, 12),
    "Acto II — El Descenso":           (13, 22),
    "Acto III — La Ciudadela Oscura":  (23, 31),
    "Acto IV — El Trono":              (32, 33),
}

def titulo_acto(zona):
    for nombre, (ini, fin) in ACTOS.items():
        if ini <= zona <= fin:
            return nombre
    return ""

VICTORIA_JEFE = {
    "Ashkar":   "Ashkar cae de rodillas. Su corona de ceniza se deshace y suelta un suspiro que suena a alivio. La Joya aún no está aquí — hay que seguir bajando.",
    "Sorgul":   "Sorgul se disuelve en niebla. Antes de desaparecer, susurra: \"La Ciudadela... ya te espera... Malzareth lo sabe todo...\"",
    "Vorthan":  "Vorthan se rompe como el vidrio que lo rodea. La cámara helada se derrite y deja al descubierto las puertas del trono.",
    "Malzareth":"Malzareth grita. La Joya del Alba se desprende de su pecho y vuela hacia tus manos. La Ciudadela Oscura se derrumba mientras la luz regresa a Lumen.",
}

DERROTAS_JEFES = {
    "Ashkar":   "Ashkar ríe mientras la ceniza cubre los cuerpos del grupo. El Jinete se alza, invicto, y la Joya sigue perdiéndose.",
    "Sorgul":   "La niebla os consume. Sorgul ni siquiera se molesta en mirar cómo caen. La llanura vuelve a su silencio eterno.",
    "Vorthan":  "El frío de Vorthan os congela. La Ciudadela Oscura sigue esperando. La Joya sigue perdida.",
    "Malzareth":"Malzareth absorbe la última luz del grupo. 'Al fin', susurra, 'el Ocaso es completo'.",
}


# ============================================================
#  NARRATIVA EXPANDIDA
# ============================================================

# Banters: (hablante_a, linea_a, hablante_b, linea_b)
BANTERS = {
    1: [
        ("Máximo", "Esta ciudad huele a muerte. Y no de la que traés vos, nigromante.", "Lázaro", "La muerte no tiene olor, gladiador. La descomposición sí. No confundas."),
    ],
    2: [
        ("Cid", "El altar de la Joya está vacío. ¿Qué clase de poder puede profanar algo así?", "Beorn", "El mismo que nos espera abajo. Prepárate, mago."),
    ],
    3: [
        ("Beowulf", "Los artesanos dejaron sus herramientas. Como si hubieran huido de repente.", "Alastor", "O como si algo los hubiera arrastrado antes de que pudieran gritar."),
    ],
    4: [
        ("Máximo", "Las cloacas están peor que las arenas de Lumen. ¿Quién vive en este hedor?", "Beorn", "Los que ya no respiran. Y no les importa el olor."),
    ],
    5: [
        ("Cid", "La grieta en la tierra es más profunda de lo que imaginé. Siento que mi magia se apaga.", "Lázaro", "Es el inframundo llamándonos. No te acostumbres a su voz."),
    ],
    6: [
        ("Alastor", "Este templo fue sagrado. Ahora las paredes supuran oscuridad.", "Beowulf", "Toda fe se pudre eventualmente. Solo el acero es honesto."),
    ],
    7: [
        ("Beorn", "El río está seco. La tierra grita de sed.", "Máximo", "No grita. Llora. Y nosotros seguimos adelante."),
    ],
    8: [
        ("Cid", "Los jardines colgantes... mi madre me traía aquí de niño. Ya no queda nada.", "Beorn", "Queda el recuerdo. Y el recuerdo es la única semilla que no muere."),
    ],
    9: [
        ("Lázaro", "Estos pergaminos están escritos en una lengua que no es humana.", "Alastor", "Entonces no son pergaminos. Son trampas."),
    ],
    10: [
        ("Beowulf", "El cielo está tan negro que no veo las estrellas.", "Cid", "No hay cielo. Solo el techo de la Ciudadela. Y más abajo, Malzareth."),
    ],
    11: [
        ("Máximo", "Cada escalón pesa como plomo. ¿Cuánto falta?", "Lázaro", "Lo suficiente para que te arrepientas de haber preguntado."),
    ],
    12: [
        ("Alastor", "Es Ashkar. El Jinete de Ceniza. Lo vi en los archivos.", "Beowulf", "Entonces sabés lo que hace. No dejes que te toque."),
    ],
    13: [
        ("Cid", "La espiral no tiene fin. Siento que descendemos hacia algo que nos está esperando.", "Beorn", "Todo lo que desciende encuentra su fondo. Tarde o temprano."),
    ],
    14: [
        ("Lázaro", "Las raíces petrificadas gotean hollín. La tierra está muerta.", "Alastor", "No. Está enferma. Y nosotros somos la medicina."),
    ],
    15: [
        ("Beowulf", "El viento aúlla como un animal herido. ¿Quién vive en este desfiladero?", "Máximo", "Nadie. Solo el eco de los que ya murieron."),
    ],
    16: [
        ("Cid", "Cada paso nuestro retumba tres veces. ¿Sientes lo mismo?", "Lázaro", "Sí. Alguien nos imita. Y no es humano."),
    ],
    17: [
        ("Beorn", "El puente sobre el humo. La fortaleza arde en llamas que no queman.", "Alastor", "Las llamas del inframundo no son fuego. Son el alma de los condenados."),
    ],
    18: [
        ("Máximo", "El primer círculo del inframundo. El aire pesa. No puedo respirar.", "Cid", "No estás respirando aire. Estás respirando almas. Y te están ahogando."),
    ],
    19: [
        ("Beowulf", "Las sombras se arrastran por las orillas del río de ceniza. ¿Las ves?", "Lázaro", "Las veo. Y me reconocen. No preguntes más."),
    ],
    20: [
        ("Alastor", "Un bosque de estatuas de sal. Cada una tiene el rostro de alguien que conociste.", "Beorn", "No son estatuas. Son recuerdos. Y si los tocás, te convertís en uno de ellos."),
    ],
    21: [
        ("Cid", "La puerta de los susurros. Las voces te llaman por tu nombre.", "Máximo", "No es mi nombre. Es el de mi padre. No quiero escuchar más."),
    ],
    22: [
        ("Beowulf", "Es Sorgul. El Jinete de Niebla. ¿Ves su espada?", "Alastor", "No tiene espada. Lo que sostiene es una promesa de muerte. No te acerques."),
    ],
    23: [
        ("Lázaro", "Las fauces de la Ciudadela Oscura. Cada paso es un tambor funerario.", "Beorn", "No es un tambor. Es el corazón de Malzareth. Y nos está oyendo."),
    ],
    24: [
        ("Máximo", "Las armas flotan en el aire. Apuntan hacia nosotros.", "Cid", "No flotan. Nos apuntan. Es una trampa de Malzareth. No las toques."),
    ],
    25: [
        ("Beowulf", "El reflejo en el río de obsidiana no es mi rostro. Es alguien que sonríe.", "Lázaro", "Esa sonrisa es la mía. Hace mucho tiempo. No te acostumbres."),
    ],
    26: [
        ("Alastor", "Cabezas de héroes antiguos cuelgan de las paredes.", "Beorn", "Cada una fue uno de nosotros. Y todas cayeron. No somos los primeros."),
    ],
    27: [
        ("Cid", "Un laberinto de espejos negros. En cada uno, un Malzareth distinto me observa.", "Máximo", "Entonces no es un laberinto. Es su trono. Y ya nos está invitando a entrar."),
    ],
    28: [
        ("Beowulf", "Los heraldos cayeron aquí hace mil años. Sus cadenas aún humean.", "Alastor", "No humean por el calor. Huma por la traición. Y todos los que vinieron después lo pagaron."),
    ],
    29: [
        ("Lázaro", "El puente de hueso. Los barrotes están hechos de vértebras de titanes.", "Cid", "Titanes que se atrevieron a desafiar a Malzareth. Y ahora son el camino hacia él."),
    ],
    30: [
        ("Máximo", "El silencio es absoluto. Al otro lado, algo te espera desde hace siglos.", "Beorn", "No es algo. Es él. Y no ha dejado de esperar. Ni un solo día."),
    ],
    31: [
        ("Alastor", "La cámara helada. Vorthan, el Jinete de Obsidiana. Su armadura no refleja luz.", "Beowulf", "Entonces no peleamos contra un hombre. Peleamos contra el vacío. Perfecto."),
    ],
    32: [
        ("Cid", "Las escaleras al trono. La Joya del Alba late al final. Viva y prisionera.", "Lázaro", "Es lo único que nos queda. Si la perdemos, Lumen desaparece. Y nosotros con él."),
    ],
    33: [
        ("Beowulf", "Malzareth nos espera. ¿Estás listo, gladiador?", "Máximo", "No. Pero si él nos espera desde hace siglos, no lo haremos esperar más."),
    ],
}

DESCRIPCIONES_ITEMS = {
    "Gladius": "Una espada corta de la arena. Simple, pero ha visto caer a cientos.",
    "Tridente de Arena": "El arma de los campeones. Su filo tiene sed de aplausos.",
    "Gladius del Campeón": "Forjada por los mejores herreros de Lumen. Su filo no conoce el descanso.",
    "Peto de Cuero": "Cuero curtido con sangre de bestias. Ligero, pero resistente.",
    "Manica": "La armadura de los gladiadores veteranos. Protege el brazo que sostiene la vida.",
    "Lorica": "Malla de acero tejida por manos expertas. La muerte rebota en ella.",
    "Rutius": "Un amuleto de la suerte. Pero la suerte también se acaba.",
    "Medallón del Campeón": "Solo los que han ganado cien combates pueden portarlo.",
    "Corona de Laureles": "La gloria eterna de los que no volvieron a casa.",
    "Espada Larga": "Acero noble para causas nobles. La fe la sostiene.",
    "Maza de Guerra": "No es elegante. Pero aplasta la oscuridad con eficacia.",
    "Espada Divina": "Forjada con un fragmento de la Joya del Alba. Su filo no conoce la oscuridad.",
    "Cota de Malla": "Hierro entrelazado por manos piadosas. La fe la bendice.",
    "Malla de Placas": "Placas de acero grabadas con oraciones. El peso es la penitencia.",
    "Armadura Sagrada": "La armadura de los paladines que cayeron defendiendo Lumen.",
    "Cruz de Plata": "Un símbolo de fe. Pero la fe es un escudo frágil.",
    "Reliquia": "Un fragmento de un santo olvidado. Su poder es real.",
    "Gracia Divina": "La bendición de los antiguos. La luz no se apaga.",
    "Hacha de Leñador": "No es un arma de guerra. Pero se ha usado como tal.",
    "Hacha de Guerra": "Forjada para partir escudos y cráneos. Nada más.",
    "Hacha de los Dioses": "Se dice que quien la empuña escucha los gritos de la guerra antigua.",
    "Pieles": "El abrigo de los bárbaros. Huele a bestia y a libertad.",
    "Piel de Oso": "La piel de un oso que mató a diez hombres antes de caer.",
    "Piel de Oso con Cota de Hierro": "La bestia y el hombre fusionados. Ya no hay vuelta atrás.",
    "Colmillo de Lobo": "El colmillo de un lobo que aulló en la última noche.",
    "Runas de Fuerza": "Símbolos antiguos tallados en hueso. Gritan cuando los tocás.",
    "Cuervo de Odín": "El ojo de un cuervo que vio el fin del mundo. Y no parpadeó.",
    "Bastón de Madera": "Una rama de roble. Pero tiene magia dentro.",
    "Bastón de Roble": "El bastón de los druidas. La tierra lo reconoce.",
    "Báculo del Bosque": "Forjado con madera viva. Late con el pulso de la tierra.",
    "Túnica de Lana": "Tejida por manos que no conocen la guerra. Pero la guerra las encontró.",
    "Manto de Espinas": "Cada espina es un pecado. Y cada pecado tiene poder.",
    "Manto del Guardián": "La armadura de los que juraron proteger el bosque. Y lo hicieron.",
    "Amuleto Mágico": "Un cristal tallado por magos. La magia lo reconoce.",
    "Tótem del Bosque": "Un fragmento de un árbol sagrado. La vida se aferra a él.",
    "Corazón del Roble": "El corazón petrificado de un árbol que vio nacer a los dioses.",
    "Bastón de Hueso": "Tallado con el fémur de un rey. Los muertos lo reconocen.",
    "Cetro de Almas": "Las almas de los condenados susurran en su interior. No las escuches.",
    "Túnica de Seda Negra": "Tejida con hilo de araña. La oscuridad la abraza.",
    "Manto de Sombras": "Tejido con la esencia de los que no pudieron cruzar al descanso.",
    "Medallón Oscuro": "Un ojo que nunca duerme. Te observa.",
    "Talismán de Muerte": "Late débilmente. Parece que la propia muerte te estuviera vigilando.",
    "Bastón Arcano": "El bastón de los magos blancos. La luz lo reconoce.",
    "Cetro de Luz": "El bastón de los arcángeles. La luz lo reconoce.",
    "Túnica Arcana": "Tejida con luz solidificada. La oscuridad no puede tocarla.",
    "Manto de Arcángel": "La armadura de los que cayeron defendiendo el alba. La luz los recuerda.",
    "Medallón de Luz": "Un fragmento de la Joya del Alba. Brilla incluso en la oscuridad.",
    "Anillo Sagrado": "Un anillo que ha pasado de generación en generación. La fe lo sostiene.",
}

def obtener_banter(zona):
    """Devuelve un banter aleatorio para la zona, o None si no hay."""
    lista = BANTERS.get(zona)
    if not lista:
        return None
    return random.choice(lista)


# ============================================================
#  CONSTRUCCIÓN DE HÉROES Y ENEMIGOS
# ============================================================

def crear_heroes():
    datos = [
        ("Máximo",  "Gladiador",   130, 16, 8,  6,  11, 5,  0,   0),
        ("Lázaro",  "Nigromante",   95, 22, 5,  7,  12, 6,  80,  80),
        ("Beorn",   "Druida",      125, 14, 9,  5,  10, 4,  0,   0),
        ("Alastor", "Paladín",     145, 13, 12, 4,  10, 4,  0,   0),
        ("Beowulf", "Berserker",   115, 20, 5,  10, 11, 7,  0,   0),
        ("Cid",     "Mago Blanco",  90, 15, 4,  6,  12, 6,  100, 100),
    ]
    heroes = []
    for nombre, clase, hp, atk, dfs, spd, prec, eva, mana, mana_max in datos:
        h = Personaje(nombre, "heroes", hp, atk, dfs, spd, prec, eva,
                      clase=clase, mana=mana, mana_max=mana_max)
        asignar_habilidades(h)
        h.equipo = EQUIPO_INICIAL[clase].copy()
        heroes.append(h)
    return heroes


def heroes_desde_dicts(dicts, stash_guardado):
    heroes = []
    for d in dicts:
        h = Personaje(
            d["nombre"], "heroes",
            hp=d["hp_max"], atk=d["atk"], dfs=d["dfs"],
            spd=d["spd"], prec=d["prec"], eva=d["eva"],
            clase=d["clase"],
            mana=d["mana_max"], mana_max=d["mana_max"],
        )
        h.hp = d["hp"]; h.mana = d["mana"]; h.nivel = d["nivel"]; h.exp = d["exp"]
        h.exp_siguiente = 100 + (h.nivel - 1) * 60
        h.enemigos_matados = d["enemigos_matados"]
        for slot in ("arma", "armadura", "amuleto"):
            item = d.get(slot)
            h.equipo[slot] = item if item in EQUIPOS else None
        asignar_habilidades(h)
        heroes.append(h)
    stash = [it for it in stash_guardado if it in EQUIPOS]
    return heroes, stash


def crear_minion(nombre_base, num):
    d = CATALOGO[nombre_base]
    return Personaje(
        f"{nombre_base} #{num}", "enemigos",
        hp=int(d["hp"] * BUFF_ENEMIGO), atk=int(d["atk"] * BUFF_ENEMIGO), dfs=int(d["dfs"] * BUFF_ENEMIGO),
        spd=d["spd"], prec=d["prec"], eva=d["eva"], exp_reward=d["exp"],
        no_muerto=(nombre_base in UNDEAD),
        aplica_veneno=d.get("aplica_veneno", 0.0),
        aplica_quemadura=d.get("aplica_quemadura", 0.0),
        aplica_stun=d.get("aplica_stun", 0.0),
        lifesteal_pct=d.get("lifesteal_pct", 0.0),
    )


def crear_grupo_enemigo(zona, cantidad=6):
    pool = ZONAS_ENEMIGOS.get(zona, ["Trasgo Infernal"])
    return [crear_minion(random.choice(pool), i + 1) for i in range(cantidad)]


def crear_grupo_jefe(nombre_jefe, zona, minions=5):
    datos = JEFES[nombre_jefe]
    jefe = Personaje(
        nombre_jefe, "enemigos",
        hp=int(datos["hp"] * BUFF_ENEMIGO), atk=int(datos["atk"] * BUFF_ENEMIGO), dfs=int(datos["dfs"] * BUFF_ENEMIGO),
        spd=datos["spd"], prec=datos["prec"], eva=datos["eva"],
        exp_reward=datos["exp"], es_jefe=True,
        aplica_quemadura=datos.get("aplica_quemadura", 0.0),
        aplica_veneno=datos.get("aplica_veneno", 0.0),
        lifesteal_pct=datos.get("lifesteal_pct", 0.0),
    )
    pool = ZONAS_ENEMIGOS.get(zona, ["Dragón de la Muerte"])
    return [jefe] + [crear_minion(random.choice(pool), i + 1) for i in range(minions)]


# ============================================================
#  REGLAS DE COMBATE
# ============================================================

DEF_K = 50

def probabilidad_acierto(u, o):
    prec = u.stat_total("prec")
    eva = o.stat_total("eva")
    return prec / (prec + eva)


def aplicar_dano(objetivo, dano):
    if objetivo.shield > 0:
        absorbido = min(objetivo.shield, dano)
        objetivo.shield -= absorbido
        dano -= absorbido
    objetivo.hp = max(0, objetivo.hp - dano)
    if objetivo.hp < objetivo.hp_minimo_combate:
        objetivo.hp_minimo_combate = objetivo.hp
    return dano


def on_kill(usuario, log):
    usuario.kills_combate += 1
    if not getattr(usuario, "clase", None):
        return
    if usuario.clase == "Gladiador":
        usuario.enemigos_matados += 1
        log.append(Fore.YELLOW + f"    Sed de Gloria: +1 ATK acumulado (total +{usuario.enemigos_matados})." + Style.RESET_ALL)
    elif usuario.clase == "Nigromante":
        heal = usuario.curar_hp(int(usuario.hp_max * 0.10))
        mheal = usuario.curar_mp(int(usuario.mana_max * 0.10))
        log.append(Fore.MAGENTA + f"    Cosecha de Almas: +{heal} HP y +{mheal} MP (10% de sus máximos)." + Style.RESET_ALL)


def golpe(usuario, objetivo, mult, log, nombre_hab=None,
          stun=0, dot=0, lifesteal=0.0, bonus_undead=1.0, ignora_def_pct=0.0):
    if not objetivo.vivo:
        return 0
    if random.random() > probabilidad_acierto(usuario, objetivo):
        etiqueta = nombre_hab if nombre_hab else "ataca"
        log.append(Fore.YELLOW + f"    {usuario.nombre} [{etiqueta}] → {objetivo.nombre}: ¡esquiva!" + Style.RESET_ALL)
        return 0
    atk = usuario.atk_efectivo
    bruto = int(random.randint(atk - 3, atk + 3) * mult)
    dfs = objetivo.dfs_efectiva * (1 - ignora_def_pct)
    reduccion = dfs / (dfs + DEF_K)
    dano = max(1, int(bruto * (1 - reduccion)))
    extra = ""
    if bonus_undead > 1 and objetivo.no_muerto:
        dano = int(dano * bonus_undead)
        extra = Fore.YELLOW + f" (×{bonus_undead} vs no-muerto)" + Style.RESET_ALL
    dano_hp = aplicar_dano(objetivo, dano)
    usuario.dano_hecho_combate += dano_hp
    objetivo.dano_recibido_combate += dano_hp
    caido = Fore.RED + Style.BRIGHT + " ¡CAÍDO!" + Style.RESET_ALL if not objetivo.vivo else f" ({objetivo.hp}/{objetivo.hp_max})"
    etiqueta = f"[{nombre_hab}] " if nombre_hab else ""
    log.append(Fore.GREEN + f"    {usuario.nombre} {etiqueta}→ {objetivo.nombre}: " + color_dano(dano_hp) + Fore.GREEN + f" daño{extra}{caido}" + Style.RESET_ALL)
    if stun > 0 and objetivo.vivo:
        objetivo.stun = max(objetivo.stun, stun)
        log.append(Fore.CYAN + f"    ¡{objetivo.nombre} aturdido {stun} turno(s)!" + Style.RESET_ALL)
    if dot > 0 and objetivo.vivo:
        objetivo.quemadura = max(objetivo.quemadura, dot)
    if lifesteal > 0 and dano_hp > 0:
        heal = int(dano_hp * lifesteal)
        usuario.hp = min(usuario.hp + heal, usuario.hp_max)
        log.append(Fore.MAGENTA + f"    {usuario.nombre} drena {heal} HP." + Style.RESET_ALL)
    if usuario.aplica_veneno > 0 and objetivo.vivo and random.random() < usuario.aplica_veneno:
        objetivo.veneno = max(objetivo.veneno, 3)
        log.append(Fore.GREEN + f"    ¡{objetivo.nombre} envenenado 3 turnos!" + Style.RESET_ALL)
    if usuario.aplica_quemadura > 0 and objetivo.vivo and random.random() < usuario.aplica_quemadura:
        objetivo.quemadura = max(objetivo.quemadura, 3)
        log.append(Fore.RED + f"    ¡{objetivo.nombre} en llamas 3 turnos!" + Style.RESET_ALL)
    if usuario.aplica_stun > 0 and objetivo.vivo and random.random() < usuario.aplica_stun:
        objetivo.stun = max(objetivo.stun, 1)
        log.append(Fore.CYAN + f"    ¡{objetivo.nombre} aturdido por un turno!" + Style.RESET_ALL)
    if usuario.lifesteal_pct > 0 and dano_hp > 0:
        heal = int(dano_hp * usuario.lifesteal_pct)
        usuario.hp = min(usuario.hp + heal, usuario.hp_max)
        log.append(Fore.MAGENTA + f"    {usuario.nombre} drena {heal} HP." + Style.RESET_ALL)
    if "espinas" in objetivo.efectos and objetivo.vivo:
        refl = int(dano_hp * objetivo.efectos["espinas"]["reflect"])
        if refl > 0:
            usuario.hp = max(0, usuario.hp - refl)
            log.append(Fore.GREEN + f"    ¡{objetivo.nombre} refleja {refl} daño a {usuario.nombre}!" + Style.RESET_ALL)
    if not objetivo.vivo:
        on_kill(usuario, log)
    return dano_hp


def efectos_str(p):
    partes = []
    for ef in p.efectos.values():
        if "atk_mult" in ef:
            pct = int((ef["atk_mult"] - 1) * 100)
            partes.append(f"ATK{'+' if pct >= 0 else ''}{pct}%({ef['turnos']})")
        if "def_mult" in ef:
            pct = int((ef["def_mult"] - 1) * 100)
            partes.append(f"DEF{'+' if pct >= 0 else ''}{pct}%({ef['turnos']})")
        if "eva_mult" in ef:
            pct = int((ef["eva_mult"] - 1) * 100)
            partes.append(f"EVA{'+' if pct >= 0 else ''}{pct}%({ef['turnos']})")
    if p.shield > 0: partes.append(f"[ESCUDO {p.shield}]")
    if p.stun > 0: partes.append(f"[STUN {p.stun}]")
    if p.quemadura > 0: partes.append(f"[QUEM {p.quemadura}]")
    if p.veneno > 0: partes.append(f"[VEN {p.veneno}]")
    return " ".join(partes)


def tick_efectos_y_cds(p, log):
    if p.quemadura > 0 and p.vivo:
        d = max(1, int(p.hp_max * 0.05))
        p.hp = max(0, p.hp - d); p.quemadura -= 1
        log.append(Fore.RED + f"    {p.nombre} sufre " + color_dano(d) + Fore.RED + f" por quemadura ({p.quemadura} restantes)." + Style.RESET_ALL)
    if p.veneno > 0 and p.vivo:
        d = max(1, int(p.hp_max * 0.04))
        p.hp = max(0, p.hp - d); p.veneno -= 1
        log.append(Fore.GREEN + f"    {p.nombre} sufre " + color_dano(d) + Fore.GREEN + f" por veneno ({p.veneno} restantes)." + Style.RESET_ALL)
    for nombre in list(p.efectos.keys()):
        p.efectos[nombre]["turnos"] -= 1
        if p.efectos[nombre]["turnos"] <= 0:
            del p.efectos[nombre]
            log.append(Fore.WHITE + Style.DIM + f"    ({nombre} de {p.nombre} expira)" + Style.RESET_ALL)
    for hab in p.habilidades: hab.tick()
    if p.mana_max > 0 and p.vivo:
        p.mana = min(p.mana + 3, p.mana_max)


def pasiva_inicio_turno(actor, aliados, log):
    if actor.clase == "Druida":
        if actor.hp < actor.hp_max * 0.40 and actor.vivo:
            heal = int(actor.hp_max * 0.05)
            actor.hp = min(actor.hp + heal, actor.hp_max)
            log.append(Fore.GREEN + f"    {actor.nombre} regenera {heal} HP (Regeneración, bajo 40%)." + Style.RESET_ALL)
    elif actor.clase == "Mago Blanco":
        total_hp = 0; total_mp = 0
        for a in aliados:
            if a.vivo and a.hp < a.hp_max * 0.25:
                h = int(a.hp_max * 0.05)
                a.hp = min(a.hp + h, a.hp_max); total_hp += h
                if a.mana_max > 0:
                    m = int(a.mana_max * 0.05)
                    a.mana = min(a.mana + m, a.mana_max); total_mp += m
        if total_hp > 0:
            log.append(Fore.CYAN + f"    Aura Sagrada de {actor.nombre}: +{total_hp} HP y +{total_mp} MP a los heridos (<25%)." + Style.RESET_ALL)


def turno_jefe(enemigo, vivos, log):
    enemigo.contador_turnos += 1
    t = enemigo.contador_turnos
    nombre = enemigo.nombre
    if nombre == "Malzareth" and enemigo.vivo:
        if getattr(enemigo, "_fase3", False): regen = int(enemigo.hp_max * 0.05)
        elif getattr(enemigo, "_fase2", False): regen = int(enemigo.hp_max * 0.03)
        else: regen = 0
        if regen > 0:
            antes = enemigo.hp
            enemigo.hp = min(enemigo.hp + regen, enemigo.hp_max)
            if enemigo.hp > antes:
                log.append(Fore.RED + f"    Malzareth regenera {enemigo.hp - antes} HP." + Style.RESET_ALL)
    if nombre == "Ashkar":
        if t % 5 == 0:
            enemigo.efectos["furia"] = {"turnos": 3, "atk_mult": 1.30}
            log.append(Fore.RED + Style.BRIGHT + "    ¡FURIA ARDIENTE! +30% ATK por 3 turnos." + Style.RESET_ALL); return
        if t % 3 == 0:
            log.append(Fore.RED + Style.BRIGHT + "    ¡ASHKAR desata OLA DE BRASAS!")
            for h in vivos: golpe(enemigo, h, 0.8, log, "Ola de Brasas")
            return
    elif nombre == "Sorgul":
        if t % 3 == 0:
            log.append(Fore.MAGENTA + Style.BRIGHT + "    ¡SORGUL libera TOXINA OSCURA!")
            for h in vivos:
                if random.random() < 0.6:
                    h.veneno = max(h.veneno, 3)
                    log.append(Fore.GREEN + f"      {h.nombre} queda envenenado." + Style.RESET_ALL)
            return
    elif nombre == "Vorthan":
        if t % 4 == 0:
            log.append(Fore.BLUE + Style.BRIGHT + "    ¡VORTHAN desata VENTISCA FUNESTA!")
            for h in vivos: golpe(enemigo, h, 0.6, log, "Ventisca Funesta")
            return
        if t % 2 == 0:
            objetivo = min(vivos, key=lambda h: h.hp)
            dmg = golpe(enemigo, objetivo, 1.3, log, "Toque Helado")
            if dmg > 0:
                heal = int(dmg * 0.6)
                enemigo.hp = min(enemigo.hp + heal, enemigo.hp_max)
                log.append(Fore.BLUE + f"    Vorthan drena {heal} HP." + Style.RESET_ALL)
            return
    elif nombre == "Malzareth":
        pct = enemigo.hp / enemigo.hp_max
        if pct <= 0.60 and not getattr(enemigo, "_fase2", False):
            enemigo._fase2 = True
            enemigo.atk = int(enemigo.atk * 1.20); enemigo.eva += 5
            log.append(Fore.RED + Style.BRIGHT + "    ¡Malzareth se enfurece! FASE 2: +20% ATK, +5 EVA, regenera 3% HP/turno." + Style.RESET_ALL)
        if pct <= 0.30 and not getattr(enemigo, "_fase3", False):
            enemigo._fase3 = True
            enemigo.atk = int(enemigo.atk * 1.40); enemigo.eva += 5
            log.append(Fore.RED + Style.BRIGHT + "    ¡Malzareth arde en llamas negras! FASE 3: +40% ATK, +5 EVA, regenera 5% HP/turno." + Style.RESET_ALL)
        if pct <= 0.30 and t % 2 == 0:
            log.append(Fore.MAGENTA + Style.BRIGHT + "    ¡LAMENTO DE LA JOYA!")
            for h in vivos:
                dmg = golpe(enemigo, h, 0.5, log, "Lamento de la Joya")
                if dmg > 0:
                    heal = int(dmg * 0.3)
                    enemigo.hp = min(enemigo.hp + heal, enemigo.hp_max)
            return
        if t % 3 == 0:
            log.append(Fore.RED + Style.BRIGHT + "    ¡OCASO ABRASADOR!")
            for h in vivos: golpe(enemigo, h, 0.7, log, "Ocaso Abrasador")
            return
    if random.random() < 0.6:
        objetivo = min(vivos, key=lambda h: h.hp)
    else:
        objetivo = random.choice(vivos)
    golpe(enemigo, objetivo, 1.0, log)


def turno_enemigo(enemigo, heroes, log):
    vivos = [h for h in heroes if h.vivo]
    if not vivos: return
    if enemigo.es_jefe:
        turno_jefe(enemigo, vivos, log); return
    if random.random() < 0.5:
        objetivo = min(vivos, key=lambda h: h.hp)
    else:
        objetivo = random.choice(vivos)
    golpe(enemigo, objetivo, 1.0, log)


def _resumen_diario(heroes, enemigos, turnos):
    dano_hecho = sum(h.dano_hecho_combate for h in heroes)
    dano_recibido = sum(h.dano_recibido_combate for h in heroes)
    pociones = sum(h.pociones_usadas_combate for h in heroes)
    mvp = max(heroes, key=lambda h: h.dano_hecho_combate) if heroes else None
    heridos = [h for h in heroes if h.hp_minimo_combate < h.hp_max]
    peor_hp = min(heridos, key=lambda h: h.hp_minimo_combate / h.hp_max) if heridos else None
    muertos = [h for h in heroes if not h.vivo]
    return {
        "dano_hecho": dano_hecho, "dano_recibido": dano_recibido,
        "pociones": pociones, "mvp": mvp, "peor_hp": peor_hp,
        "muertos": muertos, "turnos": turnos,
        "n_enemigos": sum(1 for e in enemigos if not e.vivo),
    }


# ============================================================
#  MOTOR DE COMBATE
# ============================================================

class MotorCombate:
    MAX_TURNOS = 200

    def __init__(self, heroes, enemigos, consumibles):
        self.heroes = heroes
        self.enemigos = enemigos
        self.consumibles = consumibles
        self.turno = 0
        self.cola = []
        self.idx = 0
        self.resultado = None
        self._reset_stats()
        self._preparar_turno()

    def _reset_stats(self):
        for p in self.heroes + self.enemigos:
            p.dano_hecho_combate = 0
            p.dano_recibido_combate = 0
            p.kills_combate = 0
            p.hp_minimo_combate = p.hp
            p.pociones_usadas_combate = 0
            if p.clase == "Gladiador":
                p.enemigos_matados = 0

    def _preparar_turno(self):
        self.turno += 1
        if self.turno > self.MAX_TURNOS:
            self.resultado = "empate"
            return
        self.cola = [p for p in self.heroes + self.enemigos if p.vivo]
        self.cola.sort(key=lambda p: (-p.stat_total("spd"), random.random()))
        self.idx = 0

    def actor_actual(self):
        while self.idx < len(self.cola):
            a = self.cola[self.idx]
            if a.vivo:
                return a
            self.idx += 1
        return None

    def avanzar(self):
        self.idx += 1
        if self._check_fin():
            return
        if self.actor_actual() is None:
            self._preparar_turno()

    def _check_fin(self):
        if not any(h.vivo for h in self.heroes):
            self.resultado = "derrota"; return True
        if not any(e.vivo for e in self.enemigos):
            self.resultado = "victoria"; return True
        return False

    def iniciar_turno_actor(self):
        actor = self.actor_actual()
        if actor is None:
            return False, []
        log = []
        if actor.stun > 0:
            actor.stun -= 1
            log.append(Fore.CYAN + f"    {actor.nombre} está aturdido y pierde el turno." + Style.RESET_ALL)
            return False, log
        if actor.equipo_equipo == "heroes":
            pasiva_inicio_turno(actor, self.heroes, log)
        return True, log

    def ejecutar_turno_enemigo(self, log):
        actor = self.actor_actual()
        if actor is None or actor.equipo_equipo != "enemigos":
            return
        turno_enemigo(actor, self.heroes, log)

    def post_turno(self, log):
        actor = self.actor_actual()
        if actor:
            tick_efectos_y_cds(actor, log)

    def opciones_heroe(self):
        h = self.actor_actual()
        if h is None: return []
        op = [{"tipo": "atacar", "label": "Atacar"}]
        for hab in h.habilidades:
            disponible = hab.cd_actual == 0 and (hab.mana_cost == 0 or h.mana >= hab.mana_cost)
            op.append({
                "tipo": "habilidad", "label": hab.nombre, "hab": hab,
                "habilitada": disponible, "cd": hab.cd_actual,
                "mana_cost": hab.mana_cost, "desc": hab.desc,
            })
        if self.consumibles.get("pocion_hp", 0) > 0:
            op.append({"tipo": "pocion_hp", "label": f"Poción Vida (Global: {self.consumibles['pocion_hp']})"})
        if self.consumibles.get("pocion_mp", 0) > 0:
            op.append({"tipo": "pocion_mp", "label": f"Poción Maná (Global: {self.consumibles['pocion_mp']})"})
        if self.consumibles.get("esencia_fenix", 0) > 0 and any(not a.vivo for a in self.heroes):
            op.append({"tipo": "esencia_fenix", "label": f"Esencia Fénix ({self.consumibles['esencia_fenix']})"})
        if self.consumibles.get("panacea", 0) > 0:
            op.append({"tipo": "panacea", "label": f"Panacea ({self.consumibles['panacea']})"})
        return op

    def objetivos_para(self, hab):
        h = self.actor_actual()
        if hab.targeting == "self": return [h], None
        if hab.targeting == "enemy": return [e for e in self.enemigos if e.vivo], "enemigo"
        if hab.targeting == "aoe_enemy": return [e for e in self.enemigos if e.vivo], None
        if hab.targeting == "ally": return [a for a in self.heroes if a.vivo], "aliado"
        if hab.targeting == "aoe_ally": return [a for a in self.heroes if a.vivo], None
        return [h], None

    def ejecutar_atacar(self, objetivo, log):
        h = self.actor_actual()
        golpe(h, objetivo, 1.0, log)

    def ejecutar_habilidad(self, hab, objetivos, log):
        h = self.actor_actual()
        if hab.cd_actual > 0: return False
        if hab.mana_cost > 0 and h.mana < hab.mana_cost: return False
        h.mana -= hab.mana_cost
        hab.efecto(h, objetivos, self.heroes, log)
        hab.cd_actual = hab.cooldown
        return True

    def ejecutar_pocion(self, tipo, objetivo, log):
        h = self.actor_actual()
        if tipo == "hp" and self.consumibles.get("pocion_hp", 0) > 0:
            heal = int(objetivo.hp_max * 0.30)
            real = objetivo.curar_hp(heal)
            self.consumibles["pocion_hp"] -= 1
            h.pociones_usadas_combate += 1
            log.append(Fore.GREEN + Style.BRIGHT + f"    {h.nombre} usa Poción de Vida en {objetivo.nombre}: +{real} HP ({objetivo.hp}/{objetivo.hp_max})." + Style.RESET_ALL)
            return True
        if tipo == "mp" and self.consumibles.get("pocion_mp", 0) > 0:
            real = objetivo.curar_mp(int(objetivo.mana_max * 0.40))
            self.consumibles["pocion_mp"] -= 1
            log.append(Fore.BLUE + Style.BRIGHT + f"    {h.nombre} usa Poción de Maná en {objetivo.nombre}: +{real} MP." + Style.RESET_ALL)
            return True
        return False

    def ejecutar_esencia(self, aliado, log):
        h = self.actor_actual()
        if self.consumibles.get("esencia_fenix", 0) <= 0 or aliado.vivo:
            return False
        aliado.hp = int(aliado.hp_max * 0.50)
        aliado.efectos.clear(); aliado.stun = 0
        aliado.quemadura = 0; aliado.veneno = 0; aliado.shield = 0
        self.consumibles["esencia_fenix"] -= 1
        log.append(Fore.YELLOW + Style.BRIGHT + f"    ¡{h.nombre} usa ESENCIA DE FÉNIX! {aliado.nombre} vuelve con {aliado.hp} HP." + Style.RESET_ALL)
        return True

    def ejecutar_panacea(self, log):
        h = self.actor_actual()
        if self.consumibles.get("panacea", 0) <= 0:
            return False
        for key in list(h.efectos.keys()):
            ef = h.efectos[key]
            if ("atk_mult" in ef and ef["atk_mult"] < 1) or ("def_mult" in ef and ef["def_mult"] < 1):
                del h.efectos[key]
        h.stun = 0; h.quemadura = 0; h.veneno = 0
        self.consumibles["panacea"] -= 1
        log.append(Fore.CYAN + Style.BRIGHT + f"    {h.nombre} usa PANACEA: limpia todos sus debuffs." + Style.RESET_ALL)
        return True


# ============================================================
#  RECOMPENSAS
# ============================================================

def tirar_loot_data(enemigo, zona, stash, heroes, consumibles):
    eq_item = None
    cons_item = None
    if enemigo.es_jefe:
        eq_item = roll_item(zona + 8, heroes)
    elif random.random() < 0.15:
        eq_item = roll_item(zona, heroes)
    if eq_item:
        stash.append(eq_item)
    if random.random() < (0.50 if enemigo.es_jefe else 0.05):
        consumibles["esencia_fenix"] = consumibles.get("esencia_fenix", 0) + 1
        cons_item = "esencia_fenix"
    elif random.random() < (0.25 if enemigo.es_jefe else 0.10):
        consumibles["panacea"] = consumibles.get("panacea", 0) + 1
        cons_item = "panacea"
    return eq_item, cons_item


def repartir_exp_data(heroes, enemigos):
    total = sum(e.exp_reward for e in enemigos if not e.vivo)
    if total == 0: return []
    out = [Fore.MAGENTA + f"  [EXP] +{total} para el grupo." + Style.RESET_ALL]
    for h in heroes:
        if h.ganar_exp(total):
            mp = f", MP {h.mana}/{h.mana_max}" if h.mana_max > 0 else ""
            out.append(Fore.YELLOW + Style.BRIGHT +
                       f"    ¡{h.nombre} ({h.clase}) subió a Nv{h.nivel}! "
                       f"(+25 HP, +3 ATK, +2 DEF, +1 SPD{mp})" + Style.RESET_ALL)
    return out