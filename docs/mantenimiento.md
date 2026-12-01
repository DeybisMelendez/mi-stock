# Mantenimiento de la documentación

Esta carpeta es la fuente de verdad sobre el proyecto. Cualquier cambio
de funcionalidad **debe** ir acompañado de la actualización de los
documentos correspondientes. Este archivo es el checklist.

## Regla general

> Si tocas código, toca docs. Si tu cambio no está reflejado en
> `docs/`, el cambio no está terminado.

`opencode.json` ya carga `docs/*.md` y `README.md` como instrucciones,
así que los cambios en la documentación llegan al contexto de futuros
agentes automáticamente.

## Checklist por tipo de cambio

### Nuevo modelo en `stock/models.py`

1. [`docs/modelos.md`](modelos.md) — sub-apartado nuevo: campos, FKs
   (con `on_delete` y `related_name`), `Meta.ordering`, métodos.
2. [`docs/migraciones.md`](migraciones.md) — entrada en la tabla
   cronológica.
3. [`docs/importar-exportar.md`](importar-exportar.md) — si quieres
   que entre al backup, sigue el procedimiento "Añadir un modelo al
   export/import".
4. [`docs/README.md`](../README.md) (raíz) si la app crece con una
   sección nueva.
5. Si el modelo es tipo CRUD simple, sigue también "Nuevo modelo CRUD
   simple" abajo.

### Nuevo campo en un modelo existente

1. [`docs/modelos.md`](modelos.md) — actualizar la tabla del modelo.
2. [`docs/migraciones.md`](migraciones.md) — entrada en la tabla
   cronológica.
3. Si el campo sale en una lista:
   - [`docs/vistas-y-urls.md`](vistas-y-urls.md) — actualizar la
     serialización de la vista `<m>_list_view` correspondiente.
   - [`docs/frontend.md`](frontend.md) — mencionar si cambia el
     comportamiento de Grid.js.
   - **Si el campo es numérico** y se quiere ordenar correctamente,
     envolverlo con `_sortable_cell(value)` en la fila y añadir el
     `float(value)` correspondiente a `sort_values`. Ver la sección
     "Celdas ordenables" de
     [`docs/frontend.md`](frontend.md#celdas-ordenables-columnas-numéricas).
4. Si el campo aparece en una factura:
   - [`docs/formularios.md`](formularios.md) — `Meta.fields` del form.
   - [`docs/frontend.md`](frontend.md) — columnas de
     `invoice_form.html` y `invoice_detail.html`.
5. Si es un campo de stock/costo:
   - [`docs/logica-stock-costo.md`](logica-stock-costo.md) — actualizar
     la lógica si la mutación cambia.

### Nuevo modelo CRUD simple

1. Modelo en `stock/models.py` + migración.
2. `ModelForm` en `stock/forms.py`.
3. Registro en `stock/admin.py`.
4. **Crear vistas dedicadas en `views.py`**: `<m>_list_view`
   (serializa filas a `headers_json`/`data_json`) y `<m>_form_view`
   (patrón: `pk=None` crea, `pk` edita).
5. **Actualizar `urls.py`**: tres rutas `path()` explícitas
   (`/m/`, `/m/new/`, `/m/<pk>/edit/`).
6. **Crear templates** `<m>_list.html` y `<m>_form.html`
   (reutilizando el parcial `includes/grid_table.html`).
7. Añadir el enlace al menú en `templates/layout.html`.
8. Documentar en [`docs/modelos.md`](modelos.md),
   [`docs/vistas-y-urls.md`](vistas-y-urls.md) y
   [`docs/formularios.md`](formularios.md).
9. Añadir entrada en este checklist si creas un nuevo patrón
   recurrente.

### Nuevo filtro por etiqueta en una lista

Para añadir el filtro `?tag=<id>` en una lista dedicada
(`<m>_list_view`):

1. En la vista, leer `tag_id = request.GET.get("tag")`, buscar `Tag`
   por id, y aplicar el filtro correspondiente al queryset
   (`filter(tags=selected_tag)` para productos o
   `filter(items__product__tags=selected_tag).distinct()` para
   facturas).
2. Si la vista no tiene ya en el contexto `available_tags`,
   `selected_tag` y `clear_url`, añadirlos al `render`.
3. Si el serializador es especial (caso `product`), añade la
   columna `tags` (M2M) a las filas.
4. Incluir el parcial `includes/tag_filter.html` en el template de
   la lista (con `preserve_tab=True` solo si la página usa tabs).
5. Documentar en [`docs/vistas-y-urls.md`](vistas-y-urls.md) bajo
   "Filtro `?tag=<id>`" y, si la columna de etiquetas se ve, en
   [`docs/frontend.md`](frontend.md#barra-de-filtro-por-etiqueta).

### Nueva acción rápida en un listado

Para añadir una acción (Ver, Editar, Activar/Desactivar, Eliminar…) a
la columna de acciones de un listado:

1. **Si la acción no existe todavía**, crea la vista:
   - Botón de enlace (Ver/Editar) → vista GET que renderiza un
     template `<m>_detail.html` o reutiliza el formulario.
   - Botón de POST (Activar/Eliminar) → vista con `@login_required` y
     `@require_POST`, en `stock/views.py`, más su ruta `path()` en
     `stock/urls.py`.
2. **En la vista de lista**, construye el objeto de acciones con el
   helper `_actions(**kwargs)` (descarta las claves `None`):
   ```python
   _actions(
       detail=reverse("m_detail", args=[obj.id]),
       edit=reverse("m_edit", args=[obj.id]),
       toggle=reverse("m_toggle_active", args=[obj.id]),
       active=obj.active,
       delete=reverse("m_delete", args=[obj.id]),
       confirm=f'¿Eliminar "{obj.name}"?',
       next=request.get_full_path(),
   )
   ```
3. **Si es un POST**, usa `_next_url(request, fallback)` para
   redirigir: lee `next` del POST (así se preservan filtros y
   pestañas) y, si no viene, cae al listado del modelo.
4. **Si la acción es destructiva**, ponle una `confirm` en español con
   el nombre del objeto. La confirmación se dispara sola (el parcial
   `includes/grid_table.html` la aplica por delegación de eventos).
5. **Si borra algo con dependencias**, pon una **guarda de
   integridad**: comprueba las relaciones y, si las hay, muestra un
   `messages.error` explicativo en vez de borrar. Ejemplos:
   `category_delete` (productos por `CASCADE`), `customer_delete`
   (facturas por `PROTECT`).
6. **Si es un soft-delete** (activar/desactivar), el modelo necesita
   el campo `active`. Si no lo tiene, no añadas la acción: no inventes
   el campo.
7. Documentar en:
   - [`docs/vistas-y-urls.md`](vistas-y-urls.md) § "Acciones rápidas
     en los listados" (tabla de acciones por listado) y § "Vistas de
     borrado" (guardas).
   - [`docs/frontend.md`](frontend.md) § "Qué acciones muestra cada
     listado" y la lista de templates (si creaste un `<m>_detail.html`).
   - [`docs/estilos.md`](estilos.md) si añadiste una clase CSS nueva.

> **No añadas "Editar" a las facturas**: las rutas
> `/compras/<pk>/edit/` y `/ventas/<pk>/edit/` devuelven 404 a
> propósito. Las facturas se corrigen anulando y creando una nueva.
>
> **No añadas "Anular"/"Reactivar" a los listados de facturas**: la
> razón de anulación es obligatoria y se pide en el detalle, con la
> factura a la vista.

### Cambio en `Purchase.save()` / `Purchase.delete()` / `Sale.save()` / `Sale.delete()`

> **Cambio crítico**. Actualizar **obligatoriamente** y con detalle:

1. [`docs/logica-stock-costo.md`](logica-stock-costo.md) — reescribir
   la sección afectada. Mantener el flujo "revertir y aplicar".
2. [`docs/modelos.md`](modelos.md) — actualizar la descripción de
   `Purchase` o `Sale` si cambia la semántica.
3. Si cambias los campos copiados (precio, costo), actualizar
   [`docs/formularios.md`](formularios.md).
4. **Probar manualmente** siguiendo el flujo de
   [`docs/logica-stock-costo.md#cómo-probar-cambios-en-esta-lógica`](logica-stock-costo.md#cómo-probar-cambios-en-esta-lógica).

### Nueva vista o ruta

1. [`docs/vistas-y-urls.md`](vistas-y-urls.md) — añadir entrada al
   mapa URL → vista y descripción del comportamiento.
2. [`docs/urls.md`](vistas-y-urls.md#mapa-url--vista) — fila nueva en
   la tabla.
3. Si añade un template nuevo, documentar en
   [`docs/frontend.md`](frontend.md).
4. Si requiere un form nuevo, documentar en
   [`docs/formularios.md`](formularios.md).

### Cambio en un form o formset

1. [`docs/formularios.md`](formularios.md) — actualizar la tabla de
   forms simples o la sección correspondiente.
2. Si cambia la validación (campo nuevo, widget nuevo),
   [`docs/frontend.md`](frontend.md) si el template muestra algo
   distinto.
3. Si el formset cambia las líneas de factura, **también**
   [`docs/frontend.md`](frontend.md) sección `invoice_form.html`.

### Cambio en la redirección tras POST exitoso

El patrón actual en todas las vistas con form es:

- `pk` ausente (creación) → redirige al **listado** del modelo.
- `pk` presente (edición) → redirige a la vista de detalle si existe
  (`product_form_view` → `product_detail`), o a la lista del modelo en
  caso contrario.

> **Cambio (2026-12)**: antes, la creación redirigía al formulario
> vacío para permitir un "flujo batch" de crear varios seguidos. Ahora
> **todas** las creations redirigen al listado, que tiene el botón
> "Nuevo" para seguir creando. El flujo batch se sigue permitiendo
> manualmente (volver al formulario desde el listado).

Si modificas este comportamiento en cualquier vista (`<m>_form_view`,
`product_form_view`, `purchase_invoice_new_view`,
`sale_invoice_new_view`), actualiza:

1. [`docs/vistas-y-urls.md`](vistas-y-urls.md) — sección de la vista
   afectada, indicando el destino del redirect para cada caso.
2. [`docs/frontend.md`](frontend.md) — bloque "Tras guardar" del
   template correspondiente (`<m>_form.html`, `product_form.html`,
   `invoice_form.html`).
3. Mantén `messages.success(request, "Se ha guardado correctamente.")`
   en la página de destino para confirmar al usuario.

### Nueva migración con reshape de datos

1. [`docs/migraciones.md`](migraciones.md) — entrada en la tabla
   cronológica.
2. **Bloque de advertencia** si la migración no es reversible sobre
   datos reales, siguiendo el estilo del bloque "⚠️ 0004–0006".
3. Actualizar [`docs/importar-exportar.md`](importar-exportar.md) si
   cambia el formato JSON.
4. Actualizar `version` en `metadata` del backup si rompe
   compatibilidad.
5. Actualizar [`docs/modelos.md`](modelos.md) si cambia el esquema.

### Cambio en import/export

1. [`docs/importar-exportar.md`](importar-exportar.md) — actualizar
   formato, orden de modelos, advertencias.
2. Si cambia el modelo añadido, [`docs/modelos.md`](modelos.md).
3. Si cambia la UI, [`docs/frontend.md`](frontend.md) sección
   `import_form.html`.

### Cambio en autenticación

1. [`docs/autenticacion.md`](autenticacion.md) — actualizar la
   sección afectada.
2. Si cambia el flujo de login/logout, [`docs/frontend.md`](frontend.md)
   sección `registration/login.html` y/o `user_profile.html`.
3. Si afecta a `views.py` (nuevo `@login_required`, vista pública),
   [`docs/vistas-y-urls.md`](vistas-y-urls.md).

### Cambio en la API pública

1. [`docs/api.md`](api.md) — actualizar endpoints, formato de
   respuesta, campos o CORS.
2. [`API.md`](../API.md) (raíz, junto al README) — es la guía para
   **usuarios/consumidores** de la API; mantenerla sincronizada con
   cualquier cambio de endpoints, campos o formato.
3. Si se expone un campo nuevo de `Product`, añadirlo a la whitelist
   de `_product_payload` en `stock/api.py` **y** verificar que no sea
   información interna (`average_cost`, `stock`).
4. Si cambia qué vistas son públicas, [`docs/autenticacion.md`](autenticacion.md)
   y [`docs/vistas-y-urls.md`](vistas-y-urls.md).
5. Si cambia el CORS (`settings.py`), [`docs/arquitectura.md`](arquitectura.md)
   tabla de stack.

### Cambio en CSS / clase nueva

1. [`docs/estilos.md`](estilos.md) — añadir al catálogo y documentar.
2. Si la clase se usa en un template, [`docs/frontend.md`](frontend.md)
   solo si cambia el patrón de uso.

### Cambio en el tema / los estilos globales

> El tema es **únicamente oscuro** y el CSS es propio (no Pico CSS).
> Si cambias tokens o el layout base:

1. [`docs/estilos.md`](estilos.md) — actualiza los tokens y el catálogo
   de clases.
2. [`docs/frontend.md`](frontend.md) — si cambian componentes o módulos JS.
3. [`docs/arquitectura.md`](arquitectura.md) — si cambia el stack frontend.
4. Verifica en el navegador a **375px**, **768px** y **1280px** de ancho.
5. Comprueba que no aparezcan errores en la consola del navegador.

### Cambio en el JavaScript (`static/js/app.js`)

1. [`docs/frontend.md`](frontend.md) — documenta el módulo nuevo en la
   tabla de módulos y sus atributos `data-*`.
2. Si el módulo necesita markup nuevo, actualiza el parcial o template
   correspondiente.
3. Recuerda: los módulos deben ser **idempotentes** (flag `dataset.xReady`).
4. No introduzcas frameworks (AlpineJS ya no está en el proyecto).

### Cambio en un template / JS inline

1. [`docs/frontend.md`](frontend.md) — actualizar la sección del
   template afectado.
2. Si añades un CDN nuevo (Chart.js en otra página, por ejemplo),
   [`docs/arquitectura.md`](arquitectura.md) tabla de stack.

### Cambio en arquitectura (settings, INSTALLED_APPS, etc.)

1. [`docs/arquitectura.md`](arquitectura.md) — actualizar la sección
   correspondiente.
2. Si afecta a URLs/forms, los docs respectivos.

## Verificación rápida

Tras hacer cambios, antes de pedir revisión:

- [ ] ¿Busqué en `docs/` si algún archivo menciona el componente que
      cambié?
- [ ] ¿Actualicé los archivos relevantes?
- [ ] ¿Los enlaces internos (`docs/foo.md`) siguen apuntando a archivos
      que existen?
- [ ] Si cambié comportamiento visible para el usuario, ¿actualicé
      `docs/frontend.md`?
- [ ] Si toqué `Purchase`/`Sale.save()|delete()`, ¿revisé el flujo de
      prueba manual en
      [`docs/logica-stock-costo.md`](logica-stock-costo.md#cómo-probar-cambios-en-esta-lógica)?
- [ ] Si añadí un modelo, ¿está en
      `models_to_export` / `models_order` en `views.py`?

## Convenciones al escribir docs

- **Idioma**: español. Mismo idioma que los comentarios del código.
- **Tono**: claro, directo, sin relleno.
- **Estructura**: usa encabezados `##` y `###`. Tablas Markdown cuando
  ayude a escanear.
- **Enlaces**: rutas relativas entre archivos (`../foo.md` o
  `archivo.md`).
- **Código**: bloques con `python`, `django`, `bash` según
  corresponda. Para Django templating usa `django`.
- **No añadas emojis** salvo que ya existieran en el archivo que
  editas.
- **Mantén las secciones en el mismo orden** dentro de cada archivo.
  Si añades una sección, ponla donde encaje por jerarquía, no al final
  por defecto.
- **No dupliques información** que ya esté en otro doc. En su lugar,
  enlaza.

## Cuándo pedir ayuda

Si tu cambio no encaja en ninguno de los casos anteriores:

1. Lee el doc más cercano a tu cambio.
2. Si la estructura actual no cubre tu caso, **añade una sección** al
   doc que corresponda, no crees uno nuevo.
3. Si crees que necesitas un doc completamente nuevo, pregunta antes
   de crearlo (es preferible mantener pocos archivos bien organizados
   que muchos pequeños redundantes).