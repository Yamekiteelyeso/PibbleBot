import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff

class Suggestions(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="suggest",description="Envía una sugerencia a la comunidad.")
    async def suggest(self,i:discord.Interaction,text:str):
        cfg=await self.bot.db.guild(i.guild_id)
        ch=i.guild.get_channel(cfg["suggestion_channel_id"]) if cfg["suggestion_channel_id"] else None
        if not isinstance(ch,discord.TextChannel): return await i.response.send_message("El canal de sugerencias no está configurado.",ephemeral=True)
        e=discord.Embed(title="Nueva sugerencia",description=text[:3900],color=discord.Color.blurple())
        e.set_footer(text=f"Enviada por {i.user} · ID {i.user.id}")
        msg=await ch.send(embed=e); await msg.add_reaction("👍"); await msg.add_reaction("👎")
        await self.bot.db.execute("INSERT INTO suggestions(guild_id,user_id,message_id,content) VALUES(?,?,?,?)",(i.guild_id,i.user.id,msg.id,text))
        await i.response.send_message("Sugerencia publicada.",ephemeral=True)
    @app_commands.command(name="suggestion-setup",description="Configura el canal de sugerencias.")
    @staff()
    async def setup_suggestions(self,i:discord.Interaction,channel:discord.TextChannel):
        await self.bot.db.set(i.guild_id,suggestion_channel_id=channel.id)
        await i.response.send_message(f"Canal configurado: {channel.mention}",ephemeral=True)
    @app_commands.command(name="suggestion-status",description="Actualiza el estado de una sugerencia.")
    @staff()
    async def status(self,i:discord.Interaction,suggestion_id:int,status:app_commands.Choice[str]):
        row=await self.bot.db.one("SELECT message_id FROM suggestions WHERE id=? AND guild_id=?",(suggestion_id,i.guild_id))
        if not row: return await i.response.send_message("No existe esa sugerencia.",ephemeral=True)
        await self.bot.db.execute("UPDATE suggestions SET status=? WHERE id=?",(status.value,suggestion_id))
        await i.response.send_message(f"Sugerencia #{suggestion_id}: {status.value}.",ephemeral=True)
    @status.autocomplete("status")
    async def status_choices(self,i,current):
        return [app_commands.Choice(name=x,value=x) for x in ["approved","rejected","reviewing","implemented"] if current.lower() in x]
async def setup(bot): await bot.add_cog(Suggestions(bot))
