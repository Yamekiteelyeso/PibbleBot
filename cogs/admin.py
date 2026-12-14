import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff

class Admin(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="setup",description="Muestra el estado de configuración de los módulos.")
    @staff()
    async def setup_panel(self,i:discord.Interaction):
        r=await self.bot.db.guild(i.guild_id)
        def mention(cid): return f"<#{cid}>" if cid else "Sin configurar"
        fields=(("Bienvenidas","welcome_channel_id"),("Despedidas","goodbye_channel_id"),("Logs","mod_log_channel_id"),("Categoría tickets","ticket_category_id"),("Sugerencias","suggestion_channel_id"),("Sorteos","giveaway_channel_id"),("Cumpleaños","birthday_channel_id"),("Autorol","autorole_id"),("Rol staff","staff_role_id"))
        e=discord.Embed(title="Pibble Bot · Configuración",description="Estado de módulos de este servidor.",color=discord.Color.blurple())
        for label,key in fields: e.add_field(name=label,value=mention(r[key]),inline=True)
        e.add_field(name="Antispam",value="Activado" if r["anti_spam"] else "Desactivado",inline=True)
        e.set_footer(text="Pibble Community · Ajustes independientes por servidor")
        await i.response.send_message(embed=e,ephemeral=True)
    @app_commands.command(name="security",description="Activa o desactiva la protección antispam.")
    @staff()
    async def security(self,i:discord.Interaction,antispam:bool):
        await self.bot.db.set(i.guild_id,anti_spam=int(antispam))
        await i.response.send_message(f"Antispam {'activado' if antispam else 'desactivado'}.",ephemeral=True)
    @app_commands.command(name="giveaway-channel",description="Configura el canal predeterminado para sorteos.")
    @staff()
    async def giveaway_channel(self,i:discord.Interaction,channel:discord.TextChannel|None):
        await self.bot.db.set(i.guild_id,giveaway_channel_id=channel.id if channel else None)
        await i.response.send_message(f"Canal de sorteos: {channel.mention if channel else 'desactivado'}.",ephemeral=True)
    @app_commands.command(name="suggestion-review-channel",description="Configura el canal interno de revisión.")
    @staff()
    async def suggestion_review(self,i:discord.Interaction,channel:discord.TextChannel|None):
        await self.bot.db.set(i.guild_id,suggestion_review_channel_id=channel.id if channel else None)
        await i.response.send_message(f"Canal de revisión: {channel.mention if channel else 'desactivado'}.",ephemeral=True)
async def setup(bot): await bot.add_cog(Admin(bot))
