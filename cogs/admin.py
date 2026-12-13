import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff

class Admin(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="setup",description="Muestra los módulos y canales configurados.")
    @staff()
    async def setup_panel(self,i:discord.Interaction):
        r=await self.bot.db.guild(i.guild_id)
        def mention(cid): return f"<#{cid}>" if cid else "Sin configurar"
        e=discord.Embed(title="Pibble Bot · Panel de configuración",color=discord.Color.blurple())
        for label,key in (("Bienvenidas","welcome_channel_id"),("Despedidas","goodbye_channel_id"),("Logs de moderación","mod_log_channel_id"),("Categoría de tickets","ticket_category_id")):
            e.add_field(name=label,value=mention(r[key]),inline=True)
        e.set_footer(text="Pibble Community")
        await i.response.send_message(embed=e,ephemeral=True)
    @app_commands.command(name="security",description="Activa o desactiva la protección antispam.")
    @staff()
    async def security(self,i:discord.Interaction,antispam:bool):
        await self.bot.db.set(i.guild_id,anti_spam=int(antispam))
        await i.response.send_message(f"Antispam {'activado' if antispam else 'desactivado'}.",ephemeral=True)

async def setup(bot): await bot.add_cog(Admin(bot))
