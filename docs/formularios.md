# Formularios

Definidos en `stock/forms.py`. Son `ModelForm` simples más un `inlineformset_factory`
para las fotos de productos. **Los formsets de líneas de factura
(`PurchaseItemFormSet`, `SaleItemFormSet`) están en `views.py`, no aquí.**

> **Cambio importante (2026-12)**: los formularios ya **no** se renderizan
> con `{{ form.as_div }}`. Ahora se usa el parcial
> `templates/includes/field.html`, que da control total del markup y del
> estilo. Ver [`frontend.md`](frontend.md#fieldhtml--render-de-un-campo-de-formulario).

## Forms simples

| Form | Modelo | Campos |
|---|---|---|
| `CategoryForm` | `Category` | `name` |
| `ExpenseCategoryForm` | `ExpenseCategory` | `name` |
| `OtherIncomeCategoryForm` | `OtherIncomeCategory` | `name` |
| `TagForm` | `Tag` | `name` |
| `ProductForm` | `Product` | `name`, `category`, `description`, `stock`, `price`, `average_cost`, `active`, `tags` |
| `ExpenseForm` | `Expense` | `date`, `category`, `amount`, `description` |
| `OtherIncomeForm` | `OtherIncome` | `date`, `category`, `amount`, `description` |
| `CustomerForm` | `Customer` | `name`, `whatsapp`, `address`, `department`, `notes`, `active` |

### Labels en español

Django genera los labels a partir del nombre del campo (en inglés). Como la
UI está en español, cada form define `Meta.labels`:

```python
class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["date", "category", "amount", "description"]
        labels = {
            "date": "Fecha",
            "category": "Categoría",
            "amount": "Monto",
            "description": "Descripción",
        }
```

**Al añadir un campo nuevo a un form, añade también su label en español.**

### Widgets

Los widgets llevan la clase `form-control` para que el CSS los estile:

```python
widgets = {
    "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
    "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
}
```

Los campos numéricos (`amount`, `price`, `cost`, `stock`, `quantity`) usan
`NumberInput` con `step` y `min` para que el navegador valide.

> El campo `ProductForm.stock` es editable directamente. Úsalo solo para
> ajustes manuales; el flujo normal es crear compras, que actualizan el
> stock automáticamente vía `Purchase.save()`.

## ProductForm + formset de fotos

`ProductForm` se complementa con `ProductImageFormSet` para gestionar
múltiples fotos de un producto:

```python
ProductImageFormSet = forms.inlineformset_factory(
    Product, ProductImage,
    fields=["image"],
    extra=1, can_delete=True,
)
```

- `extra=1` muestra una fila vacía por defecto.
- `can_delete=True` permite marcar fotos para eliminar.

La vista `product_form_view` (`stock/views.py`) los combina: valida
ambos, guarda el producto, asigna `formset.instance = product` y
guarda el formset.

El template `product_form.html` renderiza las fotos como **cards**
(`.photo-row`), no como tabla, y el botón "+ Agregar foto" usa el módulo
`photos` de `static/js/app.js` para clonar la fila del
`<template data-photos-source>` y actualizar `TOTAL_FORMS`.

## Forms de facturas

`PurchaseInvoiceForm` y `SaleInvoiceForm` son `ModelForm` simples con
solo la cabecera:

| Form | Modelo | Campos | Widget |
|---|---|---|---|
| `PurchaseInvoiceForm` | `PurchaseInvoice` | `date`, `supplier` | `date` como `type="date"` |
| `SaleInvoiceForm` | `SaleInvoice` | `date`, `customer_obj` | `date` como `type="date"` |

`SaleInvoiceForm` tiene solo `customer_obj` (FK a `Customer`, obligatorio)
y limita el queryset a clientes activos. No hay campo de texto libre
para cliente: si el cliente no está registrado, hay que crearlo desde el
CRUD de clientes (enlazado desde el formulario de venta).

### `CustomerForm`

```python
class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "whatsapp", "address", "department", "notes", "active"]
        labels = {
            "name": "Nombre",
            "whatsapp": "WhatsApp",
            "address": "Dirección",
            "department": "Departamento",
            "notes": "Notas",
            "active": "Activo",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "name"}),
            "whatsapp": forms.TextInput(attrs={"type": "tel", "class": "form-control", "placeholder": "+505 8888 8888"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
```

Se usa en la vista dedicada (`customer_form_view`, con su template
`customer_form.html`).
No tiene validación rígida del whatsapp (Nicaragua usa `+505` + 8 dígitos,
pero no queremos romper entradas con prefijos de otros países).

### `PurchaseItemForm`

```python
class PurchaseItemForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ["product", "quantity", "cost"]
        labels = {
            "product": "Producto",
            "quantity": "Cantidad",
            "cost": "Costo",
        }
```

- Limita el selector de producto a los **activos**. Esto implementa
  el soft-delete a nivel de formulario (ver
  [`migraciones.md`](migraciones.md) `0010_product_active`).

### `SaleItemForm`

Igual idea, pero sin campo `cost` (lo llena `Sale.save()`). Incluye
`price` como **editable por línea**: el usuario puede sobrescribir el
precio del catálogo sin tocar `Product.price`. Si el input está vacío
o en 0, el módulo `lines` de `static/js/app.js` sugiere el `Product.price`
al seleccionar producto (`invoice_form.html`, función `autofillPrice()`).
`Sale.save()` respeta el valor del form.

```python
class SaleItemForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = ["product", "quantity", "price"]
        labels = {
            "product": "Producto",
            "quantity": "Cantidad",
            "price": "Precio",
        }
        widgets = {
            "quantity": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(active=True)
        # `Sale.quantity` y `Sale.price` no tienen default en el modelo, así
        # que el formulario arrancaría vacío. Se inicializan igual que en
        # compras (cantidad 1, precio 0) para que ambas vistas se vean igual.
        if not self.is_bound and not self.initial.get("quantity"):
            self.initial["quantity"] = 1
        if not self.is_bound and self.initial.get("price") is None:
            self.initial["price"] = 0
```

> **Por qué se hace en el form y no en el modelo**: `Purchase.quantity`
> tiene `default=1` y `Purchase.cost` tiene `default=0`; `Sale.quantity` y
> `Sale.price` **no** tienen default. Para que las vistas de compra y venta
> se vean idénticas, `SaleItemForm` define los valores iniciales.
> hacerlo en el modelo exigiría una migración de esquema y cambiaría el
> comportamiento de la API y del admin.

## Render de los campos: `includes/field.html`

Sustituye a `form.as_div`. Se usa así:

```django
{% for field in form %}
  {% include "includes/field.html" with field=field only %}
{% endfor %}
```

El parcial renderiza:

- `<label for="{{ field.id_for_label }}">{{ field.label }}</label>`
- el control (`{{ field }}`)
- `field.help_text` (si existe) como `.field__help`
- `field.errors` (si existen) como `.field__errors` / `.field__error`

Para los checkboxes usa la variante `.check-field` (input y label en la
misma línea, con el input primero).

## Formsets de líneas (definidos en `views.py`)

```python
class LineItemFormSet(BaseInlineFormSet):
    """Formset base de las líneas de factura."""

    def _should_delete_form(self, form):
        if super()._should_delete_form(form):
            return True
        data = getattr(form, "cleaned_data", None) or {}
        return not data.get("product")


PurchaseItemFormSet = inlineformset_factory(
    PurchaseInvoice, Purchase, PurchaseItemForm,
    formset=LineItemFormSet, extra=1, can_delete=True,
)

SaleItemFormSet = inlineformset_factory(
    SaleInvoice, Sale, SaleItemForm,
    formset=LineItemFormSet, extra=1, can_delete=True,
)
```

- `extra=1` → una fila vacía inicial.
- `can_delete=True` → cada línea puede marcarse para borrar al guardar
  la factura.
- `LineItemFormSet` → **ignora las líneas sin producto**. Es lo que
  permite que la fila vacía inicial de `extra=1` (y las que el usuario
  quitó desde la UI) no disparen los errores "Este campo es
  obligatorio".

### Por qué hace falta `LineItemFormSet`

`PurchaseItemForm.quantity` tiene `default=1` y `cost` tiene
`default=0`, así que la fila vacía inicial de `extra=1` llega al
servidor con `quantity=''` y `cost=''`. Como esos valores difieren de
los iniciales, Django considera la fila como **modificada** y no la
omite: la validación falla con "Este campo es obligatorio" en
`product`, `quantity` y `cost`.

`_should_delete_form` es el único punto del ciclo de validación que
se ejecuta **antes** de que los errores por campo importen (Django
llama a `form.errors` → `full_clean()` → `cleaned_data`), así que
marcar ahí la fila como borrada es la forma limpia de descartarla.
Verificado: el formset valida, guarda solo las líneas con producto y
el stock se aplica correctamente.

### Cómo se quitan las líneas en la UI

Las facturas **no se editan** (la edición está deshabilitada; hay que
anular y crear una nueva), así que quitar una línea es una operación
puramente de cliente: el botón **✕** (`data-lines-remove`) elimina la
fila del DOM y el módulo `lines` de `static/js/app.js` renumera los
inputs restantes para que sus índices sigan siendo contiguos
(`items-0`, `items-1`, …), que es lo que Django exige en el
formset. El campo `DELETE` **no** se renderiza en el formulario.

Las vistas `purchase_invoice_form_view` y `sale_invoice_form_view`
manejan `POST` con esta secuencia:

1. `form = InvoiceForm(request.POST, instance=invoice)`
2. `formset = InvoiceItemFormSet(request.POST, instance=invoice)`
3. Si ambos válidos → `form.save()` y luego
   `formset.instance = invoice; formset.save()`.
4. `redirect("purchase_invoice_new")` o `sale_invoice_new`.

## Datos para el JS del formset: `json_script`

El módulo `lines` de `static/js/app.js` necesita precios, costos y stocks
de los productos activos. Se pasan como **diccionarios** en el contexto de
la vista:

```python
context = {
    "product_prices_json": {p.id: str(p.price) for p in Product.objects.filter(active=True)},
    "product_costs_json": {p.id: str(p.average_cost) for p in Product.objects.filter(active=True)},
    "product_stocks_json": {p.id: p.stock for p in Product.objects.filter(active=True)},
}
```

Y el template los serializa con la etiqueta `json_script`:

```django
{{ product_prices_json|json_script:"ms-prices" }}
{{ product_costs_json|json_script:"ms-costs" }}
{{ product_stocks_json|json_script:"ms-stocks" }}
```

> **No** uses `json.dumps()` en la vista **ni** `|escapejs` en el template
> para estos datos: `json_script` genera un `<script type="application/json">`
> seguro que el JS lee con `JSON.parse`. Si aplicas `escapejs`, las comillas
> quedan escapadas como `\u0022` y el `JSON.parse` falla.

## Cómo añadir un campo a un form existente

1. Añade el campo al modelo en `stock/models.py`.
2. Crea la migración con `python manage.py makemigrations stock`.
3. Aplica con `python manage.py migrate`.
4. Añade el campo a `Meta.fields` del form correspondiente en
   `stock/forms.py`.
5. **Añade su label en español** en `Meta.labels`.
6. Añade el widget con `class="form-control"` en `Meta.widgets` (si aplica).
7. **Si el campo debe verse en la lista** (Grid.js), actualiza la
   serialización de la vista `<m>_list_view` correspondiente y sigue
   las instrucciones de
   [`docs/mantenimiento.md`](mantenimiento.md#nuevo-campo-en-un-modelo-existente).
8. **Si el campo aparece en una factura**:
   - [`docs/formularios.md`](formularios.md) — `Meta.fields` del form.
   - [`docs/frontend.md`](frontend.md) — columnas de
     `invoice_form.html` y `invoice_detail.html`.

## Cómo añadir un form nuevo

1. Modelo en `stock/models.py` + migración.
2. `ModelForm` en `stock/forms.py` (con `Meta.labels` en español).
3. Crea la vista dedicada que lo use (la app ya no tiene CRUD
   genérico): `<m>_form_view` en `views.py`, las rutas `path()` en
   `stock/urls.py` y el template `<m>_form.html`. Detalles y
   convención de nombres en
   [`docs/vistas-y-urls.md`](vistas-y-urls.md#convención-de-nombres).
4. Si el form es complejo (formset, JS propio, validación en cliente),
   crea un template propio y reférencialo en la vista.
5. Renderiza los campos con `{% include "includes/field.html" %}`.
6. Documenta el cambio.
