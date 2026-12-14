# Despliegue en Bot-Hosting.net

Pibble Bot es un bot de Gateway de Discord. No necesita abrir ni exponer un puerto HTTP para funcionar.

## 1. Crear la aplicación

1. En Bot-Hosting.net crea un deployment de tipo **Application**.
2. Selecciona runtime **Python 3.11**.
3. Importa `Yamekiteelyeso/PibbleBot` o sube el ZIP de la rama `develop/mega-bot-core`.
4. Asegúrate de que `main.py`, `requirements.txt`, `config.py`, `database.py`, `core/` y `cogs/` queden directamente en la raíz.

## 2. Startup

- Runtime: **Python**
- Version: **3.11**
- Entry file: **main.py**
- Start command: **Default**

El panel instala los paquetes de `requirements.txt` y ejecuta el entry file. No necesitas abrir un puerto para el bot.

## 3. Variables de entorno obligatorias

| Variable | Valor |
|---|---|
| `DISCORD_TOKEN` | Token del bot, marcado como secreto |
| `DATABASE_PATH` | `data/pibble.sqlite3` |
| `LOG_LEVEL` | `INFO` |
| `OWNER_IDS` | IDs de propietarios separados por comas |

No subas el token a GitHub ni lo compartas. Activa **Server Members Intent** y **Message Content Intent** en Discord Developer Portal.

## 4. Funciones opcionales

### IA
Para habilitar `/ask`, define `AI_API_KEY`, `AI_API_URL` y `AI_MODEL`. El proveedor debe aceptar el formato OpenAI Chat Completions. El bot no incluye una API key ni paga el servicio.

### Música
Para activar los comandos de música instala/configura un servidor Lavalink externo y define `LAVALINK_URI` y `LAVALINK_PASSWORD`. Bot-Hosting ejecuta el bot; no aloja automáticamente el nodo Lavalink. Si no configuras ambos valores, los comandos de música indican que el servicio no está configurado.

## 5. Datos persistentes

La base se guarda en `data/pibble.sqlite3`. Conserva esa carpeta al actualizar el código. Contiene configuración, economía, XP, inventario, misiones, logros, sanciones, apelaciones, sorteos y tickets. No ejecutes dos instancias contra el mismo archivo SQLite.

Usa `/backup-database` para exportar una copia consistente de SQLite. El archivo puede contener datos de todos los servidores que comparten esa instancia: compártelo únicamente con administradores autorizados.

## 6. Arranque y diagnóstico

En Console debe aparecer `Ready: nombre-del-bot`.
- `falta DISCORD_TOKEN`: define la variable exacta.
- `PrivilegedIntentsRequired`: activa los intents privilegiados.
- `ModuleNotFoundError`: comprueba que `requirements.txt` esté en la raíz y Python 3.11 esté seleccionado.

Para Pterodactyl genérico usa `python -u main.py`. El `Dockerfile`, `Procfile` y `start.sh` son alternativas para hostings que los soporten.
