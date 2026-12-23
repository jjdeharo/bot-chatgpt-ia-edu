# Lo que aprenden las revisiones del spam

Lo lee el Mochuelo al empezar cada revisión semanal del spam (`nas/NORMAS-spam.md`, ADR 0064). Aquí van los casos
sueltos que esperan a ver si se repiten y lo aprendido sobre cómo probar una regla.

## Casos sueltos que esperan a ver si vuelven

Revisados el 04-12-2026 con el registro de administradores del 29-10 al 04-12-2026; ninguno justificaba todavía
una regla.

- **Publicidad de Muse con código de invitación**, dos cuentas: «Zurdo Diaz» (ChatGPT-IA-edu, 20-11-2026), que se
  presentó ofreciendo invitaciones sin código ni enlace, y «David Diaz» (Vibe Coding Educativo, 25 y 27-11-2026), que
  primero comentó un recurso y dos días después dejó un código y `https://muse.ai/join` respondiendo a Felip. Textos
  en buen castellano, escritos con IA, que comentan lo del grupo. Una regla «código de invitación + enlace» cazaba a
  David y no a Zurdo, y a David ya no lo habría tomado por nuevo (había escrito antes). Si vuelve, mirar si el
  patrón común es la invitación a probar algo en el primer mensaje.
- **El mismo enlace de Instagram o Facebook tres veces en un minuto** («Mente productiva», ChatGPT-IA-edu,
  10 y 11-11-2026), y las flechas repetidas de «J G» (02-11-2026). Desde el 04-12-2026 lo quita la regla del mismo texto
  tres veces, que sustituyó a la de la ráfaga. Ya no está pendiente.
- **Tres fotos a las 3:25 de alguien que no había escrito desde que entró en 2024** («José Manuel Robles»,
  ChatGPT-IA-edu, 26-11-2026): parece una cuenta robada; el registro no guarda las imágenes.

Revisados el 09-12-2026 (registro del 04-12 al 09-12-2026):

- **Un enlace suelto a una web de imágenes con IA**: «Rober G» (@Roberg_oficiall), 06-12-2026, `https://aigrok.art`
  con «Una maravilla 😍» en ChatGPT-IA-edu y el enlace solo, dos veces, en VCE, en tres minutos. Una regla «el
  mensaje es solo un enlace» no vale: da 189 falsos positivos (mucha gente llega compartiendo una noticia o un
  vídeo). Si vuelve, mirar si se repite el dominio o la misma cuenta en varios grupos a la vez.
- **Cuentas de nombre y apellido en inglés que entran sin escribir** (Amanda White, Paul Roberts, Melissa Garcia,
  ChatGPT-IA-edu, 04-12-2026), como las de la red que vende créditos de API ese mismo día. La regla `perfil-credito`
  no ha actuado nunca: si esa red vuelve, comprobar si la descripción de su perfil la caza.

Revisados el 16-12-2026 (registro del 09-12 al 16-12-2026): solo dos cuentas, las dos sin texto (casilla C). Ningún
caso nuevo pendiente. «Rober G» (aigrok.art) y la red de los créditos de API no han vuelto.

Visto por el agente del portátil con Juanjo el 23-12-2026, antes de la revisión de ese día. Los casos de fotos («AntVargRey»,
«Helena Garcia», «José Manuel Robles» y la cuenta de eXeLearning del 23-12) y el sticker chino repetido ya tienen
regla desde la versión 1.52.0 (ADR 0033): no hay que volver a proponerla. Siguen como casos sueltos:

- **Un enlace `t.me/boost/…` a un canal ajeno** («Maxoumillions», eXeLearning, 16-12-2026), su único mensaje.
- **Venta de hackeo de cuentas y tarjetas clonadas** («Jay cracker», nombre en letras decorativas, EduMedia-IAG,
  21-12-2026), en castellano, nada más entrar.
- **Una sola foto sin texto** de una cuenta dormida: no se distingue de lo que hace la gente; no hay regla.

El registro del NAS no guarda las imágenes, pero Telegram sí durante dos días: con la cuenta de Juanjo se pueden ver las
borradas (`iter_admin_log` de Telethon, `download_media`).

## Cómo se prueba una regla

- `spam.py probar 'REGEX'`, con la regla escrita igual que irá en `antispam.py` (sin distinguir mayúsculas).
- «mi perfil» en castellano da un falso positivo: lo escribió en 2024, en su primer mensaje, alguien que preguntaba
  por la GPT Store. La remisión al perfil se queda en inglés.
