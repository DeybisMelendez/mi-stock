/* ============================================================
 * Mi Stock — JavaScript de la aplicación (vanilla, sin AlpineJS)
 *
 * Cada módulo se auto-inicializa a partir de atributos data-*.
 * Todos son idempotentes: se pueden reejecutar sin duplicar
 * listeners.
 *
 * Módulos:
 *   - drawer        Menú lateral (abrir/cerrar, Esc, foco)
 *   - tabs          Pestañas
 *   - gallery       Galería de imágenes de producto
 *   - dismiss       Popups de mensajes (cierre manual y automático)
 *   - autosubmit    Auto-envío de formularios (filtros)
 *   - lines         Formset de líneas de factura (subtotales, quitar filas)
 *   - photos        Formset de fotos de producto
 * ============================================================ */
(function () {
    "use strict";

    /* --- Utilidades ------------------------------------- */

    function all(selector, scope) {
        return Array.prototype.slice.call(
            (scope || document).querySelectorAll(selector)
        );
    }

    function on(element, event, handler, options) {
        if (element) {
            element.addEventListener(event, handler, options);
        }
    }

    function money(value) {
        return (
            "C$ " +
            Number(value || 0).toLocaleString("es-NI", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
            })
        );
    }

    /* Lee un bloque <script type="application/json" id="..."> generado
     * con la etiqueta de plantilla `json_script`. Devuelve {} si no existe. */
    function readJSON(id) {
        var el = document.getElementById(id);
        if (!el) return {};
        try {
            return JSON.parse(el.textContent) || {};
        } catch (e) {
            return {};
        }
    }

    /* Devuelve un clon utilizable del contenido de un <template>.
     * El contenido de un template vive en .content (DocumentFragment),
     * así que clonar el template directamente daría un elemento vacío. */
    function templateRow(template) {
        if (!template) return null;
        var fragment = template.content ? template.content : template;
        var wrapper = document.createElement("div");
        wrapper.appendChild(fragment.cloneNode(true));
        return wrapper.firstElementChild;
    }

    /* --- Drawer ----------------------------------------- */
    /* Atributos: data-drawer-toggle (botón), data-drawer (panel),
     *             data-drawer-close (botón dentro del panel),
     *             data-drawer-backdrop (overlay) */
    function initDrawer() {
        var panel = document.querySelector("[data-drawer]");
        if (!panel) return;

        var backdrop = document.querySelector("[data-drawer-backdrop]");
        var toggles = all("[data-drawer-toggle]");
        var closes = all("[data-drawer-close]");
        var lastFocused = null;

        function isOpen() {
            return panel.classList.contains("is-open");
        }

        function open() {
            lastFocused = document.activeElement;
            panel.classList.add("is-open");
            panel.removeAttribute("inert");
            panel.setAttribute("aria-hidden", "false");
            if (backdrop) {
                backdrop.classList.add("is-open");
                backdrop.removeAttribute("hidden");
            }
            document.body.classList.add("is-locked");
            toggles.forEach(function (btn) {
                btn.setAttribute("aria-expanded", "true");
            });
            var first = panel.querySelector("a, button");
            if (first) first.focus();
        }

        function close() {
            panel.classList.remove("is-open");
            panel.setAttribute("aria-hidden", "true");
            panel.setAttribute("inert", "");
            if (backdrop) {
                backdrop.classList.remove("is-open");
                backdrop.setAttribute("hidden", "");
            }
            document.body.classList.remove("is-locked");
            toggles.forEach(function (btn) {
                btn.setAttribute("aria-expanded", "false");
            });
            if (lastFocused && lastFocused.focus) lastFocused.focus();
        }

        function toggle() {
            if (isOpen()) {
                close();
            } else {
                open();
            }
        }

        toggles.forEach(function (btn) {
            on(btn, "click", toggle);
        });
        closes.forEach(function (btn) {
            on(btn, "click", close);
        });
        on(backdrop, "click", close);

        on(document, "keydown", function (event) {
            if (event.key === "Escape" && isOpen()) {
                close();
            }
        });

        // Cierra el drawer al navegar (enlace interno).
        on(panel, "click", function (event) {
            var link = event.target.closest("a");
            if (link && !link.hasAttribute("data-drawer-keep")) {
                close();
            }
        });
    }

    /* --- Tabs ------------------------------------------- */
    /* Atributos: data-tabs (contenedor), data-tab="clave" (botón),
     *             data-tab-panel="clave" (panel),
     *             data-tabs-url="true" (sincroniza con la URL). */
    function initTabs() {
        all("[data-tabs]").forEach(function (root) {
            if (root.dataset.tabsReady === "1") return;
            root.dataset.tabsReady = "1";

            var syncUrl = root.dataset.tabsUrl === "true";
            var buttons = all("[data-tab]", root);
            // Los paneles pueden ser hermanos del nav (no descendientes),
            // así que se buscan desde el contenedor del nav.
            var scope = root.closest("[data-tabs-scope]") || root.parentElement || document;
            var panels = all("[data-tab-panel]", scope);

            function activate(key, updateUrl) {
                buttons.forEach(function (btn) {
                    var isActive = btn.dataset.tab === key;
                    btn.classList.toggle("is-active", isActive);
                    btn.setAttribute("aria-selected", isActive ? "true" : "false");
                    if ("hidden" in btn.dataset) {
                        btn.tabIndex = isActive ? 0 : -1;
                    }
                });
                panels.forEach(function (panel) {
                    panel.hidden = panel.dataset.tabPanel !== key;
                });

                if (syncUrl && updateUrl) {
                    var url = new URL(window.location.href);
                    url.searchParams.set("tab", key);
                    window.history.replaceState({}, "", url);
                }
            }

            buttons.forEach(function (btn) {
                on(btn, "click", function () {
                    activate(btn.dataset.tab, true);
                });
            });

            // Estado inicial: por el ?tab= de la URL o el botón activo.
            var params = new URLSearchParams(window.location.search);
            var initial = params.get("tab");
            if (!initial) {
                var active = buttons.filter(function (b) {
                    return b.classList.contains("is-active");
                })[0];
                initial = active ? active.dataset.tab : null;
            }
            if (initial) {
                activate(initial, false);
            }
        });
    }

    /* --- Galería de imágenes ---------------------------- */
    /* Atributos: data-gallery (contenedor), data-gallery-main (img),
     *             data-gallery-thumb (botón), data-gallery-src (url). */
    function initGallery() {
        all("[data-gallery]").forEach(function (root) {
            if (root.dataset.galleryReady === "1") return;
            root.dataset.galleryReady = "1";

            var main = root.querySelector("[data-gallery-main]");
            var thumbs = all("[data-gallery-thumb]", root);

            thumbs.forEach(function (thumb) {
                on(thumb, "click", function () {
                    var src = thumb.dataset.gallerySrc;
                    if (main && src) {
                        main.src = src;
                    }
                    thumbs.forEach(function (t) {
                        t.classList.toggle("is-active", t === thumb);
                        t.setAttribute("aria-selected", t === thumb ? "true" : "false");
                    });
                });
            });
        });
    }

    /* --- Popups de mensajes (toasts) --------------------- */
    /* Atributos:
     *   data-dismiss        mensaje (popup flotante)
     *   data-dismiss-close  botón "✕" para cerrarlo
     *   data-toast-stack    contenedor de los popups
     *
     * Los mensajes de éxito e información se cierran solos a los pocos
     * segundos. Los de error y advertencia se quedan hasta que el
     * usuario los cierre: son importantes y no deben pasar desapercibidos.
     */
    function initDismiss() {
        var AUTO_CLOSE_MS = 5000;
        var EXIT_ANIM_MS = 200;

        all("[data-dismiss]").forEach(function (el) {
            if (el.dataset.dismissReady === "1") return;
            el.dataset.dismissReady = "1";

            var timer = null;

            // Quita el popup del DOM tras la animación de salida.
            function close() {
                if (timer) {
                    clearTimeout(timer);
                    timer = null;
                }
                if (!el.isConnected) return;
                el.classList.add("is-leaving");
                window.setTimeout(function () {
                    if (el.parentNode) el.parentNode.removeChild(el);
                }, EXIT_ANIM_MS);
            }

            on(el, "click", function (event) {
                if (event.target.closest("[data-dismiss-close]")) {
                    close();
                }
            });

            // Solo se auto-cierran los mensajes no críticos.
            var isCritical = el.classList.contains("toast--error") ||
                el.classList.contains("toast--warning");
            if (!isCritical) {
                timer = window.setTimeout(close, AUTO_CLOSE_MS);
            }
        });
    }

    /* --- Auto-envío de formularios ----------------------- */
    /* Atributos: data-autosubmit (select dentro del form). */
    function initAutoSubmit() {
        all("[data-autosubmit]").forEach(function (el) {
            if (el.dataset.autosubmitReady === "1") return;
            el.dataset.autosubmitReady = "1";

            on(el, "change", function () {
                if (el.form) el.form.submit();
            });
        });
    }

    /* --- Formset de líneas de factura ------------------- */
    /* Atributos:
     *   data-lines            contenedor del formset
     *   data-lines-kind       "purchase" | "sale"
     *   data-lines-add        botón "+ Agregar línea"
     *   data-lines-remove     botón "✕" para quitar una fila
     *   data-lines-source     template de la fila vacía
     *   data-lines-body       tbody donde se clonan las filas
     *   data-lines-total      celda del total general
     *   data-lines-empty      mensaje cuando no quedan filas
     * Los precios/costos/stocks se leen de bloques <script type="application/json">
     * con id "ms-prices", "ms-costs" y "ms-stocks" (generados con json_script).
     */
    function initLines() {
        all("[data-lines]").forEach(function (root) {
            if (root.dataset.linesReady === "1") return;
            root.dataset.linesReady = "1";

            var kind = root.dataset.linesKind || "sale";
            var prices = readJSON("ms-prices");
            var costs = readJSON("ms-costs");
            var stocks = readJSON("ms-stocks");

            var body = root.querySelector("[data-lines-body]") || document.querySelector("[data-lines-body]");
            // El <template> puede estar fuera del contenedor (es hermano),
            // así que se busca en el documento si no aparece dentro.
            var source = root.querySelector("[data-lines-source]") || document.querySelector("[data-lines-source]");
            var addBtn = root.querySelector("[data-lines-add]") || document.querySelector("[data-lines-add]");
            var totalOut = root.querySelector("[data-lines-total]") || document.querySelector("[data-lines-total]");
            // TOTAL_FORMS lo genera management_form; se localiza por prefijo.
            var prefix = root.dataset.linesPrefix;
            var totalForms = prefix
                ? document.getElementById("id_" + prefix + "-TOTAL_FORMS")
                : null;
            var emptyOut = root.querySelector("[data-lines-empty]") || document.querySelector("[data-lines-empty]");
            var rows = {};

            function rowKey(row) {
                var sel = row.querySelector('[name$="-product"]');
                return sel ? sel.name.replace(/-product$/, "") : null;
            }

            function inputOf(row, suffix) {
                return row.querySelector('[name$="-' + suffix + '"]');
            }

            function snapshot(row) {
                var key = rowKey(row);
                if (!key) return;
                var productSel = inputOf(row, "product");
                var qty = inputOf(row, "quantity");
                var price = inputOf(row, "price");
                var cost = inputOf(row, "cost");
                rows[key] = {
                    productId: productSel ? parseInt(productSel.value || "0", 10) : 0,
                    quantity: qty ? parseFloat(qty.value || "0") : 0,
                    unitPrice: price ? parseFloat(price.value || "0") : 0,
                    cost: cost ? parseFloat(cost.value || "0") : 0,
                };
            }

            function subtotal(key) {
                var row = rows[key];
                if (!row) return 0;
                if (kind === "purchase") return row.quantity * row.cost;
                return row.quantity * row.unitPrice;
            }

            function priceHint(key) {
                var row = rows[key];
                if (!row || !row.productId) return "";
                var price = parseFloat(prices[row.productId] || 0);
                var stock = stocks[row.productId];
                var suffix = stock === undefined ? "" : " (stock: " + stock + ")";
                return "Sugerido: C$ " + price.toFixed(2) + suffix;
            }

            function updateTotal() {
                if (!totalOut) return;
                var sum = Object.keys(rows).reduce(function (acc, key) {
                    return acc + subtotal(key);
                }, 0);
                totalOut.textContent = money(sum);
            }

            function refreshRow(row) {
                var key = rowKey(row);
                if (!key) return;
                snapshot(row);
                var hint = row.querySelector("[data-lines-hint]");
                if (hint) hint.textContent = priceHint(key);
                var sub = row.querySelector("[data-lines-subtotal]");
                if (sub) sub.textContent = money(subtotal(key));
                updateTotal();
            }

            function autofillPrice(row) {
                if (kind !== "sale") return;
                var priceInput = inputOf(row, "price");
                if (!priceInput) return;
                var key = rowKey(row);
                if (!key) return;
                // Se toma el producto directamente del input: `rows` puede
                // tener el snapshot anterior al cambio.
                var productSel = inputOf(row, "product");
                var productId = productSel ? parseInt(productSel.value || "0", 10) : 0;
                if (!productId) return;
                var suggested = parseFloat(prices[productId] || 0);
                priceInput.value = suggested > 0 ? suggested.toFixed(2) : "";
            }

            function onRowChange(event) {
                var row = event.target.closest("tr.item-row");
                if (!row) return;
                if (event.target.matches('[name$="-product"]')) {
                    // Autofill primero (escribe el precio), luego snapshot.
                    autofillPrice(row);
                }
                snapshot(row);
                refreshRow(row);
            }

            function addRow() {
                if (!source || !body || !totalForms) return;
                var count = parseInt(totalForms.value, 10) || 0;
                // El contenido de un <template> vive en .content: hay que
                // clonar ese fragmento, no el template en sí.
                var clone = templateRow(source);
                if (!clone) return;
                var formKey = "items-" + count;
                clone.innerHTML = clone.innerHTML
                    .replace(/__FORMKEY__/g, formKey)
                    .replace(/__prefix__/g, count);
                body.appendChild(clone);
                totalForms.value = count + 1;

                on(clone, "input", function () {
                    snapshot(clone);
                    refreshRow(clone);
                });
                on(clone, "change", onRowChange);
                snapshot(clone);
                autofillPrice(clone);
                refreshRow(clone);
                updateEmptyState();
            }

            /* Renumera las filas para que sus índices sean contiguos
             * (0, 1, 2, ...). Django exige índices contiguos en el
             * formset: si queda un hueco, el ManagementForm es inválido
             * y la factura no se guarda. */
            function reindex() {
                var list = all("tr.item-row", body);
                // El prefijo se escapa: puede contener caracteres con
                // significado en una expresión regular.
                var safePrefix = prefix.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
                var reName = new RegExp("^" + safePrefix + "-(\\d+)-");
                var reId = new RegExp("^id_" + safePrefix + "-(\\d+)-");
                list.forEach(function (row, index) {
                    all("input, select, textarea", row).forEach(function (field) {
                        if (!field.name) return;
                        field.name = field.name.replace(reName, prefix + "-" + index + "-");
                        if (field.id) {
                            field.id = field.id.replace(reId, "id_" + prefix + "-" + index + "-");
                        }
                    });
                    row.dataset.idx = index;
                });
                if (totalForms) totalForms.value = list.length;
            }

            /* Quita una fila del formulario y recalcula el total.
             * No hay confirmación: la factura es nueva, la acción es
             * reversible con "Agregar línea". */
            function removeRow(row) {
                if (!row || !body) return;
                var key = rowKey(row);
                if (key) delete rows[key];
                row.parentNode.removeChild(row);
                reindex();
                // Se reconstruye el snapshot: las claves cambiaron al
                // renumerar y el subtotal de cada fila debe recalcularse.
                rows = {};
                all("tr.item-row", body).forEach(function (r) {
                    snapshot(r);
                    refreshRow(r);
                });
                updateEmptyState();
                updateTotal();
            }

            function updateEmptyState() {
                if (!emptyOut) return;
                var hasRows = all("tr.item-row", body).length > 0;
                emptyOut.classList.toggle("hidden", hasRows);
            }

            // Inicialización de las filas existentes.
            all("tr.item-row", body).forEach(function (row) {
                snapshot(row);
                if (kind === "sale") autofillPrice(row);
                refreshRow(row);
                on(row, "input", function () {
                    snapshot(row);
                    refreshRow(row);
                });
                on(row, "change", onRowChange);
            });

            on(addBtn, "click", addRow);

            // Botón de quitar línea. Delegado en el tbody para que
            // funcione también con las filas clonadas.
            on(body, "click", function (event) {
                var btn = event.target.closest("[data-lines-remove]");
                if (!btn) return;
                var row = btn.closest("tr.item-row");
                if (row) removeRow(row);
            });

            updateEmptyState();
            updateTotal();
        });
    }

    /* --- Formset de fotos de producto ------------------- */
    /* Atributos:
     *   data-photos         contenedor
     *   data-photos-add     botón "+ Agregar foto"
     *   data-photos-source  template de la fila vacía
     *   data-photos-body    contenedor donde se clonan las filas
     *   data-photos-prefix  prefijo del formset (para TOTAL_FORMS)
     */
    function initPhotos() {
        all("[data-photos]").forEach(function (root) {
            if (root.dataset.photosReady === "1") return;
            root.dataset.photosReady = "1";

            var source = root.querySelector("[data-photos-source]") || document.querySelector("[data-photos-source]");
            var body = root.querySelector("[data-photos-body]") || document.querySelector("[data-photos-body]");
            var addBtn = root.querySelector("[data-photos-add]") || document.querySelector("[data-photos-add]");
            var prefix = root.dataset.photosPrefix;
            var totalForms = prefix
                ? document.getElementById("id_" + prefix + "-TOTAL_FORMS")
                : null;

            on(addBtn, "click", function () {
                if (!source || !body || !totalForms) return;
                var count = parseInt(totalForms.value, 10) || 0;
                var clone = templateRow(source);
                if (!clone) return;
                clone.innerHTML = clone.innerHTML.replace(/__prefix__/g, count);
                body.appendChild(clone);
                totalForms.value = count + 1;
            });
        });
    }

    /* --- Inicialización --------------------------------- */
    function initAll() {
        initDrawer();
        initTabs();
        initGallery();
        initDismiss();
        initAutoSubmit();
        initLines();
        initPhotos();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAll);
    } else {
        initAll();
    }

    window.MiStock = {
        init: initAll,
        money: money,
    };
})();
