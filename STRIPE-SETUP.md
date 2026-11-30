# Stripe: los 3 Payment Links (cuenta Hypersolve Technologies FZCO)

`pedido.html` arma un número de pedido `BKB-XXXXXX` y redirige a
`<payment link>?client_reference_id=BKB-XXXXXX&prefilled_email=<correo del responsable>`.
Todo el pedido termina en Stripe: sin estas constantes el botón de pago no funciona, así que el sitio no se publica hasta tenerlas.

## 1. Productos y precios (Dashboard → Catálogo de productos → Añadir producto)

| Producto | Precio | Tipo |
|---|---|---|
| Highlights mensual · 1 jugador/a | 20.00 USD | Recurrente, mensual |
| Highlights temporada completa · 1 jugador/a | 60.00 USD | Pago único |
| Highlights temporada pasada · 1 jugador/a | 60.00 USD | Pago único |

Descripción sugerida (sale en el checkout y en el recibo): "Paquete privado de highlights de bkbfanssv. Anuario en PDF al
pagar; clips en máximo 24 horas." (mensual: "Hasta 4 partidos con video al mes; cada uno en máximo 72 h.").

## 2. Un Payment Link por producto (Dashboard → Payment Links → Nuevo)

Para cada uno de los 3:

1. Producto: el del paso 1, cantidad fija 1 (sin "permitir ajustar cantidad").
2. **Campos personalizados** (Opciones → Añadir campo personalizado, tipo Texto, obligatorios):
   - `Código del jugador/a` (etiqueta exacta; el pedido lo muestra, p. ej. `53B707`).
   - `Equipo y dorsal` (p. ej. `CAPITALINAS B.C. 16F #4`).
3. **Recopilar**: correo (viene prellenado), teléfono opcional. Dirección de facturación: automática. No pedir dirección
   de envío.
4. **Términos del servicio**: Configuración → Public details → Términos del servicio =
   `https://bkbfanssv.info/terminos.html` y Política de privacidad = `https://bkbfanssv.info/privacidad.html`. Luego, en el
   Payment Link, activar "Requerir que los clientes acepten sus términos del servicio".
5. **Después del pago** → "No mostrar página de confirmación; redirigir a su sitio web":
   `https://bkbfanssv.info/gracias.html`.
6. Moneda USD. Métodos: tarjeta (y los que la cuenta tenga activos).
7. Mensual: en Configuración → Facturación → Portal de clientes, activar cancelación de suscripciones y el link de
   inicio de sesión del portal (para que la familia cancele sola). Correos de recibo: Configuración → Correos de
   clientes → "Pagos exitosos" activado.

## 3. Pegar los links

En `pedido.html`, script del final:

```js
var STRIPE_MENSUAL = "https://buy.stripe.com/...";
var STRIPE_TEMPORADA = "https://buy.stripe.com/...";
var STRIPE_PASADA = "https://buy.stripe.com/...";
```

## 4. Cómo se ve el pedido en Stripe

- `client_reference_id` del Checkout Session = número de pedido `BKB-XXXXXX` (Pagos → el pago → Checkout Session; también
  en el evento `checkout.session.completed`).
- Los campos personalizados quedan en el mismo Checkout Session (`custom_fields`).
- Con eso se busca el pedido que la familia vio (plan, temporada, equipo, dorsal, código) y se arma la carpeta.

## 5. Prueba

Crear primero los links en modo de prueba, pegar en una copia local, pagar con `4242 4242 4242 4242`, comprobar que llega
a `gracias.html` con el número de pedido y que `client_reference_id` aparece en el pago. Después repetir en modo real.
