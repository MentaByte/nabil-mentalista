---
name: vectorizar
description: Vectoriza un logo o imagen plana (PNG/JPG) a SVG limpio con pocos nodos - geometría real para arcos y círculos, texto real con la fuente Google más parecida, degradados y recortes - y entrega versión editable y versión en curvas. Úsala cuando el usuario diga /vectorizar o pida vectorizar, redibujar o pasar a SVG/curvas un logo.
---

# /vectorizar

Filosofía: **reconstruir, no calcar**. El resultado debe parecer hecho por un diseñador:
arcos y círculos como geometría (elipses, rectas), texto como fuente real, y potrace solo
como último recurso. Pocos nodos, curvas suaves, capas con nombre.

Scripts en `.claude/skills/vectorizar/scripts/` (en adelante `$V`). Trabaja en el scratchpad (`$T`).
Imprimen resúmenes cortos: **no leas los .py**, úsalos. Coordenadas = píxeles del original, y hacia abajo.

## 0. Preparación (una vez por sesión)
```bash
pip install -q potracer fonttools brotli uharfbuzz 2>/dev/null
```
Necesita `node` + `playwright` (preinstalados) y acceso a fonts.googleapis.com.

## 1. Analizar
```bash
python3 $V/analizar.py <img> $T/v
```
Imprime la paleta y los componentes (id, color, área, bbox, `forma` = arco/anillo/disco si encaja con rms en px, `degradado`).
Mira **una vez** `$T/v/analisis.png` (los ids en rojo). Para detalles: `python3 $V/zoom.py <img> x0 y0 x1 y1 $T/z.png`.

Clasifica cada componente en uno de estos grupos:
- **Geométrico** (marcado arco/anillo/disco) → paso 2.
- **Texto** (letras: varios componentes pequeños alineados) → paso 3.
- **Forma especial** (círculo con degradado, insignia, etc.) → construirla a mano: `<circle>` o `<ellipse>` + `radialGradient`/`linearGradient` con los colores medidos (el más claro hacia el brillo). Si en el original algo queda **recortado** por la forma (p. ej. números dentro de un círculo), usa `clipPath` con la misma forma.
- **Resto** → paso 2b (potrace).

## 2. Geometría
```bash
python3 $V/geometria.py auto $T/v <id>          # imprime <path>/<ellipse> listo (arcos con cortes radiales)
```
Formas compuestas (un "3", "5", "S", "J"...): rectas + curvas. Para la parte curva:
```bash
python3 $V/geometria.py cuadrantes $T/v <id> --centro cx,cy --ang=a0,a1
```
Devuelve los puntos extremos (arriba/derecha/abajo/izquierda) de los bordes exterior e interior.
Cada par de extremos consecutivos es un cuarto de elipse `A rx,ry 0 0 1` (exterior) o `0 0 0`
(interior, recorrido inverso); enlazan con tangente suave. Compón el path a mano con H/V/L para
barras y diagonales: mide los bordes rectos con `zoom.py` o con perfiles de alfa por filas/columnas.
Ejemplo real (un "3"):
`M23.5,18H159V25.66L88.66,109.24H93.97A74.08,74.35 0 0 1 168.05,183.59A76.8,74.58 0 0 1 91.25,258.17A76.42,69.93 0 0 1 14.86,186.25H30.38A60.67,55.18 0 0 0 91.02,243A61.18,59.78 0 0 0 152.2,183.22A60.44,59.86 0 0 0 91.76,123.36L65.3,122.1V115.04L134.35,33H23.5Z`

**2b. Potrace (respaldo)**: `python3 $V/trazar.py $T/v $T/p.frag --solo 7,8` (o `--excluir`). Ya usa ajustes para pocos nodos.

## 3. Texto
1. Haz zoom a cada palabra y **fíjate en los detalles diferenciales**: "a" y "g" de 1 o 2 pisos, si "t" y "l" acaban rectas o con curva, la altura de los ascendentes frente a la x, el ancho, los remates y el corte de la "e". **Cada palabra puede llevar una fuente distinta**, y los números también.
2. Compara 4–8 candidatas de Google Fonts en una sola hoja:
   ```bash
   python3 $V/fuentes.py <img> x0,y0,x1,y1 "dental" $T/f.png "Urbanist:500" "Questrial:400" "Jost:400" "Outfit:400"
   ```
   Referencias: geométricas tipo Century Gothic → Urbanist, Questrial, Didact Gothic, Outfit, Jost.
   Redondeadas → Comfortaa, Quicksand, Varela Round, Nunito. Humanistas/neutras → Montserrat,
   Poppins, Raleway, Lexend, Mulish. Números redondos con el lazo inferior del 8 mayor → Comfortaa.
3. Encaja cada palabra en su caja de tinta (la unión de los bbox de sus componentes, con tildes):
   ```bash
   python3 $V/ajustar_texto.py "dental" "Urbanist" 500 277,180,486,238 "#094061"
   ```
   Imprime el `<text>` con size, letter-spacing, x, y. Para texto recortado por una forma, añade `clip-path="url(#...)"`.

## 4. Ensamblar
Escribe el SVG a mano con `viewBox="0 0 W H"`, `<title>`, `<defs>` (degradados, clipPaths) y
grupos con id (`<g id="numero-30">`, `<g id="textos">`...). Colores exactos de la paleta.
Luego:
```bash
python3 $V/incrustar_fuentes.py $T/logo.svg $T/logo-editable.svg   # texto real + fuentes incrustadas
python3 $V/a_curvas.py $T/logo-editable.svg $T/logo-curvas.svg     # todo curvas cúbicas, sin arcos ni Q
```

## 5. Verificar (obligatorio, barato)
```bash
python3 $V/comparar.py <img> $T/logo-curvas.svg $T/diff.png [--zona=x0,y0,x1,y1]
```
IoU por zona: geometría/potrace ≥ 0.98. En el texto el IoU baja (0.85–0.9) por ser otra fuente:
es normal, así que juzga el texto viendo el render, no el IoU. Mira `diff.png` (rojo = sobra, azul = falta) solo si
el IoU de una forma geométrica sale bajo. Haz un render final y míralo una vez:
`node $V/render.js $T/logo-curvas.svg $T/r.png <2W> <2H>`.

## 6. Entregar
Envía con SendUserFile **logo-curvas.svg** (para imprenta, Affinity o Illustrator) y **logo-editable.svg** (texto
editable; para editarlo hay que instalar las fuentes). Resume en pocas líneas: qué fuente lleva cada palabra
y por qué, qué se reconstruyó con geometría, el total de nodos y lo que sea aproximado. Ofrece un PDF
o ajustar una fuente si no convence.

## Errores que ya cometimos (evítalos)
- Potrace a 8x con opttolerance baja → miles de nodos. Usa geometría o `trazar.py` (4x, tol 0.6).
- potracer invierte el bitmap: `trazar.py` ya lo corrige.
- Elegir una sola fuente para todo el logo: compara palabra a palabra.
- Fuentes TrueType = cuadráticas → doble de nodos en Affinity: `a_curvas.py` las pasa a cúbicas y descompone ñ/tildes.
- Asumir círculos perfectos: el ajuste de elipse detecta óvalos de 1–2 px.
- `measureText` de canvas redondea a píxeles: `ajustar_texto` mide píxeles dibujados a 8x.
