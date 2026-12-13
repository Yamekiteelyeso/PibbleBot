import discord
from discord import app_commands
from discord.ext import commands
class Invites(commands.Cog):
    def __init__(self,bot): self.bot=bot; self.cache={}
    async def refresh(self,guild):
        try: self.cache[guild.id]={x.code:x.uses or 0 for x in await guild.invites()}
        except discord.HTTPException: self.cache[guild.id]={}
    @commands.Cog.listener()
    async def on_ready(self):
        for g in self.bot.guilds: await self.refresh(g)
    @commands.Cog.listener()
    async def on_invite_create(self,invite):
        self.cache.setdefault(invite.guild.id,{})[invite.code]=invite.uses or 0
    @commands.Cog.listener()
    async def on_invite_delete(self,invite):
        self.cache.setdefault(invite.guild.id,{}).pop(invite.code,None)
    @commands.Cog.listener()
    async def on_member_join(self,member):
        try: current=await member.guild.invites()
        except discord.HTTPException: return
        old=self.cache.setdefault(member.guild.id,{})
        used=next((x for x in current if (x.uses or 0)>old.get(x.code,0)),None)
        self.cache[member.guild.id]={x.code:x.uses or 0 for x in current}
        if used and used.inviter:
            await self.bot.db.execute("INSERT OR IGNORE INTO invite_joins(guild_id,inviter_id,joined_id,invite_code) VALUES(?,?,?,?)",(member.guild.id,used.inviter.id,member.id,used.code))
    @app_commands.command(name="invites",description="Consulta invitaciones atribuidas a un miembro.")
    async def invites(self,i:discord.Interaction,member:discord.Member|None=None):
        m=member or i.user
        row=await self.bot.db.one("SELECT COUNT(*) AS total FROM invite_joins WHERE guild_id=? AND inviter_id=?",(i.guild_id,m.id))
        await i.response.send_message(f"{m.mention} tiene **{row['total']}** invitaciones atribuidas.",ephemeral=True)
    @app_commands.command(name="invite-top",description="Muestra el top 10 de invitadores.")
    async def top(self,i:discord.Interaction):
        rows=await self.bot.db.all("SELECT inviter_id,COUNT(*) AS total FROM invite_joins WHERE guild_id=? GROUP BY inviter_id ORDER BY total DESC LIMIT 10",(i.guild_id,))
        desc="\n".join(f"**{n}.** <@{r['inviter_id']}> — {r['total']}" for n,r in enumerate(rows,1)) or "Aún no hay invitaciones registradas."
        await i.response.send_message(embed=discord.Embed(title="Invitaciones · Top 10",description=desc),ephemeral=True)
async def setup(bot): await bot.add_cog(Invites(bot))
