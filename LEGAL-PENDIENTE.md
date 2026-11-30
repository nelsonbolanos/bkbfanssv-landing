# Pendiente de revisión legal

`terminos.html` y `privacidad.html` son borradores (vigencia puesta: 30 nov 2026). Antes de cobrar en serio, un abogado
(idealmente con práctica en El Salvador) debe revisar:

1. **Video de FESABAL / Aloud Sports TV en un producto pagado sin acuerdo escrito.** Los clips salen de transmisiones
   públicas (YouTube de Aloud, FESABAL Streaming) y de grabaciones propias de esas transmisiones. Hoy no hay licencia ni
   permiso por escrito. Revisar derechos de autor y de transmisión, si basta el crédito + retiro a pedido, y si conviene
   un acuerdo (reparto, licencia o autorización) con FESABAL y con Aloud antes de vender. Lo mismo para los datos
   oficiales (planillas / play by play de FESABAL).
2. **Consentimiento de menores.** La compra la hace la madre, padre o tutor/a con casillas en la web (sin firma ni
   verificación de identidad o parentesco). Revisar si eso basta bajo la Ley Crecer Juntos y la normativa de datos
   personales, si hace falta un documento firmado, y qué hacer si el otro progenitor se opone.
3. **Roster enmascarado público.** `assets/rosters/*.json` es público: equipo, categoría, dorsal, iniciales enmascaradas
   ("A***a B***s"), código corto y número de partidos, de menores, sacado de datos públicos de FESABAL. No contiene
   nombres completos, pero equipo + dorsal + iniciales puede identificar a un niño/a. Validar si es aceptable, si hace
   falta un mecanismo de exclusión más visible (hoy: escribir por Instagram) o si conviene pedir el código por otra vía.
4. **Comercio desde Hypersolve Technologies FZCO (Dubái).** Cobro a consumidores salvadoreños en USD vía Stripe por un
   servicio prestado en El Salvador por bkbfanssv: protección al consumidor (Ley de Protección al Consumidor, derecho de
   retracto en ventas a distancia), facturación/impuestos en El Salvador y en EAU, quién figura como proveedor, y
   coherencia con la cláusula de ley aplicable (El Salvador).
5. **Política de reembolsos y retracto.** Reembolso total si no hay partidos con video, proporcional si hay menos de los
   mostrados; mensual sin reembolso del mes entregado. Validar contra el derecho de retracto.
6. **Plazos de conservación** (puestos: 12 meses después del fin del servicio) y plazos de respuesta a pedidos de
   borrado/acceso.
7. **Ausencia de nombre del jugador/a en el pedido**: confirmar que el código + correo del responsable bastan como
   registro del consentimiento.
