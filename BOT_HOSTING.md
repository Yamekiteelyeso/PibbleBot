# Despliegue en Bot-Hosting / Pterodactyl

Pibble Bot es un bot de Gateway de Discord. No necesita abrir un puerto HTTP ni configurar `PORT`; el proceso mantiene una conexión saliente con Discord. El hosting debe permitir procesos Python persistentes y conexiones salientes.

## Archivos

- `requirements.txt`: dependencias que debe instalar el panel.
- `runtime.txt` y `.python-version`: indican Python 3.11 en plataformas que reconocen estos archivos.
- `Procfile`: define el proceso `worker` para plataformas compatibles.
- `start.sh`: inicio con validación del token y creación de la carpeta de datos.
- `Dockerfile`: despliegue en hostings que aceptan Docker.

## Configuración del panel

1. Crea un servidor/bot con **Python 3.11** (no Node.js).
2. Sube el contenido del repositorio o conecta `develop/mega-bot-core`.
3. Configura el comando de instalación como `pip install -r requirements.txt` si el panel no instala `requirements.txt` automáticamente.
4. Configura el comando de inicio como `python -u main.py`. Si el panel permite ejecutar scripts shell, también puedes usar `sh start.sh`.
5. Añade estas variables en la sección Environment / Startup:

   - `DISCORD_TOKEN`: token del bot de Discord.
   - `DATABASE_PATH`: `data/pibble.sqlite3` (recomendado si el panel conserva los archivos del servidor).
   - `LOG_LEVEL`: `INFO`.
   - `OWNER_IDS`: IDs numéricos de los propietarios separados por comas, por ejemplo `123456789012345678,987654321098765432`.

6. Activa **Server Members Intent** y **Message Content Intent** en Discord Developer Portal. Invita el bot con los scopes `bot` y `applications.commands` y los permisos estrictamente necesarios.
7. Inicia el proceso y revisa la consola. Debe aparecer `Ready: ...`.

## Persistencia y reinicios

La base de datos está en `DATABASE_PATH`. En un panel Pterodactyl con almacenamiento persistente, deja `data/pibble.sqlite3` dentro del directorio del servidor. En Docker, monta un volumen persistente en `/app/data`. No uses almacenamiento temporal: si el proveedor recrea el contenedor y no conserva `data/`, perderás tickets, economía, XP y configuración.

No ejecutes dos instancias del mismo bot contra la misma base SQLite. SQLite WAL no convierte este bot en un sistema multiinstancia.

## Problemas comunes

- `falta DISCORD_TOKEN`: crea la variable en el panel; no escribas el token en el código ni lo publiques.
- `PrivilegedIntentsRequired`: activa ambos intents privilegiados en Developer Portal y reinicia.
- `ModuleNotFoundError`: confirma que se ejecutó `pip install -r requirements.txt` usando Python 3.11.
- El bot se desconecta al apagar el servidor: revisa que el plan permita procesos persistentes y que el servidor no esté en suspensión por inactividad.
- Se pierden los datos tras reinstalar: configura un volumen/backup persistente antes de reinstalar.

## Seguridad

Nunca subas `.env`, nunca compartas el token y no concedas `Administrator` por defecto. Si el token se filtra, regénéralo en Developer Portal. El bot no necesita un servidor web ni un puerto público para conectarse a Discord.
