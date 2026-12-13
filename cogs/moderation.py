from datetime import timedelta
import discord
from discord import app_commands
from discord.ext import commands
def staff():
    async def check(i): return i.user.guild_permissions.manage_guild or i.user.id in i.client.settings.owner_ids
    return app_commands.check(check)
class Moderation(commands.Cog):
    def __init__(self,bot): self.bot=bot
    async def case(self,i,m,action,reason):
        n=await self.bot.db.execute("INSERT INTO cases(guild_id,target_id,moderator_id,action,reason) VALUES(?,?,?,?,?)",(i.guild_id,m.id,i.user.id,action,reason))
        r=await self.bot.db.guild(i.guild_id)
        ch=i.guild.get_channel(r["mod_log_channel_id"]) if r["mod_log_channel_id"] else None
        if isinstance(ch,discord.TextChannel):
            e=discord.Embed(title=f"Caso #{n} · {action}",description=reason,color=discord.Color.blurple())
            e.add_field(name="Usuario",value=f"{m.mention} ({m.id})"); e.add_field(name="Moderador",value=i.user.mention)
            await ch.send(embed=e)
        return n
    def hierarchy(self,i,m):
        return i.user.id==i.guild.owner_id or (m.id!=i.guild.owner_id and m.top_role<i.user.top_role)
    @app_commands.command(name="ban",description="Banea a un miembro.")
    @staff()
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def ban(self,i:discord.Interaction,member:discord.Member,reason:str):
        if not self.hierarchy(i,member): return await i.response.send_message("Jerarquía insuficiente.",ephemeral=True)
        await i.response.defer(ephemeral=True); await member.ban(reason=f"{i.user}: {reason}")
        n=await self.case(i,member,"BAN",reason); await i.followup.send(f"Baneado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="kick",description="Expulsa a un miembro.")
    @staff()
    @app_commands.checks.bot_has_permissions(kick_members=True)
    async def kick(self,i:discord.Interaction,member:discord.Member,reason:str):
        if not self.hierarchy(i,member): return await i.response.send_message("Jerarquía insuficiente.",ephemeral=True)
        await i.response.defer(ephemeral=True); await member.kick(reason=f"{i.user}: {reason}")
        n=await self.case(i,member,"KICK",reason); await i.followup.send(f"Expulsado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="timeout",description="Aplica timeout hasta 28 días.")
    @staff()
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    async def timeout(self,i:discord.Interaction,member:discord.Member,minutes:app_commands.Range[int,1,40320],reason:str):
        if not self.hierarchy(i,member): return await i.response.send_message("Jerarquía insuficiente.",ephemeral=True)
        await i.response.defer(ephemeral=True); await member.timeout(timedelta(minutes=minutes),reason=f"{i.user}: {reason}")
        n=await self.case(i,member,"TIMEOUT",reason); await i.followup.send(f"Timeout aplicado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="warn",description="Registra una advertencia.")
    @staff()
    async def warn(self,i:discord.Interaction,member:discord.Member,reason:str):
        n=await self.case(i,member,"WARN",reason); await i.response.send_message(f"Advertencia registrada. Caso #{n}.",ephemeral=True)
        try: await member.send(f"Advertencia en {i.guild.name}: {reason}")
        except discord.Forbidden: pass
    @app_commands.command(name="purge",description="Elimina hasta 100 mensajes.")
    @staff()
    @app_commands.checks.bot_has_permissions(manage_messages=True,read_message_history=True)
    async def purge(self,i:discord.Interaction,amount:app_commands.Range[int,1,100]):
        await i.response.defer(ephemeral=True); deleted=await i.channel.purge(limit=amount)
        await i.followup.send(f"Eliminados: {len(deleted)} mensajes.",ephemeral=True)
async def setup(bot): await bot.add_cog(Moderation(bot))
