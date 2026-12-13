import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff
class Tools(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="ping",description="Latencia del bot.")
    async def ping(self,i:discord.Interaction): await i.response.send_message(f"Pong: {round(self.bot.latency*1000)} ms",ephemeral=True)
    @app_commands.command(name="avatar",description="Avatar de un usuario.")
    async def avatar(self,i:discord.Interaction,member:discord.Member|None=None):
        m=member or i.user; e=discord.Embed(title=f"Avatar de {m}"); e.set_image(url=m.display_avatar.url); await i.response.send_message(embed=e)
    @app_commands.command(name="userinfo",description="Información de un miembro.")
    async def userinfo(self,i:discord.Interaction,member:discord.Member|None=None):
        m=member or i.user; e=discord.Embed(title=str(m)); e.set_thumbnail(url=m.display_avatar.url)
        e.add_field(name="ID",value=m.id); e.add_field(name="Cuenta creada",value=discord.utils.format_dt(m.created_at,"D"))
        e.add_field(name="Se unió",value=discord.utils.format_dt(m.joined_at,"D") if m.joined_at else "N/D")
        await i.response.send_message(embed=e,ephemeral=True)
    @app_commands.command(name="config-welcome",description="Configura bienvenidas.")
    @staff()
    async def config_welcome(self,i:discord.Interaction,channel:discord.TextChannel,message:str="Bienvenido {user} a {server}"):
        if len(message)>1800: return await i.response.send_message("Máximo 1800 caracteres.",ephemeral=True)
        await self.bot.db.set(i.guild_id,welcome_channel_id=channel.id,welcome_message=message)
        await i.response.send_message(f"Guardado en {channel.mention}.",ephemeral=True)
    @app_commands.command(name="config-goodbye",description="Configura despedidas.")
    @staff()
    async def config_goodbye(self,i:discord.Interaction,channel:discord.TextChannel,message:str="{user} salió de {server}"):
        if len(message)>1800: return await i.response.send_message("Máximo 1800 caracteres.",ephemeral=True)
        await self.bot.db.set(i.guild_id,goodbye_channel_id=channel.id,goodbye_message=message)
        await i.response.send_message(f"Guardado en {channel.mention}.",ephemeral=True)
    @app_commands.command(name="config-modlogs",description="Configura el canal de logs.")
    @staff()
    async def config_logs(self,i:discord.Interaction,channel:discord.TextChannel):
        await self.bot.db.set(i.guild_id,mod_log_channel_id=channel.id)
        await i.response.send_message(f"Guardado en {channel.mention}.",ephemeral=True)
async def setup(bot): await bot.add_cog(Tools(bot))
