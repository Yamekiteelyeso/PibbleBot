# Despliegue en Bot-Hosting.net

Esta guía está adaptada al panel de Bot-Hosting.net. Pibble Bot es una aplicación Python que mantiene una conexión saliente con Discord; no necesita dominio, servidor web ni puerto público.

## 1. Crear la aplicación

1. En Bot-Hosting.net crea un deployment de tipo **Application**.
2. Selecciona el runtime **Python** y la versión **3.11** (es la versión fijada y probada en este proyecto).
3. Importa el repositorio GitHub `Yamekiteelyeso/PibbleBot` o sube el ZIP de la rama `develop/mega-bot-core`.
4. Asegúrate de que `main.py`, `requirements.txt`, `config.py`, `database.py`, `core/` y `cogs/` queden directamente en la raíz del deployment, no dentro de una carpeta extraída.

## 2. Startup

En la pestaña **Startup** configura:

- Runtime: **Python**
- Version: **3.11**
- Entry file: **main.py**
- Start command: **Default**

Bot-Hosting instala automáticamente los paquetes de `requirements.txt` y después ejecuta el entry file con Python sin buffer. No escribas `pip install` dentro de `requirements.txt` ni necesitas ejecutar manualmente el instalador en el comando de inicio. Los paquetes están fijados a versiones concretas para evitar que una actualización automática rompa el bot.

## 3. Variables de entorno

En **Environment**, agrega:

| Variable | Valor |
|---|---|
| `DISCORD_TOKEN` | Token del bot, marcado como secreto |
| `DATABASE_PATH` | `data/pibble.sqlite3` |
| `LOG_LEVEL` | `INFO` |
| `OWNER_IDS` | IDs de propietarios separados por comas |

No subas un archivo `.env` con el token. El código lee las variables del panel directamente.

## 4. Discord Developer Portal

Activa **Server Members Intent** y **Message Content Intent**. Invita el bot con los scopes `bot` y `applications.commands`, y concede solo los permisos requeridos por las funciones que vas a usar. Para alertas anti-nuke también necesita **View Audit Log**.

## 5. Datos persistentes

La base SQLite se guarda en `data/pibble.sqlite3` dentro de los archivos del deployment. No borres esa carpeta al actualizar el código: contiene configuración, economía, XP, sanciones, apelaciones, sorteos y tickets. No ejecutes dos instancias del bot contra el mismo archivo SQLite.

Al descargar o mover manualmente la base, detén primero el bot y conserva también los archivos SQLite `-wal` y `-shm` si existen; copiar solo el archivo principal mientras SQLite está activo puede producir una copia incompleta.

## 6. Arranque y diagnóstico

Pulsa **Start** y revisa Console. El mensaje esperado es `Ready: nombre-del-bot`.

- `falta DISCORD_TOKEN`: añade la variable exacta en Environment.
- `PrivilegedIntentsRequired`: activa los intents privilegiados y reinicia.
- `ModuleNotFoundError`: comprueba que `requirements.txt` esté en la raíz y que el runtime sea Python.
- El bot no aparece en Discord: revisa el token, el scope `applications.commands` y que la sincronización de comandos haya terminado.

No configures `SERVER_PORT`: un bot de Discord no abre un servidor HTTP. En el plan gratuito de Bot-Hosting revisa la renovación periódica del deployment según las reglas actuales del proveedor.

## Otros hostings

Para Pterodactyl genérico puedes usar el comando de inicio `python -u main.py`. El `Dockerfile`, `Procfile` y `start.sh` incluidos son alternativas para plataformas que los soporten; Bot-Hosting.net puede usar su configuración Startup por defecto.
