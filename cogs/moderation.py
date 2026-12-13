from datetime import timedelta
import discord
from discord import app_commands
from discord.ext import commands

def staff():
    async def check(i):
        return i.user.guild_permissions.manage_guild or i.user.id in i.client.settings.owner_ids
    return app_commands.check(check)

class Moderation(commands.Cog):
    def __init__(self,bot): self.bot=bot
    async def case(self,i,target_id,action,reason):
        n=await self.bot.db.execute("INSERT INTO cases(guild_id,target_id,moderator_id,action,reason) VALUES(?,?,?,?,?)",(i.guild_id,target_id,i.user.id,action,reason))
        cfg=await self.bot.db.guild(i.guild_id)
        ch=i.guild.get_channel(cfg["mod_log_channel_id"]) if cfg["mod_log_channel_id"] else None
        if isinstance(ch,discord.TextChannel):
            e=discord.Embed(title=f"Caso #{n} · {action}",description=reason[:3500],color=discord.Color.blurple())
            e.add_field(name="Objetivo",value=str(target_id)); e.add_field(name="Moderador",value=i.user.mention)
            await ch.send(embed=e)
        return n
    def hierarchy(self,i,m):
        return i.user.id==i.guild.owner_id or (m.id!=i.guild.owner_id and m.top_role<m.top_role and m.top_role<i.user.top_role and m.top_role<i.guild.me.top_role)
    @app_commands.command(name="ban",description="Banea a un miembro.")
    @staff()
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def ban(self,i:discord.Interaction,member:discord.Member,reason:str):
        if not self.hierarchy(i,member): return await i.response.send_message("Jerarquía insuficiente.",ephemeral=True)
        await i.response.defer(ephemeral=True); await member.ban(reason=f"{i.user}: {reason}")
        n=await self.case(i,member.id,"BAN",reason); await i.followup.send(f"Baneado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="unban",description="Retira el baneo de un ID de usuario.")
    @staff()
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def unban(self,i:discord.Interaction,user_id:str,reason:str):
        if not user_id.isdigit(): return await i.response.send_message("ID no válido.",ephemeral=True)
        try: user=await self.bot.fetch_user(int(user_id)); await i.guild.unban(user,reason=f"{i.user}: {reason}")
        except (discord.NotFound,discord.HTTPException): return await i.response.send_message("No se encontró un baneo activo o Discord rechazó la acción.",ephemeral=True)
        n=await self.case(i,int(user_id),"UNBAN",reason); await i.response.send_message(f"Desbaneado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="kick",description="Expulsa a un miembro.")
    @staff()
    @app_commands.checks.bot_has_permissions(kick_members=True)
    async def kick(self,i:discord.Interaction,member:discord.Member,reason:str):
        if not self.hierarchy(i,member): return await i.response.send_message("Jerarquía insuficiente.",ephemeral=True)
        await i.response.defer(ephemeral=True); await member.kick(reason=f"{i.user}: {reason}")
        n=await self.case(i,member.id,"KICK",reason); await i.followup.send(f"Expulsado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="timeout",description="Aplica timeout hasta 28 días.")
    @staff()
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    async def timeout(self,i:discord.Interaction,member:discord.Member,minutes:app_commands.Range[int,1,40320],reason:str):
        if not self.hierarchy(i,member): return await i.response.send_message("Jerarquía insuficiente.",ephemeral=True)
        await i.response.defer(ephemeral=True); await member.timeout(timedelta(minutes=minutes),reason=f"{i.user}: {reason}")
        n=await self.case(i,member.id,"TIMEOUT",reason); await i.followup.send(f"Timeout aplicado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="untimeout",description="Retira el timeout.")
    @staff()
    @app_commands.checks.bot_has_permissions(moderate_members=True)
    async def untimeout(self,i:discord.Interaction,member:discord.Member,reason:str):
        if not self.hierarchy(i,member): return await i.response.send_message("Jerarquía insuficiente.",ephemeral=True)
        await member.timeout(None,reason=f"{i.user}: {reason}")
        n=await self.case(i,member.id,"UNTIMEOUT",reason); await i.response.send_message(f"Timeout retirado. Caso #{n}.",ephemeral=True)
    @app_commands.command(name="warn",description="Registra una advertencia.")
    @staff()
    async def warn(self,i:discord.Interaction,member:discord.Member,reason:str):
        n=await self.case(i,member.id,"WARN",reason); await i.response.send_message(f"Advertencia registrada. Caso #{n}.",ephemeral=True)
        try: await member.send(f"Advertencia en {i.guild.name}: {reason}")
        except discord.Forbidden: pass
    @app_commands.command(name="warnlist",description="Muestra las últimas advertencias de un usuario.")
    @staff()
    async def warnlist(self,i:discord.Interaction,member:discord.Member):
        rows=await self.bot.db.all("SELECT id,moderator_id,reason,created_at FROM cases WHERE guild_id=? AND target_id=? AND action='WARN' ORDER BY id DESC LIMIT 10",(i.guild_id,member.id))
        desc="\n".join(f"**#{r['id']}** · {r['created_at']} · <@{r['moderator_id']}>\n{r['reason']}" for r in rows) or "Sin advertencias."
        await i.response.send_message(embed=discord.Embed(title=f"Advertencias · {member}",description=desc[:4000]),ephemeral=True)
    @app_commands.command(name="purge",description="Elimina hasta 100 mensajes.")
    @staff()
    @app_commands.checks.bot_has_permissions(manage_messages=True,read_message_history=True)
    async def purge(self,i:discord.Interaction,amount:app_commands.Range[int,1,100]):
        await i.response.defer(ephemeral=True); deleted=await i.channel.purge(limit=amount)
        await i.followup.send(f"Eliminados: {len(deleted)} mensajes.",ephemeral=True)
    @app_commands.command(name="slowmode",description="Configura el modo lento del canal.")
    @staff()
    @app_commands.checks.bot_has_permissions(manage_channels=True)
    async def slowmode(self,i:discord.Interaction,seconds:app_commands.Range[int,0,21600]):
        await i.channel.edit(slowmode_delay=seconds,reason=f"Configurado por {i.user}")
        await i.response.send_message(f"Slowmode: {seconds} segundos.",ephemeral=True)
    @app_commands.command(name="lock",description="Bloquea el envío de mensajes en el canal.")
    @staff()
    @app_commands.checks.bot_has_permissions(manage_channels=True)
    async def lock(self,i:discord.Interaction):
        await i.channel.set_permissions(i.guild.default_role,send_messages=False,reason=f"Bloqueado por {i.user}")
        await i.response.send_message("Canal bloqueado.")
    @app_commands.command(name="unlock",description="Desbloquea el canal.")
    @staff()
    @app_commands.checks.bot_has_permissions(manage_channels=True)
    async def unlock(self,i:discord.Interaction):
        await i.channel.set_permissions(i.guild.default_role,send_messages=None,reason=f"Desbloqueado por {i.user}")
        await i.response.send_message("Canal desbloqueado.")
async def setup(bot): await bot.add_cog(Moderation(bot))
