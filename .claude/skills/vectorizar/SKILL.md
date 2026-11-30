---
name: vectorizar
description: Vectoriza un logo o imagen plana (PNG/JPG) a SVG limpio y con pocos nodos. Primero convierte el texto en texto real con la fuente de Google más parecida, luego reconstruye con geometría lo simple y traza solo lo demás. Entrega una versión editable y otra en curvas. Úsala cuando el usuario diga /vectorizar o pida vectorizar, redibujar o pasar a SVG o a curvas un logo o imagen.
---

# /vectorizar

**Filosofía: reconstruir, no calcar.** Prioridad para cada elemento del logo:
1. **Texto → fuente real** (palabras, números, siglas). Es lo más fiel, editable y ligero.
2. **Formas simples → geometría** (círculos, anillos, arcos, rectas): pocos nodos y curvas perfectas.
3. **Lo demás → trazo** (símbolos, ilustraciones, rotulación a mano o letras retocadas sin fuente equivalente).

Un elemento solo baja de nivel cuando el anterior no encaja.

Los scripts están en `.claude/skills/vectorizar/scripts/` (en adelante `$V`). Trabaja en el scratchpad (`$T`).
Imprimen resúmenes cortos: **no leas los .py**, úsalos. Las coordenadas son píxeles del original, con el eje y hacia abajo.

## 0. Preparación (una vez por sesión)
```bash
pip install -q potracer fonttools brotli uharfbuzz 2>/dev/null
```
Necesita `node` y `playwright` (preinstalados) y acceso a fonts.googleapis.com. Las fuentes se guardan en `~/.cache/vectorizar`.

## 1. Analizar
```bash
python3 $V/analizar.py <img> $T/v
```
Imprime la paleta, las **líneas candidatas a texto** (L1, L2…, con su bbox y sus ids) y los **componentes sueltos**
(con `forma` = arco/anillo/disco si encaja geométricamente, y `degradado`).
Mira **una vez** `$T/v/analisis.png` (líneas en verde, ids en rojo) para:
- Leer qué dice cada línea. Descarta las falsas, como trozos de un círculo con degradado.
- Juntar o partir líneas si hace falta. Los bbox sirven para unir cajas.
- Identificar formas especiales: círculos con degradado, recortes, etc.

Para ver detalles: `python3 $V/zoom.py <img> x0 y0 x1 y1 $T/z.png`.

## 2. Texto (siempre primero)
Por cada línea de texto, **cada palabra por separado si cambia el estilo**:
1. Ranking automático. Prueba unas 50 familias × 4 pesos; tarda unos 10 s, y la primera vez descarga fuentes:
   ```bash
   python3 $V/elegir_fuente.py <img> x0,y0,x1,y1 "texto" "#color"
   ```
   Interpreta la puntuación de forma:
   - **≥ 0.60**: buena candidata.
   - **0.45–0.60**: dudosa.
   - **< 0.45** en todas: rotulación personalizada. Pasa al paso 3 o 4.
2. **El ranking filtra, no decide.** Compara las 4–6 mejores familias distintas en una hoja y elige por las letras clave:
   - "a" y "g" de uno o dos pisos.
   - "t" y "l" rectas o con curva al final.
   - Altura de los ascendentes frente a la x.
   - Corte de la "e" y de la "s".
   ```bash
   python3 $V/fuentes.py <img> x0,y0,x1,y1 "texto" $T/f.png "Urbanist:500" "Montserrat:500" ...
   ```
   Puedes probar otras familias con `elegir_fuente.py ... --fuentes "Familia:400,500;Otra:300"`.
3. Si eliges otra distinta de la primera, encájala:
   `python3 $V/ajustar_texto.py "texto" "Familia" peso x0,y0,x1,y1 "#color"`. Imprime el `<text>`.

Casos frecuentes:
- **Palabras con fuentes distintas** en un mismo logo: compara palabra a palabra.
- **Texto recortado por una forma** (p. ej. números dentro de un círculo): su bbox está cortado, así que el ranking no es fiable.
  Elige por la forma de los glifos, encaja usando los bordes que no estén cortados y añade `clip-path`.
- **Texto en curva, inclinado o deformado**: usa `<textPath>` o `transform` si es simple; si no, trázalo.

## 3. Geometría
```bash
python3 $V/geometria.py auto $T/v <id>    # disco, anillo o arco (cortes radiales): imprime <ellipse>/<path>
```
Para formas compuestas (letras personalizadas como un "3" o una "S", flechas, ganchos), combina rectas con cuartos de elipse:
```bash
python3 $V/geometria.py cuadrantes $T/v <id> --centro cx,cy --ang=a0,a1
```
Devuelve los extremos (arriba, derecha, abajo, izquierda) de los bordes exterior e interior. Une cada par de extremos consecutivos con
`A rx,ry 0 0 1` (exterior) o `0 0 0` (interior, recorrido inverso): enlazan con tangente suave.
Los tramos rectos (H/V/L) se miden con `zoom.py` o con perfiles de alfa.

Ejemplo de un "3":
`M23.5,18H159V25.66L88.66,109.24H93.97A74.08,74.35 0 0 1 168.05,183.59A76.8,74.58 0 0 1 91.25,258.17A76.42,69.93 0 0 1 14.86,186.25H30.38A60.67,55.18 0 0 0 91.02,243A61.18,59.78 0 0 0 152.2,183.22A60.44,59.86 0 0 0 91.76,123.36L65.3,122.1V115.04L134.35,33H23.5Z`

Formas especiales: un `<circle>` o `<ellipse>` con `radialGradient` o `linearGradient` usando los colores medidos (el más claro hacia el brillo).

## 4. Trazo (último recurso)
```bash
python3 $V/trazar.py $T/v $T/p.frag --solo 7,8      # o --excluir; ya ajustado para pocos nodos
```

## 5. Ensamblar
Escribe el SVG a mano:
- `viewBox="0 0 W H"` y `<title>`.
- `<defs>` con los degradados y clipPaths.
- Grupos con id (`<g id="textos">`, `<g id="simbolo">`…).
- Los colores exactos de la paleta.

Luego genera las dos versiones:
```bash
python3 $V/incrustar_fuentes.py $T/logo.svg $T/logo-editable.svg   # texto real con las fuentes incrustadas
python3 $V/a_curvas.py $T/logo-editable.svg $T/logo-curvas.svg     # todo curvas cúbicas, sin arcos ni cuadráticas
```

## 6. Verificar
```bash
python3 $V/comparar.py <img> $T/logo-curvas.svg $T/diff.png --zona=x0,y0,x1,y1
node $V/render.js $T/logo-curvas.svg $T/r.png <2W> <2H>    # mira el render final una vez
```
- Geometría y trazo: IoU ≥ 0.98 por zona. Si sale bajo, mira `diff.png` (rojo = sobra, azul = falta).
- Texto: el IoU baja por ser otra fuente. Es normal; júzgalo en el render.

## 7. Entregar
Envía con SendUserFile `logo-curvas.svg` (imprenta, Affinity, Illustrator) y `logo-editable.svg`.
Resume en pocas líneas:
- Qué fuente lleva cada palabra y por qué (las letras clave).
- Qué se hizo con geometría y qué con trazo.
- El total de nodos y lo que sea aproximado.

Ofrece afinar una fuente, preparar un PDF o una versión de un solo color.

## Lecciones aprendidas
- Potrace a 8x con opttolerance baja genera miles de nodos. Usa `trazar.py` (4x, tol 0.6) y solo para lo que no sea texto ni geometría.
- No elijas una sola fuente para todo: compara palabra a palabra y verifica las letras clave, no solo el ranking.
- Las fuentes TrueType son cuadráticas y duplican los nodos en Affinity. `a_curvas.py` las pasa a cúbicas y descompone ñ y tildes.
- Los "círculos" suelen ser óvalos de 1–2 px. El ajuste de elipse lo detecta.
- Números o letras enormes que ninguna fuente encaja (< 0.45) suelen estar dibujados a mano: van a geometría.
