import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff


class Staff(commands.Cog):
    def __init__(self,bot):
        self.bot=bot

    @app_commands.command(name="staff-note",description="Añade una nota privada al expediente de un miembro.")
    @staff()
    async def note(self,i:discord.Interaction,member:discord.Member,note:str):
        if len(note)>1500: return await i.response.send_message("Máximo 1500 caracteres.",ephemeral=True)
        n=await self.bot.db.execute("INSERT INTO staff_notes(guild_id,user_id,author_id,note) VALUES(?,?,?,?)",(i.guild_id,member.id,i.user.id,note))
        await i.response.send_message(f"Nota #{n} guardada para {member.mention}.",ephemeral=True)

    @app_commands.command(name="staff-history",description="Consulta notas administrativas de un miembro.")
    @staff()
    async def history(self,i:discord.Interaction,member:discord.Member):
        rows=await self.bot.db.all("SELECT id,author_id,note,created_at FROM staff_notes WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 10",(i.guild_id,member.id))
        e=discord.Embed(title=f"Expediente · {member}",color=discord.Color.blurple())
        for r in rows: e.add_field(name=f"#{r['id']} · {r['created_at']} · <@{r['author_id']}>",value=r["note"][:900],inline=False)
        if not rows: e.description="Sin notas registradas."
        await i.response.send_message(embed=e,ephemeral=True)

    @app_commands.command(name="staff-setup",description="Configura el rol que identifica al equipo.")
    @staff()
    async def setup_staff(self,i:discord.Interaction,role:discord.Role):
        await self.bot.db.set(i.guild_id,staff_role_id=role.id)
        await i.response.send_message(f"Rol de staff configurado: {role.mention}",ephemeral=True)

    @app_commands.command(name="staff-panel",description="Muestra el resumen operativo del equipo.")
    @staff()
    async def panel(self,i:discord.Interaction):
        gid=i.guild_id
        open_tickets=await self.bot.db.one("SELECT COUNT(*) AS n FROM tickets WHERE guild_id=? AND status='open'",(gid,))
        pending_appeals=await self.bot.db.one("SELECT COUNT(*) AS n FROM appeals WHERE guild_id=? AND status='pending'",(gid,))
        recent_cases=await self.bot.db.all("SELECT id,target_id,moderator_id,action,created_at FROM cases WHERE guild_id=? ORDER BY id DESC LIMIT 8",(gid,))
        embed=discord.Embed(title="Panel de Staff · Pibble",color=discord.Color.blurple())
        embed.add_field(name="Tickets abiertos",value=open_tickets["n"],inline=True)
        embed.add_field(name="Apelaciones pendientes",value=pending_appeals["n"],inline=True)
        embed.add_field(name="Casos recientes",value="\n".join(
            f"#{r['id']} · {r['action']} · <@{r['target_id']}> · <t:{int(discord.utils.parse_time(r['created_at']).timestamp())}:R>"
            for r in recent_cases) or "Sin casos.",inline=False)
        await i.response.send_message(embed=embed,ephemeral=True)


async def setup(bot):
    await bot.add_cog(Staff(bot))
