from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.forms import inlineformset_factory
from django.forms.models import BaseInlineFormSet
from django.forms.formsets import DELETION_FIELD_NAME
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import (
    Category, ExpenseCategory, Product,
    Purchase, Sale, Expense,
    PurchaseInvoice, SaleInvoice,
    OtherIncomeCategory, OtherIncome,
    Customer,
    Tag,
)
from .forms import (
    CategoryForm, ExpenseCategoryForm, ProductForm, ExpenseForm,
    PurchaseInvoiceForm, PurchaseItemForm,
    SaleInvoiceForm, SaleItemForm,
    ProductImageFormSet,
    OtherIncomeCategoryForm, OtherIncomeForm,
    CustomerForm,
    TagForm,
)
from django.apps import apps
from django.db.models import Sum, F, Max
from django.db.models.functions import TruncMonth
from django.utils.timezone import now
from datetime import timedelta, date
import json
from django.http import HttpResponse, Http404
from django.core import serializers


# ===== Listas dedicadas (vistas y templates propios) =====


def _sortable_cell(value):
    """Celda que Grid.js muestra como string pero ordena como número.

    Devuelve un dict con `display` (lo que ve el usuario) y `sort` (el
    valor numérico para el comparador). Si el valor es None, devuelve
    un string vacío para que la fila siga apareciendo.
    """
    if value is None:
        return ""
    return {"display": str(value), "sort": float(value)}


def _actions(**kwargs):
    """Construye el objeto de acciones de la última celda de una fila.

    Descarta las acciones con valor `None` para que el parcial
    `includes/grid_table.html` solo renderice las que apliquen al modelo.

    Claves admitidas:
    - detail: URL de la vista de detalle (icono "visibility").
    - edit: URL del formulario de edición (icono "edit").
    - toggle: URL POST para activar/desactivar (icono "toggle_on/off").
    - active: booleano que indica el estado actual (para el icono del toggle).
    - delete: URL POST para eliminar (icono "delete").
    - confirm: texto de confirmación antes de eliminar.
    - toggle_confirm: texto de confirmación antes de activar/desactivar.
    - next: URL a la que volver tras la acción (preserva filtros).
    """
    return {key: value for key, value in kwargs.items() if value is not None}


def _next_url(request, fallback):
    """URL de retorno de una acción POST: conserva el contexto del listado."""
    return request.POST.get("next") or fallback


@login_required
def product_list_view(request):
    """Lista de productos con tabs activos/inactivos y filtro por etiqueta."""
    tab = request.GET.get("tab", "active")
    if tab not in ("active", "inactive"):
        tab = "active"
    tag_id = request.GET.get("tag")
    selected_tag = None
    if tag_id and tag_id.isdigit():
        selected_tag = Tag.objects.filter(pk=int(tag_id)).first()

    active_qs = Product.objects.filter(active=True).select_related("category").prefetch_related("tags")
    inactive_qs = Product.objects.filter(active=False).select_related("category").prefetch_related("tags")
    if selected_tag:
        active_qs = active_qs.filter(tags=selected_tag)
        inactive_qs = inactive_qs.filter(tags=selected_tag)

    def _serialize(qs):
        rows = []
        sort_values = []
        for p in qs:
            rows.append([
                p.name,
                p.category.name if p.category else "",
                ", ".join(t.name for t in p.tags.all()),
                _sortable_cell(p.stock),
                _sortable_cell(p.price),
                _sortable_cell(p.average_cost),
                _actions(
                    detail=reverse("product_detail", args=[p.id]),
                    edit=reverse("product_edit", args=[p.id]),
                    toggle=reverse("product_toggle_active", args=[p.id]),
                    active=p.active,
                    next=request.get_full_path(),
                ),
            ])
            sort_values.append([
                "",
                "",
                "",
                float(p.stock),
                float(p.price),
                float(p.average_cost),
                "",
            ])
        return rows, sort_values

    active_rows, active_sort = _serialize(active_qs)
    inactive_rows, inactive_sort = _serialize(inactive_qs)

    context = {
        "title": "Productos",
        "tab": tab,
        "headers_json": json.dumps(
            ["Nombre", "Categoría", "Etiquetas", "Stock", "Precio",
             "Costo Promedio", "Acciones"]
        ),
        "active_count": active_qs.count(),
        "inactive_count": inactive_qs.count(),
        "active_data_json": json.dumps(active_rows),
        "active_sort_values_json": json.dumps(active_sort),
        "inactive_data_json": json.dumps(inactive_rows),
        "inactive_sort_values_json": json.dumps(inactive_sort),
        "available_tags": list(Tag.objects.all().values("id", "name")),
        "selected_tag": selected_tag,
        "clear_url": request.path + "?tab=" + tab,
    }
    return render(request, "product_list.html", context)


@login_required
def purchase_list_view(request):
    """Lista de facturas de compra con filtro por etiqueta."""
    tag_id = request.GET.get("tag")
    selected_tag = None
    if tag_id and tag_id.isdigit():
        selected_tag = Tag.objects.filter(pk=int(tag_id)).first()
    # Orden: fecha descendente y, a igual fecha, la factura más reciente
    # primero (la última agregada). Grid.js usa un ordenamiento estable, así
    # que este orden base también desempata cuando el usuario ordena por
    # otra columna.
    invoices = PurchaseInvoice.objects.all().order_by("-date", "-created_at")
    if selected_tag:
        invoices = invoices.filter(items__product__tags=selected_tag).distinct()

    rows = []
    sort_values = []
    for inv in invoices:
        actions = _actions(
            detail=reverse("purchase_invoice_detail", args=[inv.id]),
            next=request.get_full_path(),
        )
        total = inv.get_total()
        rows.append([
            inv.date.strftime("%d/%m/%Y"),
            inv.supplier,
            # Un item por línea: la lista de productos de una factura
            # puede tener muchas líneas y en un solo párrafo es
            # ilegible. El salto se respeta con `white-space: pre-line`.
            "\n".join(f"{i.quantity} × {i.product.name}" for i in inv.items.all()),
            _sortable_cell(total),
            "Anulada" if inv.voided else "Activa",
            actions,
        ])
        sort_values.append([
            "",
            "",
            "",
            float(total),
            "",
            "",
        ])

    context = {
        "title": "Compras",
        "headers_json": json.dumps(
            ["Fecha", "Proveedor", "Productos", "Total", "Estado", "Acciones"]
        ),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps(sort_values),
        "available_tags": list(Tag.objects.all().values("id", "name")),
        "selected_tag": selected_tag,
        "clear_url": request.path,
    }
    return render(request, "purchase_list.html", context)


@login_required
def sale_list_view(request):
    """Lista de facturas de venta con filtro por etiqueta."""
    tag_id = request.GET.get("tag")
    selected_tag = None
    if tag_id and tag_id.isdigit():
        selected_tag = Tag.objects.filter(pk=int(tag_id)).first()
    # Orden: fecha descendente y, a igual fecha, la factura más reciente
    # primero (la última agregada). Grid.js usa un ordenamiento estable, así
    # que este orden base también desempata cuando el usuario ordena por
    # otra columna.
    invoices = (
        SaleInvoice.objects
        .select_related("customer_obj")
        .order_by("-date", "-created_at")
    )
    if selected_tag:
        invoices = invoices.filter(items__product__tags=selected_tag).distinct()

    rows = []
    sort_values = []
    for inv in invoices:
        actions = _actions(
            detail=reverse("sale_invoice_detail", args=[inv.id]),
            next=request.get_full_path(),
        )
        total = inv.get_total()
        rows.append([
            inv.date.strftime("%d/%m/%Y"),
            inv.customer_obj.name,
            # Un item por línea (ver `purchase_list_view`).
            "\n".join(f"{i.quantity} × {i.product.name}" for i in inv.items.all()),
            _sortable_cell(total),
            "Anulada" if inv.voided else "Activa",
            actions,
        ])
        sort_values.append([
            "",
            "",
            "",
            float(total),
            "",
            "",
        ])

    context = {
        "title": "Ventas",
        "headers_json": json.dumps(
            ["Fecha", "Cliente", "Productos", "Total", "Estado", "Acciones"]
        ),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps(sort_values),
        "available_tags": list(Tag.objects.all().values("id", "name")),
        "selected_tag": selected_tag,
        "clear_url": request.path,
    }
    return render(request, "sale_list.html", context)


# ===== CRUD dedicado por modelo (vistas y templates propios) =====


# --- Category ---

@login_required
def category_list_view(request):
    rows = [
        [c.name, _actions(
            detail=reverse("category_detail", args=[c.id]),
            edit=reverse("category_edit", args=[c.id]),
            delete=reverse("category_delete", args=[c.id]),
            confirm=f'¿Eliminar la categoría "{c.name}"?',
            next=request.get_full_path(),
        )]
        for c in Category.objects.all()
    ]
    context = {
        "title": "Categorías",
        "headers_json": json.dumps(["Nombre", "Acciones"]),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps([]),
    }
    return render(request, "category_list.html", context)


@login_required
def category_form_view(request, pk=None):
    obj = get_object_or_404(Category, pk=pk) if pk else None
    title = ("Editar " if obj else "Agregar nueva ") + "Categoría"
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("category_list")
    else:
        form = CategoryForm(instance=obj)
    return render(request, "category_form.html", {"title": title, "form": form})


@login_required
def category_detail_view(request, pk):
    """Detalle de una categoría con los productos que la usan."""
    obj = get_object_or_404(Category, pk=pk)
    products = Product.objects.filter(category=obj).select_related("category")
    context = {
        "title": f"Categoría: {obj.name}",
        "category": obj,
        "products": products,
        "edit_url": reverse("category_edit", args=[obj.id]),
        "list_url": reverse("category_list"),
    }
    return render(request, "category_detail.html", context)


@login_required
@require_POST
def category_delete(request, pk):
    """Elimina una categoría. Se bloquea si tiene productos asociados."""
    obj = get_object_or_404(Category, pk=pk)
    products_count = Product.objects.filter(category=obj).count()
    if products_count:
        messages.error(
            request,
            f'No se puede eliminar la categoría "{obj.name}": tiene '
            f"{products_count} producto(s) asociado(s).",
        )
        return redirect(_next_url(request, reverse("category_list")))
    obj.delete()
    messages.success(request, f'Categoría "{obj.name}" eliminada correctamente.')
    return redirect(_next_url(request, reverse("category_list")))


# --- Tag ---

@login_required
def tag_list_view(request):
    rows = [
        [t.name, _actions(
            detail=reverse("tag_detail", args=[t.id]),
            edit=reverse("tag_edit", args=[t.id]),
            delete=reverse("tag_delete", args=[t.id]),
            confirm=f'¿Eliminar la etiqueta "{t.name}"?',
            next=request.get_full_path(),
        )]
        for t in Tag.objects.all()
    ]
    context = {
        "title": "Etiquetas",
        "headers_json": json.dumps(["Nombre", "Acciones"]),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps([]),
    }
    return render(request, "tag_list.html", context)


@login_required
def tag_form_view(request, pk=None):
    obj = get_object_or_404(Tag, pk=pk) if pk else None
    title = ("Editar " if obj else "Agregar nueva ") + "Etiqueta"
    if request.method == "POST":
        form = TagForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("tag_list")
    else:
        form = TagForm(instance=obj)
    return render(request, "tag_form.html", {"title": title, "form": form})


@login_required
def tag_detail_view(request, pk):
    """Detalle de una etiqueta con los productos que la usan."""
    obj = get_object_or_404(Tag, pk=pk)
    products = Product.objects.filter(tags=obj).select_related("category")
    context = {
        "title": f"Etiqueta: {obj.name}",
        "tag": obj,
        "products": products,
        "edit_url": reverse("tag_edit", args=[obj.id]),
        "list_url": reverse("tag_list"),
    }
    return render(request, "tag_detail.html", context)


@login_required
@require_POST
def tag_delete(request, pk):
    """Elimina una etiqueta. Los productos quedan sin esa etiqueta."""
    obj = get_object_or_404(Tag, pk=pk)
    products_count = obj.products.count()
    obj.delete()
    messages.success(request, f'Etiqueta "{obj.name}" eliminada correctamente.')
    if products_count:
        messages.info(
            request,
            f"Se quitó la etiqueta de {products_count} producto(s).",
        )
    return redirect(_next_url(request, reverse("tag_list")))


# --- ExpenseCategory ---

@login_required
def expensecategory_list_view(request):
    rows = [
        [ec.name, _actions(
            detail=reverse("expensecategory_detail", args=[ec.id]),
            edit=reverse("expensecategory_edit", args=[ec.id]),
            delete=reverse("expensecategory_delete", args=[ec.id]),
            confirm=f'¿Eliminar la categoría de gasto "{ec.name}"?',
            next=request.get_full_path(),
        )]
        for ec in ExpenseCategory.objects.all()
    ]
    context = {
        "title": "Categorías de Gastos",
        "headers_json": json.dumps(["Nombre", "Acciones"]),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps([]),
    }
    return render(request, "expensecategory_list.html", context)


@login_required
def expensecategory_form_view(request, pk=None):
    obj = get_object_or_404(ExpenseCategory, pk=pk) if pk else None
    title = ("Editar " if obj else "Agregar nueva ") + "Categoría de Gasto"
    if request.method == "POST":
        form = ExpenseCategoryForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("expensecategory_list")
    else:
        form = ExpenseCategoryForm(instance=obj)
    return render(request, "expensecategory_form.html", {"title": title, "form": form})


@login_required
def expensecategory_detail_view(request, pk):
    """Detalle de una categoría de gasto con sus gastos."""
    obj = get_object_or_404(ExpenseCategory, pk=pk)
    expenses = Expense.objects.filter(category=obj).order_by("-date", "-created_at")
    context = {
        "title": f"Categoría de gasto: {obj.name}",
        "expensecategory": obj,
        "expenses": expenses,
        "total": sum((e.amount for e in expenses), 0),
        "edit_url": reverse("expensecategory_edit", args=[obj.id]),
        "list_url": reverse("expensecategory_list"),
    }
    return render(request, "expensecategory_detail.html", context)


@login_required
@require_POST
def expensecategory_delete(request, pk):
    """Elimina una categoría de gasto. Los gastos quedan sin categoría."""
    obj = get_object_or_404(ExpenseCategory, pk=pk)
    expenses_count = Expense.objects.filter(category=obj).count()
    obj.delete()
    messages.success(request, f'Categoría de gasto "{obj.name}" eliminada correctamente.')
    if expenses_count:
        messages.info(
            request,
            f"{expenses_count} gasto(s) quedaron sin categoría.",
        )
    return redirect(_next_url(request, reverse("expensecategory_list")))


# --- OtherIncomeCategory ---

@login_required
def otherincomecategory_list_view(request):
    rows = [
        [oic.name, _actions(
            detail=reverse("otherincomecategory_detail", args=[oic.id]),
            edit=reverse("otherincomecategory_edit", args=[oic.id]),
            delete=reverse("otherincomecategory_delete", args=[oic.id]),
            confirm=f'¿Eliminar la categoría de otro ingreso "{oic.name}"?',
            next=request.get_full_path(),
        )]
        for oic in OtherIncomeCategory.objects.all()
    ]
    context = {
        "title": "Categorías de Otros Ingresos",
        "headers_json": json.dumps(["Nombre", "Acciones"]),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps([]),
    }
    return render(request, "otherincomecategory_list.html", context)


@login_required
def otherincomecategory_form_view(request, pk=None):
    obj = get_object_or_404(OtherIncomeCategory, pk=pk) if pk else None
    title = ("Editar " if obj else "Agregar nueva ") + "Categoría de Otro Ingreso"
    if request.method == "POST":
        form = OtherIncomeCategoryForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("otherincomecategory_list")
    else:
        form = OtherIncomeCategoryForm(instance=obj)
    return render(request, "otherincomecategory_form.html", {"title": title, "form": form})


@login_required
def otherincomecategory_detail_view(request, pk):
    """Detalle de una categoría de otro ingreso con sus ingresos."""
    obj = get_object_or_404(OtherIncomeCategory, pk=pk)
    incomes = OtherIncome.objects.filter(category=obj).order_by("-date", "-created_at")
    context = {
        "title": f"Categoría de otro ingreso: {obj.name}",
        "otherincomecategory": obj,
        "incomes": incomes,
        "total": sum((i.amount for i in incomes), 0),
        "edit_url": reverse("otherincomecategory_edit", args=[obj.id]),
        "list_url": reverse("otherincomecategory_list"),
    }
    return render(request, "otherincomecategory_detail.html", context)


@login_required
@require_POST
def otherincomecategory_delete(request, pk):
    """Elimina una categoría de otro ingreso. Los ingresos quedan sin categoría."""
    obj = get_object_or_404(OtherIncomeCategory, pk=pk)
    incomes_count = OtherIncome.objects.filter(category=obj).count()
    obj.delete()
    messages.success(request, f'Categoría "{obj.name}" eliminada correctamente.')
    if incomes_count:
        messages.info(
            request,
            f"{incomes_count} ingreso(s) quedaron sin categoría.",
        )
    return redirect(_next_url(request, reverse("otherincomecategory_list")))


# --- Customer ---

@login_required
def customer_list_view(request):
    rows = []
    for c in Customer.objects.select_related("department"):
        rows.append([
            c.name,
            c.whatsapp or "",
            c.department.name if c.department else "",
            "Sí" if c.active else "No",
            _actions(
                detail=reverse("customer_detail", args=[c.id]),
                edit=reverse("customer_edit", args=[c.id]),
                toggle=reverse("customer_toggle_active", args=[c.id]),
                active=c.active,
                delete=reverse("customer_delete", args=[c.id]),
                confirm=f'¿Eliminar el cliente "{c.name}"?',
                next=request.get_full_path(),
            ),
        ])
    context = {
        "title": "Clientes",
        "headers_json": json.dumps(
            ["Nombre", "WhatsApp", "Departamento", "Activo", "Acciones"]
        ),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps([]),
    }
    return render(request, "customer_list.html", context)


@login_required
def customer_form_view(request, pk=None):
    obj = get_object_or_404(Customer, pk=pk) if pk else None
    title = ("Editar " if obj else "Agregar nuevo ") + "Cliente"
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("customer_list")
    else:
        form = CustomerForm(instance=obj)
    return render(request, "customer_form.html", {"title": title, "form": form})


@login_required
def customer_detail_view(request, pk):
    """Detalle de un cliente con sus facturas de venta."""
    obj = get_object_or_404(Customer, pk=pk)
    invoices = (
        SaleInvoice.objects
        .filter(customer_obj=obj)
        .select_related("customer_obj")
        .order_by("-date", "-created_at")
    )
    context = {
        "title": f"Cliente: {obj.name}",
        "customer": obj,
        "invoices": invoices,
        "total_sold": sum((inv.get_total() for inv in invoices), 0),
        "edit_url": reverse("customer_edit", args=[obj.id]),
        "list_url": reverse("customer_list"),
    }
    return render(request, "customer_detail.html", context)


@login_required
@require_POST
def customer_toggle_active(request, pk):
    """Activa o desactiva un cliente desde la lista."""
    obj = get_object_or_404(Customer, pk=pk)
    obj.active = not obj.active
    obj.save(update_fields=["active"])
    verb = "activado" if obj.active else "desactivado"
    messages.success(request, f"Cliente {verb} correctamente.")
    return redirect(_next_url(request, reverse("customer_list")))


@login_required
@require_POST
def customer_delete(request, pk):
    """Elimina un cliente. Se bloquea si tiene facturas de venta asociadas."""
    obj = get_object_or_404(Customer, pk=pk)
    invoices_count = SaleInvoice.objects.filter(customer_obj=obj).count()
    if invoices_count:
        messages.error(
            request,
            f'No se puede eliminar el cliente "{obj.name}": tiene '
            f"{invoices_count} factura(s) de venta asociada(s). "
            "Desactívelo en su lugar.",
        )
        return redirect(_next_url(request, reverse("customer_list")))
    obj.delete()
    messages.success(request, f'Cliente "{obj.name}" eliminado correctamente.')
    return redirect(_next_url(request, reverse("customer_list")))


# --- Expense ---

@login_required
def expense_list_view(request):
    rows = []
    sort_values = []
    # Orden: los más recientes primero (`-created_at` desempata a igual fecha).
    for e in Expense.objects.select_related("category").order_by("-created_at"):
        rows.append([
            e.date.strftime("%d/%m/%Y"),
            e.category.name if e.category else "",
            e.description or "",
            _sortable_cell(e.amount),
            _actions(
                detail=reverse("expense_detail", args=[e.id]),
                edit=reverse("expense_edit", args=[e.id]),
                delete=reverse("expense_delete", args=[e.id]),
                confirm=f'¿Eliminar el gasto del {e.date.strftime("%d/%m/%Y")}?',
                next=request.get_full_path(),
            ),
        ])
        sort_values.append(["", "", "", float(e.amount), ""])
    context = {
        "title": "Gastos",
        "headers_json": json.dumps(
            ["Fecha", "Categoría", "Descripción", "Monto", "Acciones"]
        ),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps(sort_values),
    }
    return render(request, "expense_list.html", context)


@login_required
def expense_form_view(request, pk=None):
    obj = get_object_or_404(Expense, pk=pk) if pk else None
    title = ("Editar " if obj else "Agregar nuevo ") + "Gasto"
    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("expense_list")
    else:
        form = ExpenseForm(instance=obj)
    return render(request, "expense_form.html", {"title": title, "form": form})


@login_required
def expense_detail_view(request, pk):
    """Detalle de un gasto."""
    obj = get_object_or_404(Expense, pk=pk)
    context = {
        "title": f"Gasto: {obj.date.strftime('%d/%m/%Y')}",
        "expense": obj,
        "edit_url": reverse("expense_edit", args=[obj.id]),
        "list_url": reverse("expense_list"),
    }
    return render(request, "expense_detail.html", context)


@login_required
@require_POST
def expense_delete(request, pk):
    """Elimina un gasto."""
    obj = get_object_or_404(Expense, pk=pk)
    obj.delete()
    messages.success(request, "Gasto eliminado correctamente.")
    return redirect(_next_url(request, reverse("expense_list")))


# --- OtherIncome ---

@login_required
def otherincome_list_view(request):
    rows = []
    sort_values = []
    # Orden: fecha descendente y, a igual fecha, el más reciente primero.
    for oi in OtherIncome.objects.select_related("category").order_by("-date", "-created_at"):
        rows.append([
            oi.date.strftime("%d/%m/%Y"),
            oi.category.name if oi.category else "",
            oi.description or "",
            _sortable_cell(oi.amount),
            _actions(
                detail=reverse("otherincome_detail", args=[oi.id]),
                edit=reverse("otherincome_edit", args=[oi.id]),
                delete=reverse("otherincome_delete", args=[oi.id]),
                confirm=f'¿Eliminar el ingreso del {oi.date.strftime("%d/%m/%Y")}?',
                next=request.get_full_path(),
            ),
        ])
        sort_values.append(["", "", "", float(oi.amount), ""])
    context = {
        "title": "Otros Ingresos",
        "headers_json": json.dumps(
            ["Fecha", "Categoría", "Descripción", "Monto", "Acciones"]
        ),
        "data_json": json.dumps(rows),
        "sort_values_json": json.dumps(sort_values),
    }
    return render(request, "otherincome_list.html", context)


@login_required
def otherincome_form_view(request, pk=None):
    obj = get_object_or_404(OtherIncome, pk=pk) if pk else None
    title = ("Editar " if obj else "Agregar nuevo ") + "Otro Ingreso"
    if request.method == "POST":
        form = OtherIncomeForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("otherincome_list")
    else:
        form = OtherIncomeForm(instance=obj)
    return render(request, "otherincome_form.html", {"title": title, "form": form})


@login_required
def otherincome_detail_view(request, pk):
    """Detalle de un otro ingreso."""
    obj = get_object_or_404(OtherIncome, pk=pk)
    context = {
        "title": f"Otro ingreso: {obj.date.strftime('%d/%m/%Y')}",
        "otherincome": obj,
        "edit_url": reverse("otherincome_edit", args=[obj.id]),
        "list_url": reverse("otherincome_list"),
    }
    return render(request, "otherincome_detail.html", context)


@login_required
@require_POST
def otherincome_delete(request, pk):
    """Elimina un otro ingreso."""
    obj = get_object_or_404(OtherIncome, pk=pk)
    obj.delete()
    messages.success(request, "Otro ingreso eliminado correctamente.")
    return redirect(_next_url(request, reverse("otherincome_list")))


@login_required
def product_form_view(request, pk=None):
    """Vista dedicada para crear/editar productos con marca y múltiples fotos."""
    product = get_object_or_404(Product, pk=pk) if pk else None
    title = ("Editar " if product else "Agregar nuevo ") + "Producto"

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        formset = ProductImageFormSet(request.POST, request.FILES,
                                      instance=product)
        if form.is_valid() and formset.is_valid():
            product = form.save()
            formset.instance = product
            formset.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("product_detail", pk=product.id) if pk else redirect("product_list")
    else:
        form = ProductForm(instance=product)
        formset = ProductImageFormSet(instance=product)

    context = {
        "title": title,
        "form": form,
        "formset": formset,
    }
    return render(request, "product_form.html", context)


@login_required
def product_detail_view(request, pk):
    """Vista de detalle de un producto con sus fotos descargables."""
    product = get_object_or_404(Product, pk=pk)

    sales_stats = Sale.objects.filter(product=product).aggregate(
        total_sold=Sum("quantity"),
        total_revenue=Sum(F("quantity") * F("price")),
        last_sale=Max("invoice__date"),
    )
    purchases_stats = Purchase.objects.filter(product=product).aggregate(
        total_bought=Sum("quantity"),
        total_spent=Sum(F("quantity") * F("cost")),
        last_purchase=Max("invoice__date"),
    )

    unit_margin = (product.price - product.average_cost) if product.average_cost else 0
    margin_pct = (
        (unit_margin / product.price * 100) if product.price else 0
    )

    context = {
        "title": f"{product.name}",
        "product": product,
        "edit_url": reverse("product_edit", args=[product.id]),
        "list_url": reverse("product_list"),
        "inventory_value": product.stock * product.average_cost,
        "unit_margin": unit_margin,
        "margin_pct": margin_pct,
        "total_sold": sales_stats["total_sold"] or 0,
        "total_revenue": sales_stats["total_revenue"] or 0,
        "last_sale": sales_stats["last_sale"],
        "total_bought": purchases_stats["total_bought"] or 0,
        "total_spent": purchases_stats["total_spent"] or 0,
        "last_purchase": purchases_stats["last_purchase"],
    }
    return render(request, "product_detail.html", context)


@login_required
@require_POST
def product_toggle_active(request, pk):
    """Activa o desactiva un producto desde la lista, preservando el contexto."""
    product = get_object_or_404(Product, pk=pk)
    product.active = not product.active
    product.save(update_fields=["active"])
    verb = "activado" if product.active else "desactivado"
    messages.success(request, f"Producto {verb} correctamente.")

    next_url = request.POST.get("next") or reverse("product_list")
    return redirect(next_url)


# ===== Vistas de facturas (compra/venta con múltiples líneas) =====
class LineItemFormSet(BaseInlineFormSet):
    """Formset base de las líneas de factura.

    Las líneas sin producto se ignoran: la fila vacía inicial de
    `extra=1` y las que el usuario quitó desde la UI se marcan como
    borradas para que Django no las valide ni las guarde.

    Sin esto, la fila en blanco dispara los errores "Este campo es
    obligatorio" (product, quantity, cost) porque `quantity` y `cost`
    tienen valor inicial (1 y 0) y el formulario vacío difiere de él.
    """

    def _should_delete_form(self, form):
        # `super()` lee `cleaned_data`, que Django ya vació al guardar
        # las filas existentes: hay que tolerar su ausencia.
        data = getattr(form, "cleaned_data", None)
        if data is not None and data.get(DELETION_FIELD_NAME, False):
            return True
        # El producto se lee del POST crudo: está disponible tanto en
        # la validación como en el guardado.
        return not (self.data.get(form.add_prefix("product")) or "")


PurchaseItemFormSet = inlineformset_factory(
    PurchaseInvoice, Purchase, PurchaseItemForm,
    formset=LineItemFormSet, extra=1, can_delete=True,
)
SaleItemFormSet = inlineformset_factory(
    SaleInvoice, Sale, SaleItemForm,
    formset=LineItemFormSet, extra=1, can_delete=True,
)


@login_required
def purchase_invoice_form_view(request, pk=None):
    """Stub: la edición de facturas está deshabilitada. Usar Anular + Reactivar.

    La URL `/compras/<pk>/edit/` se conserva (devuelve 404) para que
    cualquier `reverse("purchase_invoice_edit", ...)` que quede en el
    código no rompa en tiempo de import, pero la funcionalidad de
    edición ya no existe: para corregir una factura hay que anularla y
    crear una nueva.
    """
    raise Http404("La edición de facturas está deshabilitada. Use Anular + Reactivar.")


@login_required
def sale_invoice_form_view(request, pk=None):
    """Stub: la edición de facturas está deshabilitada. Usar Anular + Reactivar."""
    raise Http404("La edición de facturas está deshabilitada. Use Anular + Reactivar.")


@login_required
def purchase_invoice_new_view(request):
    """Crear nueva factura de compra (la edición está deshabilitada)."""
    title = "Agregar nueva Factura de Compra"
    if request.method == "POST":
        form = PurchaseInvoiceForm(request.POST)
        formset = PurchaseItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            invoice = form.save()
            formset.instance = invoice
            formset.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("purchase_list")
    else:
        form = PurchaseInvoiceForm()
        formset = PurchaseItemFormSet()
    context = {
        "title": title,
        "form": form,
        "formset": formset,
        "kind": "purchase",
        # Se pasan los diccionarios; la etiqueta de plantilla `json_script`
        # los serializa de forma segura para el JS del formset.
        "product_prices_json": {
            p.id: str(p.price) for p in Product.objects.filter(active=True)
        },
        "product_costs_json": {
            p.id: str(p.average_cost) for p in Product.objects.filter(active=True)
        },
        "product_stocks_json": {
            p.id: p.stock for p in Product.objects.filter(active=True)
        },
    }
    return render(request, "invoice_form.html", context)


@login_required
def sale_invoice_new_view(request):
    """Crear nueva factura de venta (la edición está deshabilitada)."""
    title = "Agregar nueva Factura de Venta"
    if request.method == "POST":
        form = SaleInvoiceForm(request.POST)
        formset = SaleItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            invoice = form.save()
            formset.instance = invoice
            formset.save()
            messages.success(request, "Se ha guardado correctamente.")
            return redirect("sale_list")
    else:
        form = SaleInvoiceForm()
        formset = SaleItemFormSet()
    context = {
        "title": title,
        "form": form,
        "formset": formset,
        "kind": "sale",
        # Se pasan los diccionarios; la etiqueta de plantilla `json_script`
        # los serializa de forma segura para el JS del formset.
        "product_prices_json": {
            p.id: str(p.price) for p in Product.objects.filter(active=True)
        },
        "product_costs_json": {},
        "product_stocks_json": {
            p.id: p.stock for p in Product.objects.filter(active=True)
        },
    }
    return render(request, "invoice_form.html", context)


@login_required
@require_POST
def void_purchase_invoice(request, pk):
    """Anula una factura de compra: revierte stock y costo de las líneas."""
    invoice = get_object_or_404(PurchaseInvoice, pk=pk)
    reason = (request.POST.get("reason") or "").strip()
    if not reason:
        messages.error(request, "Debe ingresar una razón para anular la factura.")
        return redirect("purchase_invoice_detail", pk=pk)
    if invoice.voided:
        messages.info(request, "La factura ya estaba anulada.")
        return redirect("purchase_invoice_detail", pk=pk)
    invoice.void(request.user, reason)
    messages.success(request, f"Factura de compra #{pk} anulada correctamente.")
    return redirect("purchase_invoice_list")


@login_required
@require_POST
def void_sale_invoice(request, pk):
    """Anula una factura de venta: revierte stock de las líneas."""
    invoice = get_object_or_404(SaleInvoice, pk=pk)
    reason = (request.POST.get("reason") or "").strip()
    if not reason:
        messages.error(request, "Debe ingresar una razón para anular la factura.")
        return redirect("sale_invoice_detail", pk=pk)
    if invoice.voided:
        messages.info(request, "La factura ya estaba anulada.")
        return redirect("sale_invoice_detail", pk=pk)
    invoice.void(request.user, reason)
    messages.success(request, f"Factura de venta #{pk} anulada correctamente.")
    return redirect("sale_invoice_list")


@login_required
@require_POST
def reactivate_purchase_invoice(request, pk):
    """Reactiva una factura de compra anulada: recrea las líneas y reaplica stock/costo."""
    invoice = get_object_or_404(PurchaseInvoice, pk=pk)
    if not invoice.voided:
        messages.info(request, "La factura no está anulada.")
        return redirect("purchase_invoice_detail", pk=pk)
    invoice.reactivate()
    messages.success(request, f"Factura de compra #{pk} reactivada correctamente.")
    return redirect("purchase_invoice_detail", pk=pk)


@login_required
@require_POST
def reactivate_sale_invoice(request, pk):
    """Reactiva una factura de venta anulada: recrea las líneas y reaplica stock."""
    invoice = get_object_or_404(SaleInvoice, pk=pk)
    if not invoice.voided:
        messages.info(request, "La factura no está anulada.")
        return redirect("sale_invoice_detail", pk=pk)
    invoice.reactivate()
    messages.success(request, f"Factura de venta #{pk} reactivada correctamente.")
    return redirect("sale_invoice_detail", pk=pk)


@login_required
def purchase_invoice_detail_view(request, pk):
    """Vista de detalle de una factura de compra."""
    invoice = get_object_or_404(PurchaseInvoice, pk=pk)
    context = {
        "title": f"Factura de Compra #{invoice.id}",
        "invoice": invoice,
        "party_label": "Proveedor",
        "party": invoice.supplier,
        "kind": "purchase",
        "list_url": reverse("purchase_list"),
        "void_url": reverse("void_purchase_invoice", args=[invoice.id]),
        "reactivate_url": reverse("reactivate_purchase_invoice", args=[invoice.id]),
    }
    return render(request, "invoice_detail.html", context)


@login_required
def sale_invoice_detail_view(request, pk):
    """Vista de detalle de una factura de venta."""
    invoice = get_object_or_404(SaleInvoice, pk=pk)
    context = {
        "title": f"Factura de Venta #{invoice.id}",
        "invoice": invoice,
        "party_label": "Cliente",
        "party": invoice.customer_obj.name,
        "kind": "sale",
        "list_url": reverse("sale_list"),
        "void_url": reverse("void_sale_invoice", args=[invoice.id]),
        "reactivate_url": reverse("reactivate_sale_invoice", args=[invoice.id]),
    }
    return render(request, "invoice_detail.html", context)


def _top_products(since):
    """Top productos por ingresos desde la fecha dada.

    Las ventas históricas cuentan aunque el producto esté inactivo hoy:
    una venta es un hecho económico y no depende del estado actual del
    catálogo. El soft-delete solo afecta al catálogo actual
    (formularios de facturas nuevas, API pública, valor de inventario).
    """
    rows = (
        Sale.objects.filter(invoice__date__gte=since)
        .values("product__name", "product__category__name")
        .annotate(
            total_sold=Sum("quantity"),
            total_revenue=Sum(F("quantity") * F("price")),
        )
        .order_by("-total_revenue")[:10]
    )
    total_revenue = sum(r["total_revenue"] for r in rows) or 0
    for r in rows:
        r["percentage"] = (r["total_revenue"] / total_revenue * 100) if total_revenue else 0
    return list(rows)


def _period_label(start, end):
    """Ej: 'Ene 2026', 'Ene – Jun 2026' o 'Ene 2025 – Jun 2026' según el rango."""
    if start.year != end.year:
        return f"{start.strftime('%b %Y')} – {end.strftime('%b %Y')}"
    if start.month != end.month:
        return f"{start.strftime('%b')} – {end.strftime('%b %Y')}"
    return f"{start.strftime('%b %Y')}"


@login_required
def home(request):
    today_date = now().date()

    # ===== PERÍODOS CALENDARIO =====
    month_start = today_date.replace(day=1)
    prev_month_end = month_start - timedelta(days=1)
    prev_month_start = prev_month_end.replace(day=1)
    sem_start = today_date.replace(month=(7 if today_date.month > 6 else 1), day=1)
    year_start = today_date.replace(month=1, day=1)
    last30_date = today_date - timedelta(days=30)

    def growth_percentage(current, previous):
        if previous == 0:
            return 100 if current > 0 else 0
        return ((current - previous) / previous) * 100

    def sale_sum(start, end=None):
        qs = Sale.objects.filter(invoice__date__gte=start)
        if end:
            qs = qs.filter(invoice__date__lte=end)
        return qs.aggregate(total=Sum(F("quantity") * F("price")))["total"] or 0

    def cost_sum(start, end):
        return (
            Sale.objects.filter(invoice__date__range=[start, end])
            .aggregate(total=Sum(F("quantity") * F("cost")))["total"]
            or 0
        )

    # ===== INGRESOS Y COSTOS =====
    income_this_month = sale_sum(month_start, today_date)
    income_last_month = sale_sum(prev_month_start, prev_month_end)
    income_semester = sale_sum(sem_start, None)
    income_year = sale_sum(year_start, None)
    cost_this_month = cost_sum(month_start, today_date)

    # ===== GASTOS Y OTROS INGRESOS =====
    expenses_this_month = Expense.objects.filter(
        date__range=[month_start, today_date]
    ).aggregate(total=Sum("amount"))["total"] or 0
    expenses_last_month = Expense.objects.filter(
        date__gte=prev_month_start, date__lte=prev_month_end
    ).aggregate(total=Sum("amount"))["total"] or 0
    other_income_this_month = OtherIncome.objects.filter(
        date__range=[month_start, today_date]
    ).aggregate(total=Sum("amount"))["total"] or 0

    # ===== CLIENTES NUEVOS DEL MES =====
    new_customers_this_month = Customer.objects.filter(
        created_at__year=month_start.year,
        created_at__month=month_start.month,
    ).count()
    new_customers_last_month = Customer.objects.filter(
        created_at__year=prev_month_start.year,
        created_at__month=prev_month_start.month,
    ).count()

    # ===== GANANCIA DEL MES =====
    gross_profit_month = income_this_month - cost_this_month
    net_profit_month = (
        income_this_month + other_income_this_month
        - cost_this_month - expenses_this_month
    )
    gross_margin_pct = (gross_profit_month / income_this_month * 100) if income_this_month else 0
    net_margin_pct = (net_profit_month / income_this_month * 100) if income_this_month else 0

    # ===== INVENTARIO =====
    inventory_value = (
        Product.objects.filter(active=True)
        .annotate(value=F("stock") * F("average_cost"))
        .aggregate(total=Sum("value"))["total"] or 0
    )

    # ===== TOP PRODUCTOS (mes, semestre, año calendario) =====
    top_products_month = _top_products(month_start)
    top_products_semester = _top_products(sem_start)
    top_products_year = _top_products(year_start)

    # ===== TOP CATEGORÍAS (30 días) =====
    top_categories = (
        Sale.objects.filter(invoice__date__gte=last30_date)
        .values("product__category__name")
        .annotate(total_revenue=Sum(F("quantity") * F("price")))
        .order_by("-total_revenue")[:5]
    )

    # ===== OTROS INGRESOS POR CATEGORÍA (30 días) =====
    other_income_by_category = (
        OtherIncome.objects.filter(date__gte=last30_date)
        .values("category__name")
        .annotate(total_revenue=Sum("amount"))
        .order_by("-total_revenue")
    )

    # ===== TENDENCIA: INGRESOS POR MES (últimos 12 meses) =====
    twelve_months_ago = (today_date.replace(day=1) - timedelta(days=365)).replace(day=1)
    month_map = {
        m["month"]: float(m["total"])
        for m in (
            Sale.objects.filter(invoice__date__gte=twelve_months_ago)
            .annotate(month=TruncMonth("invoice__date"))
            .values("month")
            .annotate(total=Sum(F("quantity") * F("price")))
        )
    }

    monthly_labels = []
    monthly_values = []
    current = today_date.replace(day=1)
    for _ in range(12):
        monthly_labels.append(current.strftime("%b %y"))
        monthly_values.append(month_map.get(current, 0))
        current = (current - timedelta(days=1)).replace(day=1)
    monthly_labels.reverse()
    monthly_values.reverse()

    # ===== DATOS PARA GRÁFICOS =====
    category_labels = (
        [c["product__category__name"] or "Sin categoría"
         for c in top_categories]
        + [c["category__name"] or "Otros ingresos sin categoría"
           for c in other_income_by_category]
    )
    category_values = (
        [float(c["total_revenue"]) for c in top_categories]
        + [float(c["total_revenue"]) for c in other_income_by_category]
    )

    context = {
        "today": today_date,
        "month_label": month_start.strftime("%B %Y").capitalize(),
        "semester_label": _period_label(sem_start, today_date),
        "year_label": str(year_start.year),

        "income_this_month": income_this_month,
        "income_last_month": income_last_month,
        "income_semester": income_semester,
        "income_year": income_year,
        "growth_month": growth_percentage(income_this_month, income_last_month),

        "gross_profit_month": gross_profit_month,
        "gross_margin_pct": gross_margin_pct,
        "net_profit_month": net_profit_month,
        "net_margin_pct": net_margin_pct,
        "other_income_this_month": other_income_this_month,
        "expenses_this_month": expenses_this_month,
        "expenses_growth": growth_percentage(expenses_this_month, expenses_last_month),

        "new_customers_this_month": new_customers_this_month,
        "new_customers_last_month": new_customers_last_month,
        "new_customers_growth": growth_percentage(new_customers_this_month, new_customers_last_month),

        "inventory_value": inventory_value,

        "top_products_month": top_products_month,
        "top_products_semester": top_products_semester,
        "top_products_year": top_products_year,
        "top_products": [
            ("mes", top_products_month, "mes"),
            ("semestre", top_products_semester, "semestre"),
            ("año", top_products_year, "año"),
        ],

        "monthly_labels_json": json.dumps(monthly_labels),
        "monthly_values_json": json.dumps(monthly_values),
        "category_labels_json": json.dumps(category_labels),
        "category_values_json": json.dumps(category_values),
    }

    return render(request, "home.html", context)


def month_range_from_offset(month_offset):
    today = now().date()

    year = today.year
    month = today.month - month_offset

    while month <= 0:
        month += 12
        year -= 1

    first_day = date(year, month, 1)

    if month == 12:
        last_day = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        last_day = date(year, month + 1, 1) - timedelta(days=1)

    return first_day, last_day


@login_required
def month_result(request, month_offset=0):

    start, end = month_range_from_offset(month_offset)

    sale_filter = {"invoice__date__range": [start, end]}
    date_filter = {"date__range": [start, end]}

    # Ingresos y costos del mes
    income = (
        Sale.objects.filter(**sale_filter)
        .aggregate(total=Sum(F("quantity") * F("price")))
    )["total"] or 0

    costs = (
        Sale.objects.filter(**sale_filter)
        .aggregate(total=Sum(F("quantity") * F("cost")))
    )["total"] or 0

    expenses = (
        Expense.objects.filter(**date_filter)
        .aggregate(total=Sum("amount"))
    )["total"] or 0

    other_income = (
        OtherIncome.objects.filter(**date_filter)
        .aggregate(total=Sum("amount"))
    )["total"] or 0

    gross_profit = income - costs
    net_profit = income + other_income - costs - expenses

    # Desglose por categoría de producto
    income_by_category = list(
        Sale.objects.filter(**sale_filter)
        .values("product__category__name")
        .annotate(
            income=Sum(F("quantity") * F("price")),
            cost=Sum(F("quantity") * F("cost")),
        )
        .order_by("-income")
    )
    for row in income_by_category:
        row["gross"] = (row["income"] or 0) - (row["cost"] or 0)

    # Gastos del mes: lista detallada y agrupada por categoría
    expenses_list = list(
        Expense.objects.filter(**date_filter).order_by("-date", "-id")
    )

    expenses_by_category = (
        Expense.objects.filter(**date_filter)
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    # Otros ingresos del mes: lista detallada y agrupada por categoría
    other_income_list = list(
        OtherIncome.objects.filter(**date_filter).order_by("-date", "-id")
    )

    other_income_by_category = (
        OtherIncome.objects.filter(**date_filter)
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    # Márgenes como porcentaje sobre los ingresos
    def pct(part, whole):
        if whole == 0:
            return 0
        return (part / whole) * 100

    gross_margin_pct = pct(gross_profit, income)
    net_margin_pct = pct(net_profit, income)
    costs_pct = pct(costs, income)
    expenses_pct = pct(expenses, income)
    other_income_pct = pct(other_income, income)

    return render(request, "month_result.html", {
        "start": start,
        "end": end,
        "offset": month_offset,

        "income": income,
        "costs": costs,
        "expenses": expenses,
        "other_income": other_income,

        "gross_profit": gross_profit,
        "net_profit": net_profit,

        "income_by_category": income_by_category,
        "expenses_list": expenses_list,
        "expenses_by_category": expenses_by_category,
        "other_income_list": other_income_list,
        "other_income_by_category": other_income_by_category,

        "costs_pct": costs_pct,
        "gross_margin_pct": gross_margin_pct,
        "net_margin_pct": net_margin_pct,
        "expenses_pct": expenses_pct,
        "other_income_pct": other_income_pct,
    })


@login_required
def user_profile(request):
    return render(request, "user_profile.html", {
        "user": request.user
    })


@login_required
def export_data(request):
    from datetime import datetime

    models_to_export = [
        "Category", "Tag", "ExpenseCategory", "Product", "ProductImage",
        "Department", "Customer",
        "PurchaseInvoice", "Purchase", "SaleInvoice", "Sale",
        "VoidedInvoiceLine",
        "Expense", "OtherIncomeCategory", "OtherIncome",
    ]
    data = {
        "metadata": {
            "export_date": datetime.now().isoformat(),
            "version": "1.4",
            "model_count": len(models_to_export),
        },
        "data": {}
    }

    for model_name in models_to_export:
        model = apps.get_model("stock", model_name)
        queryset = model.objects.all()
        serialized_json = serializers.serialize("json", queryset)
        serialized_data = json.loads(serialized_json)
        data["data"][model_name] = serialized_data

    response = HttpResponse(json.dumps(data, indent=2, ensure_ascii=False),
                            content_type="application/json")
    response["Content-Disposition"] = 'attachment; filename="mi-stock-backup-{}.json"'.format(
        datetime.now().strftime("%Y%m%d-%H%M%S"))
    return response


@login_required
def import_data(request):
    if request.method == "POST" and request.FILES.get("backup_file"):
        uploaded_file = request.FILES["backup_file"]
        try:
            content = uploaded_file.read().decode("utf-8")
            data = json.loads(content)
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            messages.error(request, f"Error al leer el archivo: {e}")
            return redirect("home")

        # Importar en orden para respetar dependencias
        models_order = [
            "Category", "Tag", "ExpenseCategory", "Product", "ProductImage",
            "Department", "Customer",
            "PurchaseInvoice", "Purchase", "SaleInvoice", "Sale",
            "VoidedInvoiceLine",
            "Expense", "OtherIncomeCategory", "OtherIncome",
        ]
        imported_counts = {}

        for model_name in models_order:
            if model_name not in data.get("data", {}):
                continue
            serialized_list = data["data"][model_name]
            json_str = json.dumps(serialized_list)
            imported = 0
            for obj in serializers.deserialize("json", json_str):
                obj.save()
                imported += 1
            imported_counts[model_name] = imported

        messages.success(request, f"Datos importados exitosamente: {imported_counts}")
        return redirect("home")

    return render(request, "import_form.html")


# Períodos comunes de los reportes
REPORT_PERIODS = [
    ("hoy", "Hoy"),
    ("semana", "Semana"),
    ("mes", "Mes"),
    ("semestre", "Semestre"),
    ("año", "Año"),
    ("total", "Total"),
]


@login_required
def top_products_view(request, period='mes'):
    """Top de productos vendidos en un período."""
    today = now().date()
    week_date = today - timedelta(days=7)
    month_start = today.replace(day=1)
    sem_start = today.replace(month=(7 if today.month > 6 else 1), day=1)
    year_start = today.replace(month=1, day=1)

    if period == 'hoy':
        date_filter = {'invoice__date__gte': today}
        title = "Productos Más Vendidos - Hoy"
    elif period == 'semana':
        date_filter = {'invoice__date__gte': week_date}
        title = "Productos Más Vendidos - Última Semana"
    elif period == 'mes':
        date_filter = {'invoice__date__gte': month_start}
        title = "Productos Más Vendidos - Mes Actual"
    elif period == 'semestre':
        date_filter = {'invoice__date__gte': sem_start}
        title = "Productos Más Vendidos - Semestre Actual"
    elif period == 'año':
        date_filter = {'invoice__date__gte': year_start}
        title = "Productos Más Vendidos - Año Actual"
    elif period == 'total':
        date_filter = {}
        title = "Productos Más Vendidos - Total Histórico"
    else:
        raise Http404("Período no válido")

    top_products = (
        Sale.objects.filter(**date_filter)
        .values('product__name', 'product__category__name')
        .annotate(
            total_sold=Sum('quantity'),
            total_revenue=Sum(F('quantity') * F('price'))
        )
        .order_by('-total_revenue')
    )

    total_revenue_all = sum(r["total_revenue"] or 0 for r in top_products)

    rows = []
    sort_values = []
    for item in top_products:
        revenue = item['total_revenue'] or 0
        percentage = (revenue / total_revenue_all * 100
                      if total_revenue_all > 0 else 0)
        total_sold = item['total_sold'] or 0
        rows.append([
            item['product__name'],
            item['product__category__name'] or "Sin categoría",
            _sortable_cell(total_sold),
            _sortable_cell(revenue),
            f"{percentage:.2f}%",
        ])
        sort_values.append([
            "",
            "",
            float(total_sold),
            float(revenue),
            "",
        ])

    context = {
        'title': title,
        'headers_json': json.dumps(
            ["Producto", "Categoría", "Cantidad Vendida",
             "Ingresos Totales", "% por Ingresos"]
        ),
        'data_json': json.dumps(rows),
        'sort_values_json': json.dumps(sort_values),
        'period': period,
        'periods': REPORT_PERIODS,
    }
    return render(request, 'top_products.html', context)


@login_required
def sales_by_department(request, period='mes'):
    """Ventas agrupadas por departamento del cliente."""
    today = now().date()
    month_start = today.replace(day=1)
    sem_start = today.replace(month=(7 if today.month > 6 else 1), day=1)
    year_start = today.replace(month=1, day=1)

    if period == 'mes':
        date_filter = {'invoice__date__gte': month_start}
        title = "Ventas por Departamento - Mes Actual"
    elif period == 'semestre':
        date_filter = {'invoice__date__gte': sem_start}
        title = "Ventas por Departamento - Semestre Actual"
    elif period == 'año':
        date_filter = {'invoice__date__gte': year_start}
        title = "Ventas por Departamento - Año Actual"
    elif period == 'total':
        date_filter = {}
        title = "Ventas por Departamento - Total Histórico"
    else:
        raise Http404("Período no válido")

    rows = (
        Sale.objects.filter(
            **date_filter,
            invoice__customer_obj__isnull=False,
        )
        .values("invoice__customer_obj__department__name")
        .annotate(
            total_sold=Sum("quantity"),
            total_revenue=Sum(F("quantity") * F("price")),
        )
        .order_by("-total_revenue")
    )

    total_revenue_all = sum(r["total_revenue"] or 0 for r in rows)

    items = []
    sort_values = []
    for item in rows:
        total_revenue = item["total_revenue"] or 0
        total_sold = item["total_sold"] or 0
        percentage = (
            (total_revenue / total_revenue_all * 100)
            if total_revenue_all else 0
        )
        items.append([
            item["invoice__customer_obj__department__name"] or "Sin departamento",
            _sortable_cell(total_sold),
            _sortable_cell(total_revenue),
            f"{percentage:.2f}%",
        ])
        sort_values.append([
            "",
            float(total_sold),
            float(total_revenue),
            "",
        ])

    return render(request, "sales_by_department.html", {
        "title": title,
        "headers_json": json.dumps(
            ["Departamento", "Unidades Vendidas", "Ingresos Totales",
             "% por Ingresos"]
        ),
        "data_json": json.dumps(items),
        "sort_values_json": json.dumps(sort_values),
        "period": period,
        "periods": REPORT_PERIODS,
    })


@login_required
def sales_by_tag(request, period='mes'):
    """Ventas agrupadas por etiqueta del producto."""
    today = now().date()
    month_start = today.replace(day=1)
    sem_start = today.replace(month=(7 if today.month > 6 else 1), day=1)
    year_start = today.replace(month=1, day=1)

    if period == 'mes':
        date_filter = {'invoice__date__gte': month_start}
        title = "Ventas por Etiqueta - Mes Actual"
    elif period == 'semestre':
        date_filter = {'invoice__date__gte': sem_start}
        title = "Ventas por Etiqueta - Semestre Actual"
    elif period == 'año':
        date_filter = {'invoice__date__gte': year_start}
        title = "Ventas por Etiqueta - Año Actual"
    elif period == 'total':
        date_filter = {}
        title = "Ventas por Etiqueta - Total Histórico"
    else:
        raise Http404("Período no válido")

    rows = (
        Sale.objects.filter(
            **date_filter, product__tags__isnull=False
        )
        .values("product__tags__id", "product__tags__name")
        .annotate(
            total_sold=Sum("quantity"),
            total_revenue=Sum(F("quantity") * F("price")),
        )
        .order_by("-total_revenue")
    )

    total_revenue_all = sum(r["total_revenue"] or 0 for r in rows)

    items = []
    sort_values = []
    for item in rows:
        total_revenue = item["total_revenue"] or 0
        total_sold = item["total_sold"] or 0
        percentage = (
            (total_revenue / total_revenue_all * 100)
            if total_revenue_all else 0
        )
        items.append([
            item["product__tags__name"] or "Sin etiqueta",
            _sortable_cell(total_sold),
            _sortable_cell(total_revenue),
            f"{percentage:.2f}%",
        ])
        sort_values.append([
            "",
            float(total_sold),
            float(total_revenue),
            "",
        ])

    return render(request, "sales_by_tag.html", {
        "title": title,
        "headers_json": json.dumps(
            ["Etiqueta", "Unidades Vendidas", "Ingresos Totales",
             "% por Ingresos"]
        ),
        "data_json": json.dumps(items),
        "sort_values_json": json.dumps(sort_values),
        "period": period,
        "periods": REPORT_PERIODS,
    })