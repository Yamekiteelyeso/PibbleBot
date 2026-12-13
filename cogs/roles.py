import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff

class Roles(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_member_join(self,m):
        cfg=await self.bot.db.guild(m.guild.id)
        role=m.guild.get_role(cfg["autorole_id"]) if cfg["autorole_id"] else None
        if role and role < m.guild.me.top_role:
            try: await m.add_roles(role,reason="Pibble Bot autorole")
            except discord.HTTPException: pass
    @app_commands.command(name="autorole",description="Configura el rol automático de nuevos miembros.")
    @staff()
    async def autorole(self,i:discord.Interaction,role:discord.Role|None):
        if role and role>=i.guild.me.top_role: return await i.response.send_message("El rol debe estar debajo del rol del bot.",ephemeral=True)
        await self.bot.db.set(i.guild_id,autorole_id=role.id if role else None)
        await i.response.send_message(f"Autorol: {role.mention if role else 'desactivado'}.",ephemeral=True)
    @app_commands.command(name="role",description="Añade o retira un rol a un miembro.")
    @staff()
    async def role(self,i:discord.Interaction,member:discord.Member,role:discord.Role,action:app_commands.Choice[str]):
        if role>=i.guild.me.top_role or role>=i.user.top_role and i.user.id!=i.guild.owner_id:
            return await i.response.send_message("Jerarquía de roles insuficiente.",ephemeral=True)
        if action.value=="add": await member.add_roles(role,reason=f"Gestionado por {i.user}")
        else: await member.remove_roles(role,reason=f"Gestionado por {i.user}")
        await i.response.send_message(f"Rol {action.value}: {role.mention} → {member.mention}.",ephemeral=True)
    @role.autocomplete("action")
    async def action_choices(self,i,current):
        return [app_commands.Choice(name=x,value=x) for x in ["add","remove"] if current.lower() in x]
async def setup(bot): await bot.add_cog(Roles(bot))
