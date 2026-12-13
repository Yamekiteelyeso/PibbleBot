import time
from collections import defaultdict,deque
from datetime import timedelta
import discord
from discord.ext import commands

class Security(commands.Cog):
    def __init__(self,bot):
        self.bot=bot
        self.messages=defaultdict(lambda:deque(maxlen=10))
    @commands.Cog.listener()
    async def on_message(self,m):
        if not m.guild or m.author.bot or not isinstance(m.author,discord.Member): return
        if m.author.guild_permissions.manage_messages: return
        cfg=await self.bot.db.guild(m.guild.id)
        if not cfg["anti_spam"]: return
        now=time.monotonic()
        bucket=self.messages[(m.guild.id,m.author.id)]
        bucket.append(now)
        while bucket and now-bucket[0]>7: bucket.popleft()
        if len(bucket)>=7:
            try:
                await m.delete()
                await m.author.timeout(timedelta(seconds=30),reason="Pibble Bot: flood detectado")
                await m.channel.send(f"{m.author.mention}, se detectó flood. Espera antes de volver a escribir.",delete_after=7)
            except (discord.Forbidden,discord.HTTPException): pass
            bucket.clear()

async def setup(bot): await bot.add_cog(Security(bot))
