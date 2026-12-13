# Pibble Bot — Pibble Community

Bot modular para Discord, Python 3.11+, discord.py 2.x y SQLite. Esta rama incluye una primera versión funcional ampliada. No se debe interpretar como que todas las funciones comerciales de la especificación están terminadas: los módulos no listados abajo siguen pendientes o requieren integración externa.

## Requisitos e instalación
- Python 3.11 o superior.
- Activar en Discord Developer Portal los intents **Server Members Intent** y **Message Content Intent**.
- Invitar con scopes `bot` y `applications.commands`.
- Dar únicamente los permisos necesarios: gestionar mensajes, canales, roles, moderar miembros, expulsar/bane ar según los módulos activados, ver historial, añadir reacciones y ver invitaciones.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
python main.py
```

Configura `DISCORD_TOKEN` en `.env`. Nunca subas ese archivo ni compartas el token. La base SQLite queda en `data/pibble.sqlite3`; conserva ese archivo para mantener los datos. Las migraciones de esquema se ejecutan al iniciar.

## Despliegue en Bot-Hosting / Pterodactyl

Consulta [BOT_HOSTING.md](BOT_HOSTING.md). Configura Python 3.11, instala `pip install -r requirements.txt`, define `DISCORD_TOKEN` y ejecuta `python -u main.py`. No requiere abrir puertos. Mantén `data/pibble.sqlite3` en almacenamiento persistente; no ejecutes dos instancias contra la misma SQLite.

## Comandos disponibles

### Moderación
`/ban`, `/unban`, `/kick`, `/timeout`, `/untimeout`, `/tempban`, `/warn`, `/warnlist`, `/purge`, `/slowmode`, `/lock`, `/unlock`, `/appeal`, `/appeal-review`, `/antinuke-config`.

### Tickets
`/ticket-config`, `/ticket-panel`. Panel persistente con crear, reclamar y cerrar. Al cerrar, adjunta una transcripción HTML de hasta 500 mensajes. Los tickets se crean como canales privados; prueba permisos y jerarquías en staging.

### Configuración y seguridad
`/setup`, `/security`, `/config-welcome`, `/config-goodbye`, `/config-modlogs`, `/autorole`, `/role`, `/suggestion-setup`, `/birthday-setup`, `/staff-setup`.

### Comunidad y economía
`/rank`, `/daily`, `/balance`, `/work`, `/pay`, `/richest`, `/birthday`, `/remind`, `/invites`, `/invite-top`.

### Participación y gestión
`/suggest`, `/suggestion-status`, `/giveaway`, `/poll`, `/staff-note`, `/staff-history`, `/backup-config`, `/autoresponse-add`, `/autoresponse-remove`.

### Utilidades
`/ping`, `/avatar`, `/userinfo`, `/help` (también disponible como comando de prefijo híbrido).

Las plantillas de bienvenida y despedida admiten `{user}`, `{username}`, `{server}` y `{member_count}`.

## Permisos y limitaciones actuales
- La lectura y atribución de invitaciones requiere permiso **Manage Server** y puede no identificar invitaciones vanity, temporales o casos donde Discord no exponga un incremento de usos.
- Antispam usa límites básicos por ventana temporal. Anti-nuke ofrece alertas de ráfagas por audit log (canales, roles, bans y webhooks), está desactivado por defecto y requiere `View Audit Log` y canal de logs. Es detección/alerta, no rollback ni bloqueo automático; no garantiza protección contra raids.
- Los registros de mensajes dependen de los eventos e intents disponibles y no recuperan mensajes anteriores.
- El respaldo exporta la configuración propia del bot; no restaura mensajes, canales borrados ni datos que Discord no permita recuperar.
- Los sorteos usan reacciones y requieren que el bot pueda leerlas.
- Los cumpleaños se anuncian en UTC; zona horaria configurable y control de anuncios duplicados quedan pendientes.
- No se incluyen todavía música, proveedor de IA, pagos reales ni integraciones externas sin credenciales y servicios verificados.

## Pruebas y CI
`pytest -q` ejecuta pruebas de SQLite, aislamiento por servidor, transferencias atómicas y migración de bases antiguas. GitHub Actions ejecuta `compileall` y pytest en cada push y pull request. La prueba de integración con Discord necesita un bot de pruebas y un servidor separado.

## Seguridad operativa
Usa un servidor de pruebas antes de producción. Mantén el rol del bot por encima de los roles que deba gestionar y por debajo de los roles de máxima confianza. Limita permisos de staff y revisa los canales de logs. No ejecutes el bot como administrador del servidor si no es necesario.

## Estado del alcance
Esta versión incluye módulos funcionales iniciales de moderación, sanciones temporales con expiración persistente, apelaciones, bienvenida/despedida, tickets con transcripciones HTML, antispam, alertas anti-nuke por audit log, logs, XP, economía básica, sugerencias, sorteos, autoroles, cumpleaños, invitaciones, recordatorios, notas de staff, encuestas, respuestas automáticas y exportación de configuración. Todavía faltan, entre otros, cuarentena/rollback anti-nuke, panel de staff completo, marketplace, misiones, achievements, comandos custom avanzados, dashboard web, IA, música y backups completos. No se deben anunciar como disponibles hasta implementarlos y probarlos.
