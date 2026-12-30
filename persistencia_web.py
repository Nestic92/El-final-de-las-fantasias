import json
from js import localStorage

DB_KEY = "el_final_de_las_fantasias_db"

# Enemigos que cambiaron de nombre: se migran los registros de partidas antiguas.
NOMBRES_ANTERIORES = {
    "Vidente Oscuro": "Quimera",
    "Titán de Ceniza": "Titán de Fuego",
    "Elemental de Ceniza": "Elemental de Magma",
    "Sabueso Ígneo": "Cerbero Ígneo",
}


def _migrar_bestiario(bestiario):
    nuevo = {}
    for nombre, veces in (bestiario or {}).items():
        nombre = NOMBRES_ANTERIORES.get(nombre, nombre)
        nuevo[nombre] = nuevo.get(nombre, 0) + veces
    return nuevo

def _cargar_db():
    data = localStorage.getItem(DB_KEY)
    if not data:
        return {"partidas": [], "next_id": 1}
    return json.loads(data)

def _guardar_db(db):
    localStorage.setItem(DB_KEY, json.dumps(db))

def crear_tablas():
    # No hace falta, pero lo dejamos por compatibilidad
    pass

def guardar_partida(partida_id, heroes, zona_actual, nombre_grupo, stash, consumibles):
    db = _cargar_db()
    
    heroes_data = []
    for h in heroes:
        heroes_data.append({
            "nombre": h.nombre, "clase": h.clase, "nivel": h.nivel, "exp": h.exp,
            "hp": h.hp, "hp_max": h.hp_max, "mana": h.mana, "mana_max": h.mana_max,
            "atk": h.atk, "dfs": h.dfs, "spd": h.spd, "prec": h.prec, "eva": h.eva,
            "enemigos_matados": h.enemigos_matados,
            "arma": h.equipo.get("arma"), "armadura": h.equipo.get("armadura"),
            "amuleto": h.equipo.get("amuleto"),
        })
    
    if partida_id is None:
        partida_id = db["next_id"]
        db["next_id"] += 1
        db["partidas"].append({
            "id": partida_id,
            "nombre_grupo": nombre_grupo,
            "zona_actual": zona_actual,
            "heroes": heroes_data,
            "stash": stash,
            "consumibles": consumibles,
            "historial": [],
            "bestiario": {},
        })
    else:
        for p in db["partidas"]:
            if p["id"] == partida_id:
                p["zona_actual"] = zona_actual
                p["heroes"] = heroes_data
                p["stash"] = stash
                p["consumibles"] = consumibles
                break
    
    _guardar_db(db)
    return partida_id

def listar_partidas():
    db = _cargar_db()
    return [(p["id"], p["nombre_grupo"], p["zona_actual"], "Web") for p in db["partidas"] if p["zona_actual"] <= 33]

def cargar_partida(partida_id):
    db = _cargar_db()
    for p in db["partidas"]:
        if p["id"] == partida_id:
            return {
                "partida_id": p["id"],
                "zona_actual": p["zona_actual"],
                "nombre_grupo": p["nombre_grupo"],
                "heroes": p["heroes"],
                "stash": p["stash"],
                "consumibles": p["consumibles"],
                "bestiario": _migrar_bestiario(p.get("bestiario", {})),
            }
    return None

def borrar_partida(partida_id):
    db = _cargar_db()
    db["partidas"] = [p for p in db["partidas"] if p["id"] != partida_id]
    _guardar_db(db)

def registrar_combate(partida_id, zona, enemigos, resultado):
    db = _cargar_db()
    for p in db["partidas"]:
        if p["id"] == partida_id:
            p["historial"].append({
                "zona": zona,
                "enemigos": ", ".join(e.nombre for e in enemigos),
                "resultado": resultado,
            })
            break
    _guardar_db(db)

def registrar_enemigo(partida_id, nombre):
    db = _cargar_db()
    for p in db["partidas"]:
        if p["id"] == partida_id:
            best = _migrar_bestiario(p.get("bestiario", {}))
            best[nombre] = best.get(nombre, 0) + 1
            p["bestiario"] = best
            break
    _guardar_db(db)

def cargar_bestiario(partida_id):
    db = _cargar_db()
    for p in db["partidas"]:
        if p["id"] == partida_id:
            return _migrar_bestiario(p.get("bestiario", {}))
    return {}