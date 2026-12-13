import random
from datetime import date
import discord
from discord import app_commands
from discord.ext import commands
def level_for(xp):
    level=0
    while xp>=(level+1)**2*100: level+=1
    return level
class Community(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_message(self,m):
        if not m.guild or m.author.bot: return
        r=await self.bot.db.one("SELECT last_xp FROM stats WHERE guild_id=? AND user_id=?",(m.guild.id,m.author.id))
        now=discord.utils.utcnow().timestamp()
        if r and now-r["last_xp"]<60: return
        await self.bot.db.execute("INSERT INTO stats(guild_id,user_id,xp) VALUES(?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET xp=xp+excluded.xp",(m.guild.id,m.author.id,random.randint(15,25)))
        await self.bot.db.execute("UPDATE stats SET last_xp=? WHERE guild_id=? AND user_id=?",(now,m.guild.id,m.author.id))
    @app_commands.command(name="rank",description="Consulta tu nivel.")
    async def rank(self,i:discord.Interaction,member:discord.Member|None=None):
        m=member or i.user; r=await self.bot.db.one("SELECT xp,coins FROM stats WHERE guild_id=? AND user_id=?",(i.guild_id,m.id))
        xp=r["xp"] if r else 0; e=discord.Embed(title=f"Perfil de {m.display_name}")
        e.add_field(name="Nivel",value=level_for(xp)); e.add_field(name="XP",value=xp); e.add_field(name="Monedas",value=r["coins"] if r else 0)
        await i.response.send_message(embed=e)
    @app_commands.command(name="daily",description="Reclama monedas diarias.")
    async def daily(self,i:discord.Interaction):
        today=date.today().isoformat(); r=await self.bot.db.one("SELECT last_daily FROM stats WHERE guild_id=? AND user_id=?",(i.guild_id,i.user.id))
        if r and r["last_daily"]==today: return await i.response.send_message("Ya reclamaste hoy.",ephemeral=True)
        amount=random.randint(100,175)
        await self.bot.db.execute("INSERT INTO stats(guild_id,user_id,coins,last_daily) VALUES(?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET coins=coins+excluded.coins,last_daily=excluded.last_daily",(i.guild_id,i.user.id,amount,today))
        await i.response.send_message(f"Recibiste {amount} monedas.",ephemeral=True)
async def setup(bot): await bot.add_cog(Community(bot))
