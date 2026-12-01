from django import forms
from .models import (
    Category, ExpenseCategory, Product, ProductImage,
    Purchase, Sale, Expense,
    PurchaseInvoice, SaleInvoice,
    OtherIncomeCategory, OtherIncome,
    Department, Customer,
    Tag,
)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
        }
        labels = {
            "name": "Nombre",
        }


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
        }
        labels = {
            "name": "Nombre",
        }


class ExpenseCategoryForm(forms.ModelForm):
    class Meta:
        model = ExpenseCategory
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
        }
        labels = {
            "name": "Nombre",
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "category", "description",
                  "stock", "price", "average_cost", "active", "tags"]
        labels = {
            "name": "Nombre",
            "category": "Categoría",
            "description": "Descripción",
            "stock": "Stock",
            "price": "Precio de venta",
            "average_cost": "Costo promedio",
            "active": "Activo",
            "tags": "Etiquetas",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "stock": forms.NumberInput(attrs={"class": "form-control"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "average_cost": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }


# Formset para gestionar múltiples fotos de un producto
ProductImageFormSet = forms.inlineformset_factory(
    Product, ProductImage,
    fields=["image"],
    extra=1, can_delete=True,
)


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
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }


class OtherIncomeCategoryForm(forms.ModelForm):
    class Meta:
        model = OtherIncomeCategory
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
        }
        labels = {
            "name": "Nombre",
        }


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


class OtherIncomeForm(forms.ModelForm):
    class Meta:
        model = OtherIncome
        fields = ["date", "category", "amount", "description"]
        labels = {
            "date": "Fecha",
            "category": "Categoría",
            "amount": "Monto",
            "description": "Descripción",
        }
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }


# ===== Facturas de compra =====
class PurchaseInvoiceForm(forms.ModelForm):
    class Meta:
        model = PurchaseInvoice
        fields = ["date", "supplier"]
        labels = {
            "date": "Fecha",
            "supplier": "Proveedor",
        }
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
            "supplier": forms.TextInput(attrs={"class": "form-control"}),
        }


class PurchaseItemForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ["product", "quantity", "cost"]
        labels = {
            "product": "Producto",
            "quantity": "Cantidad",
            "cost": "Costo",
        }
        widgets = {
            "quantity": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "cost": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(active=True)


# ===== Facturas de venta =====
class SaleInvoiceForm(forms.ModelForm):
    class Meta:
        model = SaleInvoice
        fields = ["date", "customer_obj"]
        labels = {
            "date": "Fecha",
            "customer_obj": "Cliente",
        }
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
            "customer_obj": forms.Select(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["customer_obj"].queryset = Customer.objects.filter(active=True).order_by("name")
        self.fields["customer_obj"].label_from_instance = lambda obj: obj.name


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