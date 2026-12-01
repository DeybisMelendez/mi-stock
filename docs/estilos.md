# Guía de estilos de Mi Stock

Esta guía explica cómo está organizada la hoja de estilos de la aplicación y cómo
añadir o modificar reglas sin romper el tema oscuro.

> **Cambio importante (2026-12)**: la app **ya no usa Pico CSS**. Todo el
> estilo vive en `static/css/styles.css`, escrito desde cero. El tema es
> **únicamente oscuro** (no hay toggle claro/oscuro).

## 1. Archivos del sistema de estilos

| Archivo | Propósito |
|---|---|
| `static/css/styles.css` | Hoja de estilos de la app (única fuente de estilo). |
| `static/css/styles.css` se enlaza en `templates/layout.html` mediante `{% load static %}` y `{% static 'css/styles.css' %}`. |
| `mistock/settings.py` | Define `STATICFILES_DIRS = [BASE_DIR / "static"]` para que Django sirva el archivo en `runserver`. |

No debe haber `<style>` dentro de las plantillas y no debe haber atributos
`style=""` en el HTML. Todo el estilo vive en `styles.css`.

## 2. Tema oscuro: tokens

Los colores se definen **una sola vez** en `:root` (sección "Tokens" de
`styles.css`) y todo el resto del CSS los consume. Si un color o un valor
aparece dos veces, debe promoverse a token.

```css
:root {
    /* Superficies */
    --bg: #0b0d10;          /* fondo de la app */
    --surface: #12151a;     /* tarjetas, tablas */
    --surface-2: #1a1e25;   /* hover, inputs */
    --surface-3: #232830;   /* elevado, hover de botones */

    /* Texto */
    --text: #e8eaed;
    --text-muted: #9aa3af;
    --text-faint: #6b7280;

    /* Bordes */
    --border: #232830;
    --border-strong: #313845;

    /* Acento y estados */
    --accent: #22c55e;      /* verde: acciones principales */
    --accent-hover: #16a34a;
    --accent-soft: rgba(34, 197, 94, 0.12);
    --info: #38bdf8;  --info-soft: rgba(56, 189, 248, 0.12);
    --warn: #f59e0b;  --warn-soft: rgba(245, 158, 11, 0.12);
    --danger: #ef4444; --danger-soft: rgba(239, 68, 68, 0.12);
    --success: #22c55e; --success-soft: rgba(34, 197, 94, 0.12);

    /* Espaciado */
    --sp-1: 0.25rem; --sp-2: 0.5rem; --sp-3: 0.75rem;
    --sp-4: 1rem; --sp-5: 1.5rem; --sp-6: 2rem; --sp-7: 3rem;

    /* Radios */
    --radius: 10px; --radius-sm: 7px; --radius-lg: 14px; --radius-pill: 999px;

    /* Sombras */
    --shadow-1: 0 1px 2px rgba(0, 0, 0, 0.4);
    --shadow-2: 0 8px 24px rgba(0, 0, 0, 0.45);
    --shadow-3: 0 16px 48px rgba(0, 0, 0, 0.55);

    /* Tipografía */
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, ...;
    --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, ...;

    /* Movimiento */
    --transition: 0.18s ease;
}
```

Para cambiar el color de marca de la app, basta con modificar `--accent` y sus
derivados (`--accent-hover`, `--accent-soft`). **No** hay que redefinir
variables de Pico: ya no se usa Pico.

## 3. Convenciones de nombres

Nomenclatura **BEM-light**:

- **Bloque**: `kpi-card`, `card`, `btn`, `field`, `drawer`, `topbar`, `table`.
- **Elemento**: `kpi-card__title`, `kpi-card__value`, `card__head`, `card__title`.
- **Modificador**: `kpi-card--success`, `btn--primary`, `btn--ghost`,
  `btn--danger`, `alert--warn`, `badge--ok`, `toast--error`.

Reglas:

- Toda regla nueva usa **clases**, nunca IDs (excepto los contenedores de
  Grid.js, cuya id la fija el parámetro `container_id` del parcial
  `includes/grid_table.html`) ni selectores por tag.
- Los modificadores nunca se usan solos: siempre junto al bloque base.
  Ejemplo: `<article class="kpi-card kpi-card--success">`.

## 4. Estructura del archivo `styles.css`

El archivo está organizado en secciones numeradas. Al añadir reglas, ubícalas
en la sección correspondiente:

1. **Tokens** (`:root`).
2. **Reset y base** (`box-sizing`, tipografía, scrollbar, `::selection`).
3. **Tipografía** (utilidades de texto).
4. **Layout** (`.app-shell`, `.container`, grids fluidos).
5. **Iconos** (reset de Material Icons).
6. **Componentes** (bloques reusables).
7. **Formularios** (inputs, labels, errores).
8. **Grid.js** (estilos del DOM que Grid.js inyecta).
9. **Adaptación móvil** (reglas `max-width: 767px` y `480px`).
10. **Preferencias de movimiento** (`prefers-reduced-motion`).

## 5. Catálogo de clases

### 5.1 Layout

| Clase | Uso |
|---|---|
| `.app-shell` | Contenedor raíz (flex column, min-height 100vh). |
| `.app-main` | Zona principal de contenido. |
| `.container` | Contenedor con ancho máximo (1240px) y padding lateral. |
| `.container--narrow` | 480px (login). |
| `.container--mid` | 760px (formularios, detalles). |
| `.grid` | Grid de una columna por defecto. |
| `.grid--cards` | `repeat(auto-fit, minmax(220px, 1fr))` — KPIs. |
| `.grid--charts` | `repeat(auto-fit, minmax(300px, 1fr))` — gráficos. |
| `.grid--panels` | `repeat(auto-fit, minmax(280px, 1fr))` — paneles. |
| `.grid--2` | 2 columnas desde 700px. |
| `.section-stack` | Separador grande entre secciones (`margin-bottom: 2rem`). |
| `.page-header` | Cabecera de página: título + acción, con `space-between`. |
| `.page-header__sub` | Subtítulo bajo el título. |
| `.page-title` / `.section-title` | Títulos de página / de sección. |
| `.d-flex`, `.flex-wrap`, `.flex-between`, `.flex-1` | Utilidades flex. |
| `.gap-1` … `.gap-4` | `gap` de 0.25 / 0.5 / 0.75 / 1 rem. |
| `.m-0`, `.mt-1` … `.mt-4`, `.mb-0`, `.mb-3` | Márgenes. |
| `.stack-sm`, `.stack-md`, `.stack-lg` | `margin-bottom` de 1 / 2 / 3 rem. |
| `.hidden` | `display: none !important`. |
| `.d-inline` | `display: inline`. |

### 5.2 Tipografía

| Clase | Uso |
|---|---|
| `.text-muted` / `.text-faint` | Texto secundario / terciario. |
| `.text-success` / `.text-error` / `.text-warning` / `.text-info` | Colores de estado. |
| `.text-end` / `.text-start` / `.text-center` | Alineación. |
| `.text-small` | Tamaño 0.875rem. |
| `.text-nowrap` | Sin salto de línea. |
| `.text-num` | Cifras tabulares (columnas numéricas). |
| `.text-mono` | Fuente monoespaciada. |

### 5.3 Iconos

Material Icons se carga desde el CDN en `layout.html`. Para usarlo:

```html
<i class="material-icons">inventory_2</i>
<i class="material-icons material-icons--sm icon--gap-md">add</i>
```

- `.material-icons` — glifo base (tamaño 1.25rem).
- `.material-icons--sm` — 1rem.
- `.material-icons--lg` — 2rem.
- `.icon` — alias de `.material-icons` (se conserva por compatibilidad).
- `.icon--gap-sm` / `.icon--gap-md` — margen derecho de 4px / 8px.
- `.icon--lg` — 2.75rem con opacidad 0.25 (placeholders).
- `.icon-link` — quita el subrayado.
- `.icon-btn` — botón que solo contiene un icono (reset de estilos nativos).
- `.icon-btn--danger` — variante destructiva (eliminar). El color de
  peligro solo aparece al pasar el ratón o al enfocar: la fila no debe
  gritar "peligro". El `outline` del `:focus-visible` también usa
  `--danger`.

### 5.4 Botones

```html
<a href="..." class="btn btn--primary"><i class="material-icons material-icons--sm icon--gap-sm">add</i> Nuevo</a>
<button type="submit" class="btn btn--primary">Guardar</button>
<a href="..." class="btn btn--ghost">Cancelar</a>
<button class="btn btn--danger">Anular</button>
<button class="btn btn--icon" aria-label="Cerrar"><i class="material-icons">close</i></button>
```

| Modificador | Aspecto |
|---|---|
| `.btn--primary` | Verde de acento, texto oscuro. |
| `.btn--ghost` | Transparente, borde sutil. |
| `.btn--danger` | Contorno rojo (acciones destructivas). |
| `.btn--icon` | Cuadrado de 36×36, solo icono. |
| `.btn--block` | Ancho completo. |
| `.btn--sm` | Versión compacta. |

### 5.5 Navegación

| Clase | Uso |
|---|---|
| `.topbar` | Barra superior fija (`sticky`, fondo translúcido con `blur`). |
| `.topbar__inner` | Contenido de la barra (altura 56px). |
| `.topbar__brand` / `.topbar__mark` | Logo y marca. |
| `.topbar__actions` | Acciones a la derecha. |
| `.topbar__avatar` | Avatar circular con la inicial del usuario. |
| `.drawer` | Panel lateral off-canvas (`translateX(-100%)` → `.is-open`). |
| `.drawer__head` / `.drawer__title` / `.drawer__list` / `.drawer__section` / `.drawer__divider` | Piezas del menú. |
| `.backdrop` | Overlay del drawer (`.is-open`). |

### 5.6 Tarjetas

| Clase | Uso |
|---|---|
| `.card` | Superficie con borde y sombra. |
| `.card--flush` | Sin padding. |
| `.card--table` | Contenedor de tabla (padding reducido). |
| `.card--form` / `.card--form-wide` | Contenedor de formulario. |
| `.card__head` / `.card__title` / `.card__body` | Piezas de la tarjeta. |

### 5.7 KPIs

```html
<article class="kpi-card kpi-card--success">
  <h2 class="kpi-card__title">Ganancia Neta del Mes</h2>
  <p class="kpi-card__value">C$ 12,500.00</p>
  <footer class="kpi-card__footer"><span>Margen neto: 12.5%</span></footer>
</article>
```

Modificadores: `kpi-card--primary` (por defecto), `--secondary` (azul),
`--success` (verde), `--danger` (rojo). El color se aplica como barra lateral
izquierda mediante `::before`.

### 5.8 Tablas

| Clase | Uso |
|---|---|
| `.table` | Tabla estándar. |
| `.table--striped` | Filas alternas con fondo tenue. |
| `.table-wrap` | Wrapper con scroll horizontal (obligatorio para tablas anchas). |
| `.lines-table` | Tabla del formset de facturas (se convierte en cards en móvil). |
| `.lines-total` | Celdas de total (cifras tabulares). |
| `.lines-hint` | Texto auxiliar bajo un input (sugerencia de precio). |

#### Anchos de columna de Grid.js

Las tablas de los listados se dimensionan solas: el navegador reparte
el ancho según el contenido real de cada columna.

| Regla | Uso |
|---|---|
| `.gridjs-table { table-layout: auto }` | Reparto dinámico. **Requiere** que Grid.js no escriba `width`/`min-width` inline en los `<th>`: por eso el parcial crea la tabla con `autoWidth: false`. |
| `.gridjs-table thead th { white-space: normal }` | El encabezado puede partirse en dos líneas. Con `nowrap`, un encabezado largo ("Costo Promedio") fijaba el ancho de la columna (140px) aunque el dato midiera 46px. |
| `.gridjs-table tbody td { overflow-wrap: break-word }` | Palabras largas sin espacios (URLs, códigos) no desbordan la celda. |
| `.card--table .gridjs-table { min-width: 560px }` | Solo en móvil (`max-width: 767px`). Sin este mínimo, `table-layout: auto` encogería la tabla para que cabiera en la pantalla y las columnas quedarían ilegibles; es preferible el scroll horizontal (`.gridjs-wrapper` ya lo tiene). |

#### Celdas multilínea (`.cell--multiline`)

| Clase | Uso |
|---|---|
| `.cell--multiline` | Envoltura de las celdas cuya columna está marcada como multilínea. Aplica `white-space: pre-line` para respetar los saltos de línea del texto. La usa la columna "Productos" de los listados de compras y ventas, donde cada item de la factura va en su propia línea. |

```html
<td class="gridjs-td">
  <span class="cell--multiline">32 × Hanayamas
4 × Lubricante Qiyi M-Lube</span>
</td>
```

#### Acciones de fila (`.row-actions`)

La última celda de las tablas de Grid.js agrupa los iconos de acción
de cada fila.

| Clase | Uso |
|---|---|
| `.row-actions` | Contenedor `inline-flex` de los iconos de acción. `flex-wrap: wrap` para que en pantallas estrechas bajen a otra línea en vez de desbordar. |
| `.row-actions .icon-btn` | Los botones de acción tienen un área clickeable de 28×28px en escritorio (el glifo mide 16px). En móvil (`max-width: 767px`) crecen a 40×40px. |
| `.row-actions__sep` | Separador vertical de 1×18px que precede a la acción destructiva, para que "Eliminar" no se confunda con la navegación. |

```html
<span class="row-actions">
  <a class="icon-btn" title="Ver"><i class="material-icons material-icons--sm">visibility</i></a>
  <a class="icon-btn" title="Editar"><i class="material-icons material-icons--sm">edit</i></a>
  <span class="row-actions__sep" aria-hidden="true"></span>
  <form method="post" action="/cliente/3/delete/" data-confirm="¿Eliminar el cliente?">
    <button type="submit" class="icon-btn icon-btn--danger" title="Eliminar">
      <i class="material-icons material-icons--sm">delete</i>
    </button>
  </form>
</span>
```

> Los formularios de acción son `<form>` anidados dentro de la celda
> (Grid.js los genera desde JS). El CSS los deja en `display: inline`
> para que no se partan en dos líneas.

### 5.9 Tabs y segmentos

```html
<nav class="tabs" data-tabs role="tablist">
  <button type="button" class="tab is-active" data-tab="mes" role="tab">Mes</button>
</nav>
```

| Clase | Uso |
|---|---|
| `.tabs` | Contenedor de pestañas con borde inferior. |
| `.tab` | Pestaña; `.is-active` marca la activa (borde de acento). |
| `.segmented` | Grupo de enlaces tipo pills (navegación de períodos). |

### 5.10 Badges, alertas y toasts

| Clase | Uso |
|---|---|
| `.badge` + `--ok` / `--muted` / `--warn` / `--danger` / `--info` / `--accent` | Etiquetas de estado. |
| `.alert` + `--danger` / `--warn` / `--success` / `--info` | Bloques de mensaje en la página. |
| `.alert__icon` | Icono del alert (hereda el color). |
| `.toast-stack` | Contenedor `position: fixed` de los popups de mensajes. Apila los toasts arriba a la derecha (escritorio) o a todo el ancho (móvil). No intercepta clics (`pointer-events: none`); los toasts individuales sí. |
| `.toast` + `--success` / `--error` / `--warning` | Popup de mensaje de Django. Flota sobre el contenido (no ocupa espacio en el flujo). |
| `.toast.is-leaving` | Estado de salida: el JS lo añade antes de quitar el elemento (animación `toast-out`). |
| `.toast__text` / `.toast__close` | Piezas del toast. |

### 5.11 Formularios

```html
<div class="field">
  <label for="id_name">Nombre</label>
  <input type="text" name="name" id="id_name">
  <small class="field__help">Texto de ayuda</small>
  <ul class="field__errors"><li class="field__error">Required</li></ul>
</div>
```

| Clase | Uso |
|---|---|
| `.field` | Campo de formulario (label + control). |
| `.check-field` | Campo de checkbox: input y label en línea. |
| `.field__help` / `.field__error` / `.field__errors` | Ayuda y errores. |
| `.form-grid` / `.form-grid--2` | Rejilla de campos (2 columnas desde 620px). |
| `.form-actions` | Fila de botones al pie del form (con borde superior). |
| `.form-errors` | Bloque de errores generales del formulario. |

Los inputs, selects y textareas se estilizan por tipo (no por clase) para que
todos los formularios hereden el estilo sin configuración extra. El `select`
usa una flecha SVG en línea (data URI) y `select[multiple]` usa
`color-scheme: dark`.

### 5.12 Listas de datos

| Clase | Uso |
|---|---|
| `.info-list` | Lista `<dl>` con etiquetas y valores. |
| `.info-list__subhead` | Subtítulo dentro de la lista. |
| `.info-grid-2` | Dos listas lado a lado desde 600px. |

### 5.13 Formset de facturas (cards en móvil)

```html
<table class="lines-table">
  <tr class="item-row">
    <td data-label="Producto">{{ f.product }}</td>
    <td data-label="Cantidad">{{ f.quantity }}</td>
  </tr>
</table>
```

En `max-width: 767px` la tabla se reescribe: `thead` oculto, cada `tr` es una
tarjeta y cada `td` usa `::before { content: attr(data-label) }` como etiqueta.

Reglas clave del bloque móvil (ver la sección 9 de `styles.css`):

| Regla | Motivo |
|---|---|
| `td { display: flex; flex-wrap: wrap; }` | Permite que un segundo control (el hint de precio) baje a la línea siguiente en vez de desbordar. |
| `td { width: 100%; }` | Sin esto la celda **colapsa** al contenido: el `tr` es un bloque al 100%, pero la `td` convertida en flex container se encoge y el botón ✕ se queda pegado a la etiqueta. |
| `td > select, td > input { flex: 1 1 0; width: auto; min-width: 0; max-width: 62%; }` | `width: auto` + `flex-basis: 0` son necesarios: la regla global de inputs (`width: 100%`) vencía al `max-width` y el control se comía toda la fila. |
| `td > .lines-hint { flex: 1 1 100%; text-align: right; }` | El hint de precio sugerido (solo en ventas) va **debajo** del input, no al lado. |
| `td > .lines-total { flex: 0 0 auto; }` | El subtotal se mantiene a la derecha, con su ancho natural. |
| `td.lines-col-remove > .lines-remove { flex: 0 0 auto; margin-left: auto; width: 40px; height: 40px; }` | El botón ✕ queda pegado al borde derecho de la tarjeta y con un tap target de 40px. |

> **Por qué el formset de ventas necesitaba un ajuste extra**: la celda de
> "Precio" (solo en ventas) contiene **dos** elementos — el input y el
> `<small class="lines-hint">` con la sugerencia. Sin `flex-wrap: wrap` y
> sin `flex-basis: 0` en los controles, el hint se salía de la tarjeta y
> desalineaba la fila. La celda de "Costo" (compras) solo tiene un input, por
> eso nunca se notó.

### 5.13.1 Botón de quitar línea y aviso de factura vacía

| Clase | Uso |
|---|---|
| `.lines-col-remove` | Columna de la última celda de `.lines-table` (botón ✕). En escritorio se estrecha al ancho del botón (`width: 1%`) y alinea a la derecha. |
| `.lines-remove` | Botón de icono (Material Icons `close`) que quita la línea de la factura. 32×32px en escritorio, 40×40px en móvil. Transparente por defecto; al pasar el ratón toma fondo rojo suave (`--danger-soft`) y borde/texto `--danger`. |
| `.lines-empty` | Aviso centrado que aparece cuando la factura se queda sin líneas ("Agrega al menos un producto a la factura"). Se muestra y oculta con la clase utilitaria `.hidden`. |

```html
<td data-label="Eliminar" class="lines-col-remove">
  <button type="button" class="lines-remove" data-lines-remove
          aria-label="Quitar esta línea" title="Quitar esta línea">
    <i class="material-icons material-icons--sm">close</i>
  </button>
</td>
```

### 5.14 Otros

| Clase | Uso |
|---|---|
| `.empty-state` | Estado vacío (icono + mensaje). |
| `.filter-bar` + `.filter-bar__label` | Barra de filtro por etiqueta. |
| `.segmented` | Navegación de períodos. |
| `.result-row` + `--total` + `.result-row__label` / `__value` / `__pct` | Estado de resultados. |
| `.chart-box` | Contenedor de alto fijo para los canvas de Chart.js. |
| `.thumb-sm` / `.thumb-md` / `.thumb-grid` / `.thumb-btn` | Miniaturas de producto. |
| `.thumb-btn.is-active` | Miniatura seleccionada en la galería. |
| `.badge--*` | Ver 5.10. |
| `.product-detail-layout` / `__media` / `__hero` / `__info` | Detalle de producto. |
| `.product-description` | Estilo del HTML generado por `markdown_safe`. |
| `.estado-activa` / `.estado-anulada` | Estado de una factura. |
| `.summary-toggle` | `<summary>` estilizado (con flecha rotatoria). |
| `.login-title` | Título del login. |
| `.photo-list` / `.photo-row` / `.photo-row__thumb` | Formset de fotos de producto. |

## 6. Cómo añadir un componente nuevo

1. **Define el bloque** en `styles.css` dentro de la sección "Componentes",
   usando nomenclatura BEM-light.

   ```css
   .mi-card {
       padding: var(--sp-4);
       border-radius: var(--radius);
       background: var(--surface);
   }
   ```

2. **Si el valor se repite**, promuévelo a token en la sección "Tokens".

3. **Documenta la clase** en la sección 5 de este archivo (catálogo): propósito,
   ejemplo de HTML, modificadores disponibles.

4. **Úsala en la plantilla** con `class="…"`. Nunca con `style=""`.

## 7. Anti-patrones (NO hacer)

- ❌ `style="color: red"` en cualquier plantilla.
- ❌ `<style>…</style>` dentro de una plantilla.
- ❌ `!important` salvo `.hidden` y las reglas de Chart.js que necesitan
  pisar estilos inline (`width`/`height` del canvas).
- ❌ Selectores por tag para componentes (`p { … }`, `table { … }`).
  La excepción son los estilos base de inputs/selects/textarea, que se
  aplican por tipo para que hereden el tema sin configuración.
- ❌ Colores literales fuera de `:root` (usa tokens).
- ❌ Reintroducir Pico CSS u otra hoja de estilos de terceros.

## 8. Cambio en `settings.py`

`STATICFILES_DIRS = [BASE_DIR / "static"]` es necesario para que
`{% static 'css/styles.css' %}` funcione en `runserver`. `STATIC_ROOT`
(`staticfiles/`) sigue listo para `collectstatic` en producción.
