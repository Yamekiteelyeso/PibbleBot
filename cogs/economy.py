import random
from datetime import date
import discord
from discord import app_commands
from discord.ext import commands

class Economy(commands.Cog):
    def __init__(self,bot): self.bot=bot
    async def balance(self,gid,uid):
        r=await self.bot.db.one("SELECT coins FROM stats WHERE guild_id=? AND user_id=?",(gid,uid))
        return r["coins"] if r else 0
    @app_commands.command(name="balance",description="Consulta tu cartera.")
    async def balance_cmd(self,i:discord.Interaction,member:discord.Member|None=None):
        m=member or i.user; amount=await self.balance(i.guild_id,m.id)
        await i.response.send_message(f"**{m.display_name}** tiene **{amount:,}** monedas.",ephemeral=True)
    @app_commands.command(name="work",description="Trabaja para ganar monedas.")
    @app_commands.checks.cooldown(1,180, key=lambda i:(i.guild_id,i.user.id))
    async def work(self,i:discord.Interaction):
        amount=random.randint(35,100)
        await self.bot.db.execute("INSERT INTO stats(guild_id,user_id,coins) VALUES(?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET coins=coins+excluded.coins",(i.guild_id,i.user.id,amount))
        await self.bot.db.execute("INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'work')",(i.guild_id,i.user.id,amount))
        await i.response.send_message(f"Ganaste {amount} monedas por trabajar.",ephemeral=True)
    @app_commands.command(name="pay",description="Transfiere monedas a otro miembro.")
    async def pay(self,i:discord.Interaction,member:discord.Member,amount:app_commands.Range[int,1,1000000]):
        if member.bot or member.id==i.user.id: return await i.response.send_message("Destinatario no válido.",ephemeral=True)
        async with self.bot.db.conn.execute("BEGIN IMMEDIATE"):
            pass
        own=await self.balance(i.guild_id,i.user.id)
        if own<amount: return await i.response.send_message("No tienes saldo suficiente.",ephemeral=True)
        await self.bot.db.execute("UPDATE stats SET coins=coins-? WHERE guild_id=? AND user_id=?",(amount,i.guild_id,i.user.id))
        await self.bot.db.execute("INSERT INTO stats(guild_id,user_id,coins) VALUES(?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET coins=coins+excluded.coins",(i.guild_id,member.id,amount))
        await self.bot.db.execute("INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'transfer_sent')",(i.guild_id,i.user.id,-amount))
        await self.bot.db.execute("INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'transfer_received')",(i.guild_id,member.id,amount))
        await i.response.send_message(f"Transferiste {amount:,} monedas a {member.mention}.",ephemeral=True)
    @app_commands.command(name="richest",description="Top 10 de usuarios con más monedas.")
    async def richest(self,i:discord.Interaction):
        rows=await self.bot.db.all("SELECT user_id,coins FROM stats WHERE guild_id=? ORDER BY coins DESC LIMIT 10",(i.guild_id,))
        desc="\n".join(f"**{n}.** <@{r['user_id']}> — {r['coins']:,}" for n,r in enumerate(rows,1)) or "Aún no hay datos."
        await i.response.send_message(embed=discord.Embed(title="Economía · Top 10",description=desc),ephemeral=True)
async def setup(bot): await bot.add_cog(Economy(bot))
