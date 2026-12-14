import discord
from discord import app_commands
from discord.ext import commands,tasks
from datetime import datetime,timezone
class Birthdays(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_ready(self):
        if not self.announce.is_running(): self.announce.start()
    def cog_unload(self): self.announce.cancel()
    @app_commands.command(name="birthday",description="Registra tu cumpleaños (mes y día).")
    async def birthday(self,i:discord.Interaction,month:app_commands.Range[int,1,12],day:app_commands.Range[int,1,31]):
        try: datetime(2024,month,day)
        except ValueError: return await i.response.send_message("Fecha no válida.",ephemeral=True)
        await self.bot.db.execute("INSERT INTO birthdays(guild_id,user_id,month,day) VALUES(?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET month=excluded.month,day=excluded.day",(i.guild_id,i.user.id,month,day))
        await i.response.send_message("Cumpleaños registrado.",ephemeral=True)
    @app_commands.command(name="birthday-setup",description="Configura canal de cumpleaños.")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def setup_channel(self,i:discord.Interaction,channel:discord.TextChannel,role:discord.Role|None=None):
        await self.bot.db.set(i.guild_id,birthday_channel_id=channel.id,birthday_role_id=role.id if role else None)
        await i.response.send_message("Configuración guardada.",ephemeral=True)
    @tasks.loop(minutes=10)
    async def announce(self):
        now=datetime.now(timezone.utc)
        if now.hour!=12 or now.minute>=10: return
        rows=await self.bot.db.all("SELECT * FROM birthdays WHERE month=? AND day=?",(now.month,now.day))
        for r in rows:
            cfg=await self.bot.db.guild(r["guild_id"]); ch=self.bot.get_channel(cfg["birthday_channel_id"]) if cfg["birthday_channel_id"] else None
            if ch: await ch.send(f"Hoy es el cumpleaños de <@{r['user_id']}>. ¡Felicidades!")
            role=ch.guild.get_role(cfg["birthday_role_id"]) if ch and cfg["birthday_role_id"] else None
            member=ch.guild.get_member(r["user_id"]) if ch else None
            if role and member:
                try: await member.add_roles(role,reason="Cumpleaños")
                except discord.HTTPException: pass
    @announce.before_loop
    async def before(self): await self.bot.wait_until_ready()
async def setup(bot): await bot.add_cog(Birthdays(bot))
