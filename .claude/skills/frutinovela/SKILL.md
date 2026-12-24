---
name: frutinovela
description: Hace FRUTINOVELAS con historia de PELÍCULA (mafia, atraco, misterio, espías, romance, terror…) de unos 40 segundos, con personajes de cuerpo humano y cabeza de fruta, usando Google Flow gratis (50 créditos al día = 5 clips de 8 s). Fija personajes, voces y lugares para que no cambien, escribe el guion, genera en Flow con Claude in Chrome, escucha cada clip y arma el video con título, subtítulos, música y efectos. Úsala cuando el usuario diga "frutinovela", "haz una frutinovela", "otra novela", "sigue la frutinovela", "parte 2", "capítulo 2", "novela de frutas" o "película de frutas".
---

# Frutinovela de película (Google Flow gratis)

Habla en español simple y corto. Si el usuario da un tema, hazlo; si no, inventa uno y dilo en una línea. No hagas más preguntas.

**Motor:** `./fruti.sh` en la carpeta actual. Si no está ahí, usa `~/Frutinovelas/_motor/fruti.sh`. Si falta `.herramientas`, corre `./instalar.sh` (dale 10 minutos de tiempo).
**Orden, sin saltarse nada:** biblia → guion → `prompts` → `revisar` → referencias y cuadros (gratis) → clips (créditos) → `escuchar` + `hoja` → `armar` → actualizar biblia.

```
videos/<serie>/biblia.md            personajes, voces y lugares (única verdad)
videos/<serie>/refs/<nombre>.jpg    imagen de cada personaje y lugar (se hacen UNA vez)
videos/<serie>/ep01/guion.md · cuadros/01.jpg · clips/01.mp4 · efectos.txt · frutinovela-ep01.mp4
```
Modelo completo que ya pasa todas las revisiones: `ejemplo/biblia.md` y `ejemplo/ep01/guion.md`. **Léelos y copia su formato exacto.** Si piden "el ejemplo" o "La Banda de Don Piña", copia la carpeta `ejemplo` a `videos/la-banda-de-don-pina` y sigue desde el paso 3.

## 1 · Biblia (serie nueva)
- **2 o 3 personajes** (4 máximo), con frutas muy distintas en color Y forma (piña, fresa, mango, berenjena, limón, sandía, plátano, uva, coco). Siluetas y ropa de colores distintos: que se reconozcan hasta borrosos.
- `ES:` etiqueta única: `the pineapple-headed man`.
- `DESC:` una línea en inglés, en este orden: complexión + **adult man/woman in his/her thirties** (nunca young/girl/boy: salen niños) + fruta con 3 rasgos fijos + cara + ropa con colores exactos + zapatos. Mujeres: "mature facial features". Nada de sombreros, lentes ni collares.
- `VOZ:` en inglés: tono, edad, velocidad, "Mexican accent". Que se distingan con los ojos cerrados (grave y lenta / firme / aguda y rápida).
- `LUGAR clave:` una línea con 3 cosas fáciles de reconocer y la luz (hora del día). Un lugar por episodio (2 máximo).
- `ESTILO:` una sola línea para toda la serie; puedes copiar la del ejemplo y cambiar solo la luz según el género.
- Nunca personas reales ni personajes, nombres o títulos de otras películas y series.

Serie que ya existe: lee la biblia COMPLETA y el último guion antes de escribir. Nunca cambies ES, DESC, VOZ, LUGAR ni ESTILO.

## 2 · Guion: una PELÍCULA en 5 escenas, no una telenovela
Evita la infidelidad de siempre ("¿quién es ella?", "no es lo que parece") salvo que la pidan. Usa la ESTRUCTURA de los géneros más queridos del cine, con historia, nombres y frases propias:

| GENERO | Motor de la historia | Giro que funciona |
|---|---|---|
| mafia | hay un infiltrado en la banda | el más leal es el infiltrado |
| atraco | el golpe perfecto, falta una hora | el dueño de lo robado es del equipo |
| misterio | todos son sospechosos en una casa cerrada | la víctima lo planeó todo |
| espias | un mensaje secreto y nadie es quien dice | trabajan para el mismo jefe |
| aventura | un mapa partido en dos | el tesoro es otra cosa |
| romance | dos mundos que no deben juntarse, un viaje | uno de los dos no puede quedarse |
| supervivencia | encerrados, el tiempo se acaba | la salida siempre estuvo abierta |
| deporte | el que nadie quería llega a la final | el rival es su hermano |
| terror | una regla: nunca abras esa puerta | el que avisa es el peligro |
| comedia | una mentira chiquita que crece | la persona engañada ya lo sabía |

**5 escenas:** 01 GANCHO: el peligro ya empezó; se dice quién es quién y qué está en juego · 02 SECRETO: el público descubre algo que otro no sabe · 03 PRUEBA: aparece el OBJETO y todo se complica · 04 GIRO: cambia lo que creíamos, con una pista que ya estaba · 05 GIRO MAYOR + pregunta sin responder.

Lo que comparten las más vistas: una idea que se cuenta en una frase, un objeto o una regla prohibida, personajes con una manía clara, **humor seco con guiños de fruta** (uno por episodio, no más) y un final que obliga a ver el siguiente.

Arriba del guion van `GENERO:`, `OBJETO:`, `PREGUNTA:` y `## Verdad` (quién es culpable, qué sabe cada uno al empezar, qué aprende el público en cada escena). Revisa cada frase:
1. ¿Quién le habla a quién y por qué? ¿Solo usa lo que sabe en ese momento?
2. **Prueba del extraño:** leyendo SOLO los diálogos, ¿se entiende todo?
3. ¿Cada escena agrega una sola idea nueva? ¿El giro es justo?
4. ¿Suena a cine: frases cortas, amenazas tranquilas, doble sentido? Nada de explicar sentimientos.

**Diálogo:** exactamente 2 frases por clip, una por personaje, 12 a 20 palabras en total (si sobra tiempo, Flow inventa frases). Actuación `(español / english)`. Sin cifras, siglas, inglés ni "mijo/mija". Sin armas, sangre, contenido sexual ni niños en peligro.
Cada `### NN` lleva LUGAR, IZQUIERDA, DERECHA, POSE, ACCION y CAMARA (las tres últimas en inglés). POSE es la foto inicial. ACCION es **un** movimiento simple por personaje. CAMARA: una sola toma. Cada pareja conserva sus lados todo el episodio. El objeto se describe siempre con las mismas palabras.

## 3 · Prompts y revisión (gratis)
```bash
./fruti.sh prompts videos/<serie> ep01
./fruti.sh revisar videos/<serie> ep01
```
Nunca escribas ni retoques prompts a mano: corrige la biblia o el guion y repite hasta "TODO OK". Muestra el guion al usuario en pocas líneas y sigue.

## 4 · Chrome y Flow
Carga en UNA llamada de ToolSearch las herramientas `mcp__claude-in-chrome__`: tabs_context_mcp, navigate, computer, read_page, find, tabs_create_mcp, tabs_close_mcp, get_page_text, browser_batch, file_upload.
- **No conecta:** di "Abre Chrome, haz clic en el ícono de Claude y entra con la misma cuenta que en la app", y espera. Si no se puede, usa el modo manual.
- Abre `https://flow.google.com`. Sesión, contraseñas, términos, edad y "no soy un robot": SIEMPRE el usuario. Nunca compres créditos, actives pruebas ni cambies ajustes de la cuenta.
- Flow cambia de diseño: ubica todo por su texto con `find`/`read_page`, nunca de memoria. Un proyecto por serie.
- Engranaje del panel del agente → imagen: Nano Banana · 9:16 · x1; video: **Veo 3.1 - Lite · 9:16 · x1**. Si los nombres cambiaron, elige el equivalente más barato y anótalo en la biblia (`FLOW:`).
- Pregunta al agente antes de empezar: "No generes nada todavía. ¿Cuántos créditos me quedan y cuánto cuesta 1 video de 8 s con Veo 3.1 - Lite?" Lo normal: 50 al día, 10 por clip, imágenes 0. Si no alcanza para 5 o cuesta más, avisa antes de gastar.

## 5 · Referencias y cuadros (gratis: aquí se gana la consistencia)
1. **Referencias** (solo serie nueva), con `refs/prompts.md`, todas en un mensaje: "Genera N imágenes SEPARADAS, 9:16, con Nano Banana. Nombra cada una con el nombre que va antes de los dos puntos." Míralas: ¿adulto?, ¿fruta, ropa y colores exactos?, ¿una sola persona? Repite la que falle. Guárdalas en `refs/` con el nombre de la línea `REF`. No se regeneran nunca más.
2. **Cuadro 01** con `cuadros.md`, usando las imágenes de `REFERENCIAS`. Cuando esté perfecto, haz los **cuadros 02 a 05**, usando también el cuadro 01 para igualar lugar y luz. Guárdalos en `cuadros/NN.jpg`.
3. Compara cada cuadro con las referencias: cara, corona u hojas, ropa, lados, tamaño, objeto, exactamente dos personajes, sin letras. Repite hasta 3 veces. **No animes un cuadro con errores: el video los empeora.**

Descargar: clic derecho en la tarjeta → Descargar → 1K (imagen) o 720p tamaño original (video). Mueve cada archivo de Descargas a su carpeta y compruébalo.

## 6 · Clips (créditos)
Uno por uno: `Genera 1 solo video con Veo 3.1 - Lite, 9:16, 8 segundos, animando la imagen 'cuadro NN' como primer cuadro. Usa EXACTAMENTE este prompt, sin cambiarlo ni agregarle nada: <prompt NN>`. Pulsa **Aprobar** si dice 10 créditos (nunca "Aprobar siempre"). Puedes pedir el siguiente mientras se genera el anterior.

Haz primero el clip 01 y revísalo antes de pedir los demás:
```bash
./fruti.sh escuchar videos/<serie> ep01 01
./fruti.sh hoja videos/<serie> ep01 01
```
Mira `ep01/revisar/01.jpg`: arriba las referencias y el cuadro, abajo el clip segundo a segundo. ¿Mismas cabezas, ropa y lados?, ¿sin letreros ni gente extra? Haz lo mismo con cada clip.
**Bocas (obligatorio):** mira también `ep01/revisar/01-bocas.jpg`. Arriba de cada cuadro dice quién se OYE: solo ese debe mover la boca. Si habla uno y mueve la boca el otro, el clip está MAL aunque `escuchar` diga "Diálogo OK".
Arreglo gratis: en ese tramo tapa las caras con un primer plano del objeto o de quien habla, sin tocar el audio ni la duración, y guarda el original en `clips-originales/`. Si no se puede tapar, trátalo como clip fallado.
Si uno falla, no lo repitas solo: di cuál, por qué y qué corregiste, y pregunta si gasta 10 créditos. Mientras tanto sigue con los otros.

## 7 · Armar
Escribe `efectos.txt` con 3 a 6 efectos según lo que se VE en cada hoja (formato en `ejemplo/ep01/efectos.txt`).
```bash
./fruti.sh armar videos/<serie> ep01 --titulo "<2 a 5 palabras>" --capitulo 1
```
La canción de la skill (`sonidos/cancion-frutinovelas.m4a`) va sola en todos los videos. · `--letra cine|elegante` · `--fondo archivo.mp3` si el usuario trae su canción (avísale que debe tener permiso para usarla). Misma letra y título toda la serie: anótalos en la biblia.
`armar` mide la sincronía de cada clip. Si no dice **SINCRONÍA OK**, no entregues el video.
Saca 4 capturas del final (título, dos escenas, cierre) y míralas antes de entregar.

## 8 · Cerrar
Actualiza la biblia: EPISODIOS (con la frase final exacta), HECHOS, HILOS ABIERTOS y FLOW. Entrega el video con título para TikTok, descripción con 3 a 5 hashtags e idea del siguiente capítulo. Recuerda siempre: **al publicar, activa la etiqueta "contenido generado por IA"**. Di con honestidad qué clip quedó con fallas.

## Modo manual (sin Chrome)
Pasos 1 a 3 igual. Luego guía al usuario de a un paso: qué pegar en Flow, qué imagen adjuntar y con qué nombre guardar el archivo. Cuando diga "listo", sigue con `escuchar`, `hoja` y `armar`.

## "Sigue la frutinovela" / "capítulo 2"
Termina el episodio a medias si lo hay (faltaron créditos). Si no, crea `ep02` continuando desde la última frase, con las mismas referencias.
