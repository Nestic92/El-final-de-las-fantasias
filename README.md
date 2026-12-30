# El Final de las Fantasías

> *"El reino de Lumen vivía en paz gracias a la Joya del Alba. Malzareth, un ente del inframundo, la robó. Seis héroes descienden para recuperarla antes de que el Ocaso Eterno lo consuma todo."*

Un **RPG de texto 6v6** con estética de fantasía oscura y pixel art. Corre **en el navegador**, sin instalación ni backend.

---

## Características

- **6 clases jugables** con habilidades y pasivas propias: Gladiador, Paladín, Berserker, Nigromante, Druida y Mago Blanco.
- **Combate por turnos** con iniciativa, esquiva, efectos de estado (veneno, quemadura, aturdimiento) y retirada.
- **33 zonas en 4 actos**, con 4 jefes: Ashkar, Sorgul, Vorthan y Malzareth.
- **Bestiario** con 25 enemigos y 4 jefes, y contador de victorias.
- **48 piezas de equipo** en 3 niveles (tiers), con descripciones narrativas.
- **Narrativa**: diálogos entre héroes, textos de derrota ante jefes y lore en los ítems.
- **Guardado local** en `localStorage`, sin cuentas ni servidores.
- **Diseño adaptable** a escritorio, tablet y móvil.

## Interfaz

Estilo de RPG clásico hecho con CSS puro (`style.css`):

- Fuentes pixeladas *Press Start 2P* y *VT323*.
- Ventanas de consola de 16 bits, botones con relieve y cursor animado.
- Animaciones de turno activo, jefes, diálogos, registro y derrota.
- Respeta la preferencia del sistema de **reducir movimiento**.
- El combate ocupa toda la ventana, sin scroll de página: en escritorio, héroes, enemigos y acciones con registro en tres columnas; en móvil, apilados.

## Información en combate

Cada botón de acción muestra:

| Dato | Significado |
|---|---|
| Objetivo | Propio, un enemigo, todos los enemigos, un aliado o todo el grupo |
| Poder | Daño en bruto, antes de aplicar la defensa del objetivo |
| Cura | HP o porcentaje que se recupera |
| MP | Coste de maná |
| Espera | Turnos propios que hay que esperar para volver a usar la habilidad |
| Aviso | Por qué una acción está bloqueada (recarga o maná insuficiente) |

Al elegir un objetivo se ven su HP y, en los ataques, la **probabilidad de acierto** y el **daño estimado**. La estimación no contempla efectos posteriores al golpe (reflejo, drenaje o estados).

## Controles

Todo se maneja con mouse o pantalla táctil.

- **Menú principal:** crear, cargar o borrar partidas.
- **Campaña:** ver el grupo, avanzar al combate, abrir inventario, bestiario o personajes.
- **Combate:** elegir una acción y, si hace falta, un objetivo. También se puede cancelar o huir.
- **Inventario:** equipar, desequipar, tirar ítems y usar pociones.

---

## Stack técnico

| Capa | Tecnología |
|---|---|
| Lógica del juego | Python |
| Runtime en el navegador | PyScript 2024.5.1 (Pyodide + WebAssembly) |
| Interfaz | HTML5 + CSS3, sin frameworks |
| Fuentes | Google Fonts |
| Persistencia | `localStorage` |
| Hosting | GitHub Pages |

PyScript, el paquete `colorama` y las fuentes se descargan de internet, por lo que se necesita conexión.

## Estructura del proyecto

| Archivo | Contenido |
|---|---|
| `index.html` | Página de entrada y configuración de PyScript |
| `style.css` | Tema visual y animaciones |
| `main.py` | Navegación y flujo de la partida |
| `logica.py` | Reglas, clases, enemigos, equipo y narrativa |
| `ui_web.py` | Pantallas de campaña, inventario, personajes y bestiario |
| `ui_combate.py` | Pantalla de combate |
| `info_acciones.py` | Detalles y estimaciones de los botones de combate |
| `sprites.py` | Rutas de las miniaturas de héroes y enemigos |
| `persistencia_web.py` | Guardado de partidas |
| `imagenes/` | Miniaturas de los héroes (`imagenes/paladin.png`) y de los enemigos (`imagenes/bestiario/alacran_titan.png`) |

Los nombres de archivo van en minúsculas, con guiones bajos y sin tildes, y deben coincidir con el nombre del enemigo o la clase en `logica.py`. Si falta una imagen, simplemente no se muestra.

Si cambiás los números de una habilidad en `logica.py`, actualizá también `info_acciones.py`.

## Ejecutar en local

El navegador no carga los archivos `.py` abriendo `index.html` directamente. Desde la carpeta del proyecto:

```bash
python -m http.server 8000
```

Después abrí `http://localhost:8000`.

---

## Créditos

- **Diseño y desarrollo:** Néstor Varas
- **Motor web:** PyScript y Pyodide

## Contacto

Soporte: [github.com/Nestic92/El-final-de-las-fantasias/issues](https://github.com/Nestic92/El-final-de-las-fantasias/issues)

---

Copyright (c) 2026 Néstor Alejandro Varas. Todos los derechos reservados.

Se otorga permiso para jugar este juego a través de la URL oficial de GitHub Pages
y para inspeccionar el código con fines educativos. No se otorga permiso para
copiar, modificar, redistribuir, sublicenciar ni vender este software ni sus
derivados sin el consentimiento expreso y por escrito del autor.