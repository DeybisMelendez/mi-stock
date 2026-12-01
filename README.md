# 📦 Mi Stock

**Mi Stock** es una aplicación web de gestión de inventario desarrollada con Django. Pensada para uso personal o pequeños negocios, permite registrar productos, controlar entradas (compras), salidas (ventas) y mantener actualizado el stock de forma automática. Utiliza el costo promedio para el cálculo de costos de productos.

---

## 🚀 Características

- Registro y clasificación de productos por categoría
- Control de compras (entradas) con registro de costos
- Control de gastos
- Control de ventas (salidas) con cálculo de ingresos
- Actualización automática del inventario
- Cálculo de subtotales y totales
- Cálculo de resultados mensuales automático
- Estadísticas y gráficos sencillos
- API pública de solo lectura para consultar productos disponibles (ver [`API.md`](API.md))
- Interfaz sencilla para comenzar rápidamente

---

## 🚀 Cómo ejecutarlo

El repositorio incluye un script que activa el entorno virtual y levanta el
servidor de desarrollo:

```bash
./run.sh                # http://127.0.0.1:8000
./run.sh 9000           # puerto personalizado
./run.sh 0.0.0.0 8000   # accesible desde la red local
```

Requisitos previos:

```bash
python3 -m venv .env
.env/bin/pip install -r requirements.txt
```

Además hace falta un archivo `.secret` en la raíz con las claves
`DJANGO_SECRET_KEY` y `DJANGO_DEBUG`.

Manualmente (con el entorno ya activo) también funciona:

```bash
source .env/bin/activate
python manage.py runserver
```

---

## 🛠️ Tecnologías usadas

- [Python 3.x](https://www.python.org/)
- CSS propio (tema oscuro, mobile-first, sin framework de estilos)
- JavaScript vanilla (sin framework)
- [Google Icons](https://fonts.googleapis.com/icon?family=Material+Icons)
- [Grid.js](https://gridjs.io/) (tablas)
- [Chart.js](https://www.chartjs.org/) (gráficos del dashboard)
- [Django 5.x](https://www.djangoproject.com/)
- SQLite (base de datos por defecto)