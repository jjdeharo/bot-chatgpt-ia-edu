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
  10 y 11-11-2026), y las flechas repetidas de «J G» (02-11-2026). La regla de la ráfaga se retiró el 04-12-2026; si
  vuelve spam así, la candidata es «el mismo texto tres veces en los primeros 15 minutos»: ninguna cuenta legítima lo
  ha hecho en la historia de los grupos.
- **Tres fotos a las 3:25 de alguien que no había escrito desde que entró en 2024** («José Manuel Robles»,
  ChatGPT-IA-edu, 26-11-2026): parece una cuenta robada; el registro no guarda las imágenes.

## Cómo se prueba una regla

- `spam.py probar 'REGEX'`, con la regla escrita igual que irá en `antispam.py` (sin distinguir mayúsculas).
- «mi perfil» en castellano da un falso positivo: lo escribió en 2024, en su primer mensaje, alguien que preguntaba
  por la GPT Store. La remisión al perfil se queda en inglés.
