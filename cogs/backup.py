import io
import os
import tempfile
import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff


class Backup(commands.Cog):
    def __init__(self,bot):
        self.bot=bot

    @app_commands.command(name="backup-config",description="Exporta la configuración de Pibble Bot de este servidor.")
    @staff()
    async def backup(self,i:discord.Interaction):
        row=await self.bot.db.guild(i.guild_id)
        payload={k:row[k] for k in row.keys()}
        import json
        data=json.dumps(payload,ensure_ascii=False,indent=2)
        file=discord.File(fp=io.BytesIO(data.encode()),filename=f"pibble-config-{i.guild_id}.json")
        await i.response.send_message("Respaldo de configuración.",file=file,ephemeral=True)

    @app_commands.command(name="backup-database",description="Genera una copia SQLite consistente de la base de datos.")
    @staff()
    async def database_backup(self,i:discord.Interaction):
        await i.response.defer(ephemeral=True,thinking=True)
        temp_path=None
        try:
            fd,temp_path=tempfile.mkstemp(prefix="pibble-backup-",suffix=".sqlite3")
            os.close(fd)
            async with aiosqlite.connect(temp_path) as destination:
                async with self.bot.db.lock:
                    await self.bot.db.conn.backup(destination)
            with open(temp_path,"rb") as stream:
                data=stream.read()
            file=discord.File(io.BytesIO(data),filename=f"pibble-database-{i.guild_id}.sqlite3")
            await i.followup.send("Copia consistente de la base SQLite. Contiene datos de todos los servidores alojados en esta instancia; compártela solo con administradores autorizados.",file=file,ephemeral=True)
        except Exception:
            await i.followup.send("No se pudo generar el respaldo. Revisa el almacenamiento y los permisos.",ephemeral=True)
        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)


async def setup(bot):
    await bot.add_cog(Backup(bot))
