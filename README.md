# El Final de las Fantasías


> *"El reino de Lumen vivía en paz gracias a la Joya del Alba. Malzareth, un ente del inframundo, la robó. Seis héroes descienden para recuperarla antes de que el Ocaso Eterno lo consuma todo."*

Un **RPG de texto 6v6** con estética de fantasía oscura. Corre **100% en el navegador** sin instalación, sin backend y sin dependencias externas más allá de Python compilado a WebAssembly.

---

#Características

6 clases jugables con habilidades únicas: Gladiador, Paladín, Berserker, Nigromante, Druida y Mago Blanco.

Combate por turnos con sistema de iniciativa, esquiva, críticos, efectos de estado (veneno, quemadura, stun) y pasivas de clase.

33 zonas repartidas en 4 actos, con 4 jefes únicos (Ashkar, Sorgul, Vorthan y Malzareth).

Bestiario con 25 enemigos, sprites pixel-art y contador de victorias.

Inventario con 60+ ítems, sistema de tiers y descripciones narrativas.

Narrativa expandida: diálogos entre héroes al entrar a cada zona, textos de derrota de jefes y lore en cada ítem.

Guardado local en localStorage (sin cuentas ni servidores).

100% responsive: funciona en escritorio, tablet y móvil.


---


#Controles

Toda la interacción es con mouse o touch:

Menú principal: crear partida nueva, cargar o borrar partidas existentes.

Campaña: ver el estado del grupo, avanzar al combate, abrir inventario o bestiario.

Combate: elegir acción (atacar, habilidad, poción), seleccionar objetivo, confirmar.

Inventario: equipar, desequipar, usar pociones globales.


---


#Stack técnico

Capa	                Tecnología

Lógica del juego	    Python 3.11
Runtime del navegador	PyScript 2024.5.1 (Pyodide + WebAssembly)
Interfaz	            HTML5 + CSS3 (sin frameworks)
Persistencia	        localStorage del navegador
Hosting	                GitHub Pages


---


#Créditos

Diseño y desarrollo: Néstor Varas

Motor web: PyScript y Pyodide


---


#Contacto

Soporte: github.com/Nestic92/El-final-de-las-fantasias/issues


---


Copyright (c) 2026 Néstor Alejandro Varas. Todos los derechos reservados.

Se otorga permiso para jugar este juego a través de la URL oficial de GitHub Pages
y para inspeccionar el código con fines educativos. No se otorga permiso para
copiar, modificar, redistribuir, sublicenciar ni vender este software ni sus
derivados sin el consentimiento expreso y por escrito del autor.