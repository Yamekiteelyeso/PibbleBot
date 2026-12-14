import random,time
import discord
from discord import app_commands
from discord.ext import commands,tasks
from cogs.moderation import staff

class Giveaways(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_ready(self):
        if not self.finish.is_running(): self.finish.start()
    def cog_unload(self): self.finish.cancel()
    @app_commands.command(name="giveaway",description="Crea un sorteo con duración en minutos.")
    @staff()
    async def giveaway(self,i:discord.Interaction,prize:str,minutes:app_commands.Range[int,1,10080],winners:app_commands.Range[int,1,20]=1):
        await i.response.defer(ephemeral=True)
        cfg=await self.bot.db.guild(i.guild_id)
        channel=i.guild.get_channel(cfg['giveaway_channel_id']) if cfg['giveaway_channel_id'] else i.channel
        if not isinstance(channel,discord.TextChannel): channel=i.channel
        end=time.time()+minutes*60
        e=discord.Embed(title="SORTEO",description=f"**Premio:** {prize}\n**Ganadores:** {winners}\nTermina: <t:{int(end)}:R>\nReacciona con 🎉 para participar.",color=discord.Color.gold())
        msg=await channel.send(embed=e); await msg.add_reaction("🎉")
        await self.bot.db.execute("INSERT INTO giveaways(guild_id,channel_id,message_id,prize,winners,ends_at) VALUES(?,?,?,?,?,?)",(i.guild_id,channel.id,msg.id,prize,winners,end))
        await i.followup.send(f"Sorteo creado: {msg.jump_url}",ephemeral=True)
    @commands.Cog.listener()
    async def on_raw_reaction_add(self,p):
        if p.user_id==self.bot.user.id or str(p.emoji)!="🎉": return
        row=await self.bot.db.one("SELECT id FROM giveaways WHERE message_id=? AND ended=0",(p.message_id,))
        if row: await self.bot.db.execute("INSERT OR IGNORE INTO giveaway_entries(giveaway_id,user_id) VALUES(?,?)",(row["id"],p.user_id))
    @tasks.loop(seconds=15)
    async def finish(self):
        rows=await self.bot.db.all("SELECT * FROM giveaways WHERE ended=0 AND ends_at<=?",(time.time(),))
        for g in rows:
            entries=await self.bot.db.all("SELECT user_id FROM giveaway_entries WHERE giveaway_id=?",(g["id"],))
            pool=[x["user_id"] for x in entries]
            winners=random.sample(pool,min(len(pool),g["winners"])) if pool else []
            await self.bot.db.execute("UPDATE giveaways SET ended=1 WHERE id=?",(g["id"],))
            channel=self.bot.get_channel(g["channel_id"])
            if channel:
                text=", ".join(f"<@{x}>" for x in winners) if winners else "No hubo participantes válidos."
                await channel.send(f"Sorteo finalizado: **{g['prize']}**\nGanador(es): {text}")
    @finish.before_loop
    async def before_finish(self): await self.bot.wait_until_ready()
async def setup(bot): await bot.add_cog(Giveaways(bot))
