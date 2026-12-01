# Frontend

Documentación del frontend: stack, plantillas, módulos JS y convenciones.
Para la guía de CSS, ver [`docs/estilos.md`](estilos.md).

> **Cambio importante (2026-12)**: el frontend se reescribió desde cero.
> **Ya no se usa Pico CSS ni AlpineJS.** El tema es **únicamente oscuro**
> (no hay toggle claro/oscuro). Se mantienen **Grid.js** (tablas) y
> **Chart.js** (gráficos del dashboard), y **Material Icons** como fuente de
> iconos.

## Stack (todo por CDN, sin build)

| Tecnología | Carga | Propósito |
|---|---|---|
| [Material Icons](https://fonts.google.com/icons) | `templates/layout.html` | Iconografía |
| [Grid.js](https://gridjs.io/) | `templates/layout.html` | Tablas con búsqueda, orden y paginación |
| [Chart.js](https://www.chartjs.org/) | `templates/home.html` (solo aquí) | Gráficos del dashboard |

**El CSS es propio**: `static/css/styles.css` (sin Pico ni frameworks).

**El JS es vanilla**: `static/js/app.js` (sin AlpineJS ni frameworks).

**No hay**:

- `package.json`.
- Node modules.
- Pipelines de build (`npm run dev`, `vite build`, etc.).
- Archivos en `static/` excepto `static/css/styles.css`, `static/js/app.js` y
  la carpeta `media/` con fotos subidas.

## Estructura de `templates/`

```
templates/
├── layout.html              # Layout base: topbar, drawer, CDN
├── includes/
│   ├── grid_table.html      # Parcial: tabla Grid.js parametrizable
│   ├── tag_filter.html      # Parcial: barra de filtro por etiqueta
│   ├── period_nav.html      # Parcial: navegación de períodos de reportes
│   ├── field.html           # Parcial: render de un campo de formulario
│   └── messages.html        # Parcial: mensajes Django descartables
├── product_list.html        # Lista de productos (tabs + filtro etiqueta)
├── category_list.html       # Listas de catálogos (category, tag, etc.)
├── customer_list.html
├── expensecategory_list.html
├── otherincomecategory_list.html
├── expense_list.html
├── otherincome_list.html
├── purchase_list.html       # Lista de facturas de compra
├── sale_list.html           # Lista de facturas de venta
├── category_form.html       # Form de categoría (patrón de los 7 forms simples)
├── tag_form.html            # (tag, customer, expensecategory,
├── customer_form.html       #  otherincomecategory, expense y
├── expensecategory_form.html    #  otherincome tienen su propio form)
├── otherincomecategory_form.html
├── expense_form.html
├── otherincome_form.html
├── product_form.html        # Producto + formset de fotos
├── invoice_form.html        # Factura compra/venta + formset + subtotales
├── product_detail.html      # Detalle de producto con galería
├── invoice_detail.html      # Detalle de factura
├── customer_detail.html     # Detalle de cliente + sus facturas
├── category_detail.html     # Detalle de categoría + sus productos
├── tag_detail.html          # Detalle de etiqueta + sus productos
├── expensecategory_detail.html    # Detalle de categoría de gasto
├── otherincomecategory_detail.html # Detalle de categoría de otro ingreso
├── expense_detail.html      # Detalle de gasto
├── otherincome_detail.html  # Detalle de otro ingreso
├── home.html                # Dashboard con KPIs y Chart.js
├── month_result.html        # Estado de resultados mensual
├── top_products.html        # Reporte: productos más vendidos
├── sales_by_department.html # Reporte: ventas por departamento
├── sales_by_tag.html        # Reporte: ventas por etiqueta
├── user_profile.html        # Perfil de usuario + logout
├── import_form.html         # Subida de archivo de respaldo
└── registration/
    └── login.html           # Login estándar
```

> **Convención**: cada modelo CRUD simple tiene su par
> `<m>_list.html` + `<m>_form.html` y cada vista su template propio.
> Lo mecánico (Grid.js, filtro de etiquetas, navegación de períodos, render
> de campos) vive en parciales bajo `includes/` para no duplicar JS ni markup.

## Layout base (`layout.html`)

Estructura:

```
body
└── .app-shell
    ├── header.topbar          (fija, sticky)
    │   ├── .topbar__brand     (logo + "Mi Stock")
    │   └── .topbar__actions   (icono Home + avatar de usuario)
    ├── aside.drawer           (menú lateral off-canvas)
    └── main.app-main
        ├── includes/messages.html
        └── {% block content %}
```

- La **topbar** es fija (`position: sticky`) con fondo translúcido y
  `backdrop-filter: blur(12px)`. A la izquierda tiene el botón hamburguesa
  (`data-drawer-toggle`) y la marca; a la derecha, un acceso a Home y el
  avatar con la inicial del usuario.
- El **drawer** (`data-drawer`) es un panel lateral de 288px que entra con
  `translateX(-100%)` → `translateX(0)` al añadir `.is-open`. En móvil
  (`max-width: 767px`) ocupa el 100% del ancho. Se acompaña de un
  `.backdrop` (`data-drawer-backdrop`) con desenfoque.
- El menú conserva las secciones **Catálogo / Operaciones / Reportes /
  Cuenta / Datos**.
- Se mantiene un `<input type="hidden" id="csrf-token">` para que el parcial
  `includes/grid_table.html` construya sus mini-forms POST de acciones.
- El `{% block scripts %}` permite añadir scripts por página (lo usa
  `home.html` para Chart.js).
- El `{% block title %}` personaliza el `<title>`.

## JavaScript vanilla (`static/js/app.js`)

Un único archivo, cargado con `defer` desde `layout.html`. Cada módulo se
auto-inicializa a partir de atributos `data-*`, es **idempotente** (se puede
reejecutar sin duplicar listeners) y expone `window.MiStock` con
`init()` y `money()`.

| Módulo | Atributos | Qué hace |
|---|---|---|
| **drawer** | `data-drawer`, `data-drawer-toggle`, `data-drawer-close`, `data-drawer-backdrop` | Abre/cierra el menú lateral. Cierra con `Esc` o con el backdrop; bloquea el scroll del body; mueve el foco. |
| **tabs** | `data-tabs`, `data-tab="clave"`, `data-tab-panel="clave"`, `data-tabs-url="true"`, `data-tabs-scope` | Alterna paneles. Con `data-tabs-url` sincroniza el estado con `?tab=`. `data-tabs-scope` delimita el ámbito de los paneles (por defecto, el padre del nav). |
| **gallery** | `data-gallery`, `data-gallery-main`, `data-gallery-thumb`, `data-gallery-src` | Cambia la imagen principal al pulsar una miniatura. |
| **dismiss** | `data-dismiss`, `data-dismiss-close`, `data-toast-stack` | Popups de mensajes: cierre manual con el botón "✕" y cierre automático de los mensajes no críticos. |
| **autosubmit** | `data-autosubmit` | Envía el formulario al cambiar un `<select>` (filtro por etiqueta). |
| **lines** | `data-lines`, `data-lines-kind`, `data-lines-prefix`, `data-lines-body`, `data-lines-source`, `data-lines-add`, `data-lines-remove`, `data-lines-subtotal`, `data-lines-hint`, `data-lines-total`, `data-lines-empty` | Formset de líneas de factura: autofill de precio, subtotales por línea, total general y quitar líneas. |
| **photos** | `data-photos`, `data-photos-prefix`, `data-photos-body`, `data-photos-source`, `data-photos-add` | Formset de fotos de producto: clona filas y actualiza `TOTAL_FORMS`. |

### Detalles del módulo `lines`

- Los precios, costos y stocks se leen de bloques
  `<script type="application/json" id="ms-prices|ms-costs|ms-stocks">`
  generados con la etiqueta de plantilla `json_script` (ver
  [`formularios.md`](formularios.md)). El template **no** construye el JSON a
  mano.
- Al seleccionar un producto se **autofillea** el precio (en ventas) y se
  muestra el hint `Sugerido: C$ X.XX (stock: N)`. El usuario puede sobrescribir
  el precio después.
- `TOTAL_FORMS` se localiza por el prefijo del formset
  (`data-lines-prefix` → `id_<prefix>-TOTAL_FORMS`).
- La fila nueva se clona del `<template data-lines-source>`; como el contenido
  de un `<template>` vive en `.content`, el clon se hace con el helper
  `templateRow()`.
- **Quitar una línea** (`data-lines-remove`): el listener está
  **delegado** en el `tbody` para que funcione también con las filas
  clonadas. Al pulsar el botón **✕**:
  1. Se elimina el `<tr>` del DOM.
  2. Se **renumeran** los inputs de las filas restantes (`name` e
     `id`) para que sus índices sigan contiguos (`items-0`,
     `items-1`, …). Django exige índices contiguos en el formset: un
     hueco invalidaría el `ManagementForm`.
  3. Se ajusta `TOTAL_FORMS` al número de filas restantes.
  4. Se reconstruye el snapshot y se recalculan subtotales y total.
- Cuando no queda ninguna fila se muestra el aviso `data-lines-empty`
  ("Agrega al menos un producto a la factura"), que se oculta en
  cuanto se agrega una línea.

> Las facturas no se editan (hay que anular y crear una nueva), así
> que el campo `DELETE` **no** se renderiza: quitar la línea es una
> operación de cliente. Las líneas sin producto se descartan en el
> servidor con `LineItemFormSet` (ver
> [`formularios.md`](formularios.md#por-qué-hace-falta-lineitemformset)).

### Reglas para el JS

- Nada de frameworks. Funciones puras y listeners directos.
- Todo módulo debe ser idempotente: marcar el elemento con un flag
  (`dataset.xReady === "1"`) antes de registrar listeners.
- Sin variables globales salvo `window.MiStock`.
- Comentarios y documentación en español.

## Parciales reutilizables (`includes/`)

### `grid_table.html` — Tabla Grid.js

Monta una tabla Grid.js (búsqueda, paginación de 25, orden con iconos
Material, idioma español). Se incluye con `{% include ... with ... only %}`:

| Parámetro | Descripción |
|---|---|
| `container_id` | id único del `<div>` contenedor (una página puede tener varias tablas) |
| `headers_json` | JSON array con los encabezados |
| `data_json` | JSON array de filas (arrays de strings; ver "Celdas ordenables" para celdas numéricas) |
| `sort_values_json` | (opcional) JSON array paralelo a `data_json` con valores numéricos de ordenamiento. Si se omite o queda `[]`, todas las columnas se ordenan lexicográficamente. Ver "Celdas ordenables". |
| `no_actions` | pasar `True` para tablas de solo lectura (reportes) |
| `empty_message` | mensaje cuando no hay registros |
| `multiline_columns` | (opcional) lista de índices de columnas cuyas celdas respetan los saltos de línea del texto. Ver "Columnas multilínea". |

**Anchos de columna dinámicos**: la tabla se dimensiona sola. El
parcial se crea con `autoWidth: false` para que Grid.js **no** mida el
contenido ni escriba `width`/`min-width` inline en cada `<th>`, y el
CSS usa `table-layout: auto` para que el navegador reparta el espacio
según el contenido real de cada columna.

> **Por qué `autoWidth: false`.** Con la opción por defecto
> (`autoWidth: true`), Grid.js mide las celdas y escribe
> `min-width: 140px; width: 140px` inline en el encabezado, calculados
> a partir del **largo del texto del encabezado**, no del contenido.
> Como los estilos inline ganan sobre el CSS, `table-layout: auto` no
> podía reducirlos: una columna como "Costo Promedio" ocupaba 140px
> aunque sus datos midieran 46px, y la tabla se desbordaba con scroll
> horizontal. Sin los anchos inline, el navegador reparte el ancho y la
> tabla cabe en el contenedor.
>
> La **columna de acciones** sí conserva un `width` explícito (calculado
> según el número de iconos): es la única que necesita un ancho
> conocido, porque sus botones no deben partirse en varias líneas.

**Celda de acciones**: si la tabla tiene acciones (default), la última celda
de cada fila es un objeto (o string JSON) con las URLs a renderizar como
iconos:

```json
{
  "detail": "/customer/3/",
  "edit": "/customer/3/edit/",
  "toggle": "/customer/3/toggle-active/",
  "active": false,
  "delete": "/customer/3/delete/",
  "confirm": "¿Eliminar el cliente \"Juan Pérez\"?",
  "next": "/customer/?tag=2"
}
```

El parcial soporta los siguientes tipos de acción:

- `detail` → `<a>` con icono `visibility` (Ver).
- `edit` → `<a>` con icono `edit` (Editar).
- `toggle` → mini-form POST con icono `toggle_on`/`toggle_off`
  (Activar/Desactivar), leyendo el token CSRF del input
  `<input id="csrf-token">` que el layout base `layout.html` añade
  (dentro del bloque `{% if user.is_authenticated %}`, por lo que
  solo aparece para sesiones autenticadas) y preservando `next`.
- `delete` → mini-form POST con icono `delete` (Eliminar), en rojo al
  pasar el ratón. Va precedido de un separador vertical
  (`.row-actions__sep`) para que no se confunda con la navegación.

Claves auxiliares:

- `active` → booleano con el estado actual; elige el icono del `toggle`.
- `confirm` → texto de la confirmación (`window.confirm`) que se pide
  **antes de eliminar**. Se aplica al mini-form de `delete`.
- `toggle_confirm` → texto de la confirmación del `toggle`.
- `next` → URL a la que se vuelve tras el POST. Las vistas la rellenan
  con `request.get_full_path()` para preservar filtros (`?tag=`) y
  pestañas (`?tab=`).

> **Por qué la confirmación usa delegación de eventos.** Grid.js
> reconstruye las celdas al ordenar o paginar, clonando el nodo del
> `formatter`. Un `addEventListener` directo al mini-form se pierde en
> el clonado (el atributo `data-confirm` sí sobrevive), así que la
> confirmación **no se dispararía**. La solución es un único listener
> `submit` delegado sobre el contenedor del grid, que busca el
> `data-confirm` del formulario que originó el evento.

> **Ancho de la columna de acciones.** El parcial calcula el ancho
> mínimo necesario a partir de la fila con más acciones (32px por
> icono + separación, más 12px si hay separador) y lo pasa a Grid.js
> como `width`/`minWidth` de esa columna. Sin esto, Grid.js deja la
> columna demasiado estrecha y los botones se parten en varias líneas.
> En escritorio los iconos se mantienen en una sola línea
> (`flex-wrap: nowrap`); en móvil el wrap se permite de nuevo.

> **Anular/Reactivar facturas no se exponen en los listados**. Las
> acciones `void` y `reactivate` no se serializan en las vistas
> `purchase_list_view` y `sale_list_view`. Esas operaciones se hacen
> exclusivamente desde el detalle
> ([`invoice_detail.html`](invoice_detail.html)),
> donde `prompt()`/`confirm()` y la razón obligatoria se piden en
> contexto. Ver [`vistas-y-urls.md`](vistas-y-urls.md) §
> "`void_purchase_invoice` / `void_sale_invoice`" y §
> "`purchase_list_view` / `sale_list_view`".

#### Qué acciones muestra cada listado

Cada listado expone solo las acciones que ese modelo admite. Ver
[`vistas-y-urls.md`](vistas-y-urls.md) § "Acciones rápidas en los
listados" para la tabla completa.

| Listado | Iconos en la columna de acciones |
|---|---|
| `/product/` | Ver, Editar, Activar/Desactivar |
| `/compras/`, `/ventas/` | Ver |
| `/customer/` | Ver, Editar, Activar/Desactivar, Eliminar |
| `/expense/`, `/otherincome/` | Ver, Editar, Eliminar |
| `/category/`, `/tag/`, `/expensecategory/`, `/otherincomecategory/` | Ver, Editar, Eliminar |
| Reportes (`top-productos`, ventas por depto/etiqueta) | Ninguno (`no_actions=True`) |

#### Columnas multilínea

Algunas celdas necesitan conservar los saltos de línea del texto. El
caso principal son los **items de una factura**: la lista de productos
de una compra o venta puede tener muchas líneas y en un solo párrafo
resulta ilegible.

La vista entrega los items separados por `\n` y el listado marca la
columna como multilínea:

```python
# stock/views.py — purchase_list_view / sale_list_view
"\n".join(f"{i.quantity} × {i.product.name}" for i in inv.items.all())
```

```django
{% include "includes/grid_table.html" with ... multiline_columns="[2]" only %}
```

El parcial envuelve esas celdas en un `<span class="cell--multiline">`,
cuyo CSS aplica `white-space: pre-line` para que los saltos se
respeten.

> **Por qué el envoltado se hace en el mapeo de datos y no en el
> `formatter` de la columna.** Grid.js convierte un nodo DOM a
> `outerHTML` (string) en su método `cast`, y el `formatter` se ejecuta
> sobre ese string ya convertido: devolver un nodo desde el `formatter`
> no produce nada en la celda. En cambio, en el mapeo de `rawData` a
> `data` el nodo DOM se conserva (como ya se hacía con la celda de
> acciones).
>
> La búsqueda de Grid.js sigue funcionando: filtra sobre el texto
> plano de los datos originales, no sobre el DOM.

#### Celdas ordenables (columnas numéricas)

Grid.js ordena por defecto **lexicográficamente** sobre la celda
visible. Eso rompe las columnas numéricas (`Stock`, `Precio`, `Total`,
`Monto`, `Cantidad Vendida`, `Ingresos Totales`, etc.) donde
`"10"` < `"2"` y `"100.00"` < `"25.00"`.

Para que el orden sea numérico, la vista serializa las celdas
numéricas con un objeto `{display, sort}`:

```json
{"display": "10", "sort": 10.0}
```

`display` es lo que ve el usuario; `sort` es el float que Grid.js
usa internamente para comparar (configurado con `sort.compare` en
el parcial). El objeto se inyecta en `data_json` (no hace falta un
segundo parámetro por celda) y un `sort_values_json` paralelo
declara qué columnas son numéricas: si la primera fila tiene un
número en la posición N, esa columna se ordena numéricamente; si
es string vacío o `null`, se ordena por la celda visible.

Para añadir columnas numéricas a una vista nueva, el helper en
`stock/views.py` es:

```python
def _sortable_cell(value):
    if value is None:
        return ""
    return {"display": str(value), "sort": float(value)}
```

Y se usa así:

```python
rows.append([
    "Coca-Cola",
    _sortable_cell(p.stock),     # celda ordenable numérica
    _sortable_cell(p.price),     # celda ordenable numérica
    p.category.name,             # celda de texto (lexicográfica)
    actions,
])
sort_values.append([
    "",                          # texto: vacío
    float(p.stock),              # numérico: el float
    float(p.price),
    "",                          # texto: vacío
    "",                          # acciones: nunca se ordena
])
context["data_json"] = json.dumps(rows)
context["sort_values_json"] = json.dumps(sort_values)
```

Las vistas que actualmente usan `sort_values_json`:
`product_list_view`, `purchase_list_view`, `sale_list_view`,
`expense_list_view`, `otherincome_list_view`,
`top_products_view`, `sales_by_department`, `sales_by_tag`. Las
vistas puramente textuales (categorías, tags, categorías de gastos,
categorías de otros ingresos, clientes) pasan `sort_values_json = []`
y conservan el orden lexicográfico.

### Desempate en los ordenamientos de Grid.js

Grid.js usa un **ordenamiento estable**: cuando dos filas empatan en la
columna por la que el usuario está ordenando, **conservan su orden
relativo original**, es decir, el del array `data_json` que entrega la
vista.

Esto tiene una consecuencia importante: **el desempate de los listados se
define en Python, no en JavaScript**. Si dos facturas tienen la misma
fecha, el orden entre ellas lo fija el `order_by` de la vista.

Por eso las vistas con columna de fecha ordenan explícitamente por
`created_at` como segundo criterio:

```python
invoices = PurchaseInvoice.objects.all().order_by("-date", "-created_at")
```

Así, a igual fecha, **la factura agregada más recientemente aparece
primero**. Lo mismo aplica cuando el usuario ordena por otra columna
(cualquiera): las filas que empatan mantienen ese mismo orden, porque
el orden base de `data_json` ya es "más reciente primero".

Criterio por modelo:

| Listado | Orden | Desempate |
|---|---|---|
| Compras (`/compras/`) | `-date` | `-created_at` |
| Ventas (`/ventas/`) | `-date` | `-created_at` |
| Gastos (`/expense/`) | `-created_at` | — (ya es el criterio único) |
| Otros ingresos (`/otherincome/`) | `-date` | `-created_at` |

Los cuatro listados quedan así consistentes entre sí.

> `created_at` es `DateTimeField(auto_now_add=True)`: registra el
> momento real de creación con precisión de microsegundos, así que
> distingue el orden de inserción incluso entre registros creados en el
> mismo segundo.

### `field.html` — Render de un campo de formulario

Sustituye a `form.as_div` para controlar el markup y el estilo.

Parámetros (usar con `only`):

- `field` — el `BoundField` a renderizar.
- `wide` — `True` para ocupar todo el ancho en grids de 2 columnas.

```django
{% for field in form %}
  {% include "includes/field.html" with field=field only %}
{% endfor %}
```

Renderiza label, control, texto de ayuda y errores. Para los checkboxes
usa la variante `.check-field` (input y label en la misma línea).

### `tag_filter.html` — Barra de filtro por etiqueta

Incluida por `product_list.html`, `purchase_list.html` y
`sale_list.html`. Parámetros: `available_tags` (lista de `{id, name}`),
`selected_tag`, `clear_url` (URL del enlace "Limpiar filtro") y
`preserve_tab` (solo `product_list.html`, para mantener `?tab=` al
cambiar etiqueta). El `select` hace submit automático vía JS
(`data-autosubmit`).

### `period_nav.html` — Navegación de períodos

Incluida por los tres templates de reportes (`top_products.html`,
`sales_by_department.html`, `sales_by_tag.html`). Parámetros: `url_name`
(nombre de URL que recibe `<str:period>`), `period` (período actual,
resaltado) y `periods` (lista de pares `(clave, etiqueta)` alimentada
por la constante `REPORT_PERIODS` de `views.py`).

### `messages.html` — Popups de mensajes (toasts)

Renderiza los `messages` de Django como **popups flotantes**: no ocupan
espacio en el flujo del documento, se superponen al contenido.

```html
<div class="toast-stack" data-toast-stack>
    <article class="toast toast--success" data-dismiss>
        <i class="material-icons material-icons--sm">check_circle</i>
        <div class="toast__text">{{ message }}</div>
        <button type="button" class="toast__close" data-dismiss-close>…</button>
    </article>
</div>
```

- `.toast-stack` es el contenedor `position: fixed` que apila los popups
  (arriba a la derecha en escritorio, a todo el ancho en móvil). Ver
  [`docs/estilos.md`](estilos.md).
- El tono se deriva de `message.tags` (`success`, `error`, `warning`, resto
  → `info`).

### Detalles del módulo `dismiss`

- **Cierre manual**: el botón "✕" (`data-dismiss-close`) añade la clase
  `is-leaving` (animación `toast-out`) y quita el elemento del DOM a los
  200 ms.
- **Cierre automático**: los mensajes `success` e `info` se cierran solos a
  los **5 segundos**. Los `error` y `warning` **no** se cierran solos:
  son importantes y deben permanecer hasta que el usuario los cierre.
- El temporizador se cancela si el usuario cierra el mensaje antes.
- El módulo es idempotente (flag `dataset.dismissReady`), como el resto
  de módulos.

## Templates de lista

Todas las listas siguen el mismo esqueleto:

```html
{% extends "layout.html" %}
{% block content %}
<div class="container">
  <header class="page-header">
    <div><h1>{{ title }}</h1></div>
    <a href="{% url '<m>_new' %}" class="btn btn--primary">
      <i class="material-icons material-icons--sm icon--gap-sm">add</i> Nuevo
    </a>
  </header>

  <div class="card card--table">
    {% include "includes/grid_table.html" with container_id="gridjs-table" headers_json=headers_json data_json=data_json only %}
  </div>
</div>
{% endblock %}
```

La vista serializa las filas en Python (`headers_json` + `data_json`),
con la última celda como objeto de acciones
`{"edit": ...}` (ver `vistas-y-urls.md`). El template solo aporta el
título, el botón "Nuevo" y los parciales necesarios.

### `product_list.html` — Lista de productos

La más interactiva de las listas:

- Pestañas **Activos / Inactivos** controladas por el módulo `tabs` de
  `static/js/app.js`, con `data-tabs-url="true"` para sincronizar `?tab=`
  con la URL.
- Incluye `grid_table.html` **dos veces** (`container_id` distintos:
  `gridjs-active` / `gridjs-inactive`), una por pestaña.
- Incluye `tag_filter.html` con `preserve_tab=True`.

## Templates de formulario

### `<m>_form.html` — Formularios de los modelos simples

Los 7 templates (`category_form.html`, `tag_form.html`,
`customer_form.html`, `expensecategory_form.html`,
`otherincomecategory_form.html`, `expense_form.html`,
`otherincome_form.html`) comparten el mismo esqueleto:

```html
<div class="container container--mid">
  <header class="page-header"><div><h1>{{ title }}</h1></div></header>

  <div class="card card--form-wide">
    <form method="post">
      {% csrf_token %}
      {% if form.non_field_errors %}
      <div class="form-errors"><ul>…</ul></div>
      {% endif %}
      {% for field in form %}
        {% include "includes/field.html" with field=field only %}
      {% endfor %}
      <div class="form-actions">
        <button type="submit" class="btn btn--primary">Guardar</button>
        <a href="{% url '<m>_list' %}" class="btn btn--ghost">Cancelar</a>
      </div>
    </form>
  </div>
</div>
```

No tienen JS. Cada uno existe por separado para que pueda evolucionar
independiente (campos, widgets, validación en cliente, etc.).

Tras guardar, la vista `<m>_form_view` redirige **siempre a la lista**
del modelo, tanto si venía de una creación como de una edición. La
lista tiene el botón "Nuevo" para seguir creando.

### `product_form.html` — Producto + fotos

- Form principal `ProductForm` (campos del producto).
- Formset `ProductImageFormSet` para múltiples fotos, renderizado como
  **cards** (`.photo-row`), no como tabla.
- El botón "+ Agregar foto" usa el módulo `photos` de `static/js/app.js`,
  que clona la fila del `<template data-photos-source>` y actualiza
  `TOTAL_FORMS`.

Tras guardar, `product_form_view` redirige a:

- `product_detail` del producto recién guardado si venía de una
  edición (`pk` presente), para mostrar el resultado de los cambios.
- `product_list` (el listado de productos) si venía de una creación.

### `invoice_form.html` — Factura + líneas

La más interactiva. Renderiza:

- Cabecera de la factura (`PurchaseInvoiceForm` o `SaleInvoiceForm`) en un
  `.form-grid--2`.
- **Enlace a cliente nuevo** (solo ventas): bloque discreto con un
  enlace "Registrar nuevo cliente" que abre el CRUD en pestaña nueva.
  El selector `customer_obj` se renderiza dentro del form; no hay campo de
  texto libre: el cliente debe estar registrado (la migración `0013`
  consolidó la FK como única vía).
- Tabla de líneas (`.lines-table`) con el formset inline.
- El módulo `lines` de `static/js/app.js` calcula subtotales por línea y
  total general en vivo, leyendo los bloques `json_script` con precios,
  costos y stocks de productos activos.
- **Botón ✕ por línea** (`.lines-remove`, atributo `data-lines-remove`)
  en la última columna, con `aria-label="Quitar esta línea"`. Quita la
  fila al instante y renumera las restantes (ver
  [Detalles del módulo `lines`](#detalles-del-módulo-lines)).
- Aviso `data-lines-empty` (`.lines-empty`) que aparece cuando no
  queda ninguna línea: "Agrega al menos un producto a la factura".

**Precio editable por línea (solo ventas)**: la columna "Precio" de
las ventas muestra el input `{{ f.price }}` seguido de un hint
`Sugerido: C$ X.XX (stock: N)`. El JS **siempre** sobrescribe el campo de
precio con el `Product.price` del producto seleccionado, en estos casos:

- Se carga la página (`init`) para cada fila existente.
- Se cambia el selector de producto.
- Se agrega una nueva línea.

El usuario puede sobrescribir el valor después (descuentos,
negociaciones, etc.) — `Sale.save()` respeta lo que el form contenga
(ver [`logica-stock-costo.md`](logica-stock-costo.md)).

> Si añades un campo nuevo al `Purchase`/`Sale`, **debes actualizar
> también `invoice_form.html`** para que se muestre en la tabla.

Tras guardar, `purchase_invoice_new_view` / `sale_invoice_new_view`
redirigen al **listado** de facturas (`purchase_list` / `sale_list`),
que tiene el botón "Nueva" para seguir creando.

## `product_detail.html` — Detalle de producto

Galería de fotos con el módulo `gallery` de `static/js/app.js`
(`data-gallery`, `data-gallery-main`, `data-gallery-thumb`):

- Imagen principal que cambia al hacer clic en una miniatura.
- Tabla de archivos descargables (botón `download` en cada fila).
- Tarjetas de información: general, inventario, precio/margen,
  historial (ventas y compras).
- Si `unit_margin < 0`, muestra badge de advertencia "Precio por
  debajo del costo".
- Si `product.active` es `False`, muestra badge "Inactivo".

## `invoice_detail.html` — Detalle de factura

Cabecera (cliente/proveedor + fecha) + tabla de líneas + total.
Botones para volver a la lista y, según el estado de la factura,
"Editar" (deshabilitado: devuelve 404 — ver [`vistas-y-urls.md`](vistas-y-urls.md)),
"Anular" (con `prompt()` JS pidiendo razón) o "Reactivar" (con
`confirm()`). Si la factura está anulada, se muestra un banner rojo
con la fecha, usuario y razón de la anulación.

## Detalles de los modelos CRUD simples

Siete templates de detalle, todos con la misma estructura: cabecera con
el título y el botón "Editar", una `.card` con la información
principal, una tabla con los registros relacionados y un pie con el
botón "Volver".

| Template | Contenido |
|---|---|
| `customer_detail.html` | Datos de contacto, departamento, notas; badge Activo/Inactivo; tabla de sus facturas de venta con total. El WhatsApp es un enlace a `wa.me`. |
| `category_detail.html` | Tabla de los productos de la categoría (stock y precio), con enlace al detalle de cada producto. |
| `tag_detail.html` | Tabla de los productos con la etiqueta, con su categoría. |
| `expensecategory_detail.html` | Tabla de los gastos de la categoría, con total. |
| `otherincomecategory_detail.html` | Tabla de los ingresos de la categoría, con total. |
| `expense_detail.html` | Ficha del gasto: fecha, categoría (enlace), descripción y monto. |
| `otherincome_detail.html` | Ficha del otro ingreso: fecha, categoría (enlace), descripción y monto. |

## `home.html` — Dashboard

Carga Chart.js (solo esta página) desde el `{% block scripts %}`. Calcula
y muestra:

- 4 KPIs (cards): Ventas del Mes, Valor de Inventario, Ganancia Neta
  del Mes, Gastos del Mes.
- Tendencias (Chart.js):
  - Gráfico de barras: ventas últimos 12 meses.
  - Gráfico de dona: ingresos por categoría (30 días). Combina
    `top_categories` (top 5 de `Sale` por `Product.category`) y
    `other_income_by_category` (todos los `OtherIncome` agrupados por
    `OtherIncomeCategory`). Sin categoría se etiqueta "Sin categoría"
    u "Otros ingresos sin categoría" según corresponda.
- Productos más vendidos: tabs (módulo `tabs`) con tablas.

Los gráficos leen sus colores de las variables CSS (`--accent`, `--info`,
`--border`, `--text-muted`, `--surface`) con `getComputedStyle`, de modo que
siguen al tema sin valores hardcodeados. Cada canvas va dentro de un
`.chart-box` (alto fijo) porque Chart.js usa `maintainAspectRatio: false`.

Las etiquetas de los gráficos se inyectan como JSON seguro
(`{{ monthly_labels_json|safe }}`).

> **Productos inactivos: valor de inventario excluye, ventas no**.
> El valor de inventario y las alertas de stock solo consideran
> productos activos (los inactivos ya no son parte del catálogo).
> En cambio, los ingresos, costos, top productos, top categorías y
> la tendencia mensual **sí** cuentan las ventas de productos
> inactivos: una venta histórica es un hecho económico y no
> depende del estado actual del producto. Esto es coherente con
> los formularios de facturas (que filtran por `active=True` solo
> al sugerir productos) y la API pública. Ver
> [`docs/logica-stock-costo.md`](logica-stock-costo.md#soft-delete-productactive).

## `month_result.html` — Estado de resultados mensual

Renderiza el cálculo de `month_result` con:

- Resumen (`.result-row`): ingresos, costos, gastos, otros ingresos,
  utilidad bruta y neta, con %.
- Ingresos y costos por categoría de producto.
- Otros ingresos por categoría y detalle.
- Gastos por categoría y detalle.
- Navegación a meses anteriores.

Usa `humanize` (`intcomma`) para formato de números.

## `user_profile.html` — Perfil

Información de cuenta + `<form action="{% url 'logout' %}">` para
cerrar sesión.

## `import_form.html` — Restaurar datos

`<form enctype="multipart/form-data">` con un `<input type="file"
accept=".json" required>` y un `.alert--warn` prominent con la
advertencia de sobrescritura. Tras éxito, redirige a `home` con mensaje
de conteo por modelo.

## `registration/login.html`

`AuthenticationForm` estándar en un `.card--form` centrado. Pasa el campo
`next` si está presente. Muestra el error de credenciales en un
`.alert--danger`.

## Filtros de plantilla personalizados

Definidos en `stock/templatetags/getattribute.py`.

### `markdown_safe`

```django
{{ product.description|markdown_safe }}
```

Convierte un string markdown a HTML seguro para renderizar en plantillas.
Implementación en `stock/templatetags/getattribute.py`:

- Usa `markdown.markdown(..., extensions=["nl2br", "fenced_code", "tables"])`.
  La extensión `nl2br` hace que un salto de línea simple se mantenga
  visible (preserva descripciones que ya estaban escritas en texto plano).
- Pasa el HTML resultante por `bleach.clean(...)` con una whitelist
  cerrada de tags y atributos (ver `ALLOWED_TAGS` y `ALLOWED_ATTRIBUTES`
  en el código). Esto evita XSS si la descripción proviene de fuentes
  no controladas.
- Devuelve cadena vacía si el valor es `None` o si ocurre algún error
  de parseo (fallo silencioso).

Es el único filtro del módulo. Usado en `product_detail.html` (dentro de un
contenedor `.product-description` para que los estilos CSS se apliquen al
HTML generado). Si necesitas renderizar markdown en otro lugar, reutiliza
este filtro en lugar de instalar otra cosa.

> **Nota**: el módulo se llama `getattribute.py` por motivos
> históricos (antes contenía los filtros `getattribute` y
> `format_value`, eliminados al migrar las listas a serialización en
> Python). El nombre se conserva para no romper `{% load
> getattribute %}`.

## Convenciones de los templates

- **Sin `<style>`** dentro de ningún template. Todo el estilo va en
  `static/css/styles.css` — ver
  [`docs/estilos.md`](estilos.md).
- **Sin `style="…"`** en HTML. Si necesitas estilos inline, crea una
  clase en `styles.css`.
- **Sin AlpineJS**: nada de `x-data`, `x-show`, `x-text`, `x-cloak`,
  `@click`. La interactividad se resuelve con `data-*` + `static/js/app.js`.
- **Comentarios multilínea** con `{% comment %} … {% endcomment %}`. El
  token `{# … #}` es de **una sola línea** en Django: si cruza un salto de
  línea, el texto se imprime tal cual en la página.
- **`{% load getattribute %}`** solo en `product_detail.html` (para
  `markdown_safe`).
- **`{% load humanize %}`** en `month_result.html` (para `intcomma`).
- **Iconos** siempre con `<i class="material-icons">nombre</i>` (no con
  font-size inline, salvo casos justificados).
- **Botones** con `<a role="button">…</a>` o `<button type="…">…</button>`
  (estilizados con `.btn`).
- **CSRF**: todos los `<form method="post">` llevan `{% csrf_token %}`.
- **JSON inyectado desde vistas** se marca con `|safe` (ya viene de
  `json.dumps` en Python; el template no serializa). Para pasar datos al
  JS de forma segura se usa la etiqueta `json_script`.

## Internacionalización

- `LANGUAGE_CODE = 'es-ni'` (español de Nicaragua).
- Todos los textos visibles están escritos directamente en español en
  los templates (no se usa `{% trans %}`). Las **etiquetas de los
  formularios** se traducen en `stock/forms.py` (`Meta.labels`), porque
  Django genera los labels a partir del nombre del campo en inglés.
- Si más adelante se quiere i18n completa, hay que envolver todos los
  literales.
