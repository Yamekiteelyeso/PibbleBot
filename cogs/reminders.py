import time
import discord
from discord import app_commands
from discord.ext import commands,tasks
class Reminders(commands.Cog):
    def __init__(self,bot): self.bot=bot; self.deliver.start()
    def cog_unload(self): self.deliver.cancel()
    @app_commands.command(name="remind",description="Programa un recordatorio en minutos.")
    async def remind(self,i:discord.Interaction,minutes:app_commands.Range[int,1,10080],message:str):
        due=time.time()+minutes*60
        rid=await self.bot.db.execute("INSERT INTO reminders(user_id,channel_id,due_at,text) VALUES(?,?,?,?)",(i.user.id,i.channel_id,due,message[:1500]))
        await i.response.send_message(f"Recordatorio #{rid} programado para <t:{int(due)}:R>.",ephemeral=True)
    @tasks.loop(seconds=20)
    async def deliver(self):
        rows=await self.bot.db.all("SELECT * FROM reminders WHERE sent=0 AND due_at<=?",(time.time(),))
        for r in rows:
            await self.bot.db.execute("UPDATE reminders SET sent=1 WHERE id=? AND sent=0",(r["id"],))
            ch=self.bot.get_channel(r["channel_id"])
            if ch:
                try: await ch.send(f"<@{r['user_id']}> · Recordatorio: {r['text']}",allowed_mentions=discord.AllowedMentions(users=True))
                except discord.HTTPException: pass
            else:
                try:
                    user=await self.bot.fetch_user(r["user_id"]); await user.send(f"Recordatorio: {r['text']}")
                except discord.HTTPException: pass
    @deliver.before_loop
    async def before(self): await self.bot.wait_until_ready()
async def setup(bot): await bot.add_cog(Reminders(bot))
