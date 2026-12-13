import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff
class Staff(commands.Cog):
    def __init__(self,bot): self.bot=bot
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
async def setup(bot): await bot.add_cog(Staff(bot))
