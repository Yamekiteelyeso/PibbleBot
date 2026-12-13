import json
import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff
class Backup(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="backup-config",description="Exporta la configuración de Pibble Bot de este servidor.")
    @staff()
    async def backup(self,i:discord.Interaction):
        row=await self.bot.db.guild(i.guild_id)
        payload={k:row[k] for k in row.keys()}
        data=json.dumps(payload,ensure_ascii=False,indent=2)
        file=discord.File(fp=__import__("io").BytesIO(data.encode()),filename=f"pibble-config-{i.guild_id}.json")
        await i.response.send_message("Respaldo de configuración. No incluye mensajes ni datos que Discord no permita recuperar.",file=file,ephemeral=True)
async def setup(bot): await bot.add_cog(Backup(bot))
