import discord
from discord.ext import commands
def fmt(t,m):
    return t.format(user=m.mention,username=discord.utils.escape_markdown(m.name),server=discord.utils.escape_markdown(m.guild.name),member_count=m.guild.member_count or 0)
class Welcome(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_member_join(self,m):
        r=await self.bot.db.guild(m.guild.id)
        ch=m.guild.get_channel(r["welcome_channel_id"]) if r["welcome_channel_id"] else None
        if isinstance(ch,discord.TextChannel):
            e=discord.Embed(description=fmt(r["welcome_message"] or "Bienvenido/a {user} a **{server}**.",m),color=discord.Color.blurple())
            e.set_thumbnail(url=m.display_avatar.url); e.set_author(name="Nuevo miembro")
            await ch.send(embed=e)
    @commands.Cog.listener()
    async def on_member_remove(self,m):
        r=await self.bot.db.guild(m.guild.id)
        ch=m.guild.get_channel(r["goodbye_channel_id"]) if r["goodbye_channel_id"] else None
        if isinstance(ch,discord.TextChannel):
            await ch.send(embed=discord.Embed(description=fmt(r["goodbye_message"] or "{user} salió de {server}.",m)))
async def setup(bot): await bot.add_cog(Welcome(bot))
