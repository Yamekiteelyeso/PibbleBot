import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff
class Automation(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="autoresponse-add",description="Crea una respuesta automática por palabra exacta.")
    @staff()
    async def add(self,i:discord.Interaction,keyword:str,response:str):
        if len(keyword)>80 or len(response)>1800: return await i.response.send_message("Límite excedido.",ephemeral=True)
        await self.bot.db.execute("INSERT INTO automations(guild_id,keyword,response) VALUES(?,?,?)",(i.guild_id,keyword.casefold(),response))
        await i.response.send_message("Automatización guardada.",ephemeral=True)
    @app_commands.command(name="autoresponse-remove",description="Elimina una respuesta automática.")
    @staff()
    async def remove(self,i:discord.Interaction,keyword:str):
        await self.bot.db.execute("DELETE FROM automations WHERE guild_id=? AND keyword=?",(i.guild_id,keyword.casefold()))
        await i.response.send_message("Si existía, se eliminó.",ephemeral=True)
    @commands.Cog.listener()
    async def on_message(self,m):
        if not m.guild or m.author.bot: return
        rows=await self.bot.db.all("SELECT keyword,response FROM automations WHERE guild_id=? AND enabled=1",(m.guild.id,))
        content=m.content.casefold().strip()
        for r in rows:
            if content==r["keyword"]:
                await m.channel.send(r["response"][:1900],allowed_mentions=discord.AllowedMentions.none())
                break
async def setup(bot): await bot.add_cog(Automation(bot))
