# Pibble Bot

Bot multipropósito de Pibble Community. Primera etapa implementada: base modular, SQLite, configuración por servidor, moderación, bienvenida/despedida, tickets interactivos persistentes, antispam configurable, utilidades y XP/economía diaria.

## Requisitos
Python 3.11+. En Discord Developer Portal habilita Server Members Intent y Message Content Intent.

## Instalación
1. Crea un entorno virtual: python -m venv .venv
2. Actívalo e instala: pip install -r requirements.txt
3. Copia .env.example a .env y configura DISCORD_TOKEN.
4. Ejecuta: python main.py

Invita el bot con los scopes bot y applications.commands. No publiques el token.

## Comandos
Moderación: /ban, /kick, /timeout, /warn, /purge.
Tickets: /ticket-config, /ticket-panel.
Configuración: /setup, /config-welcome, /config-goodbye, /config-modlogs, /security.
Comunidad: /rank, /daily.
Utilidades: /ping, /avatar, /userinfo.

Las plantillas admiten {user}, {username}, {server}, {member_count}. La base se guarda en data/pibble.sqlite3; conserva ese archivo para mantener los datos.

## Permisos
El bot requiere permisos de moderación, gestión de canales y mensajes según los módulos utilizados. La jerarquía de roles se valida en sanciones. Los intents privilegiados deben activarse también en Developer Portal.

## Pruebas
Ejecuta pytest. Las pruebas integrales con Discord requieren una aplicación y servidor de pruebas.

## Desarrollo por etapas
La siguiente fase ampliará logs, transcripciones HTML, sanciones temporales persistentes, seguridad anti-nuke, sugerencias, sorteos, autoroles, invitaciones, staff, recordatorios y automatizaciones. Las integraciones externas permanecerán desactivadas hasta configurar credenciales reales.
