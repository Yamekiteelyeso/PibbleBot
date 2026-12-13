import discord
from discord.ext import commands
class Logs(commands.Cog):
    def __init__(self,bot): self.bot=bot
    async def send(self,guild,embed):
        cfg=await self.bot.db.guild(guild.id)
        ch=guild.get_channel(cfg["mod_log_channel_id"]) if cfg["mod_log_channel_id"] else None
        if isinstance(ch,discord.TextChannel):
            try: await ch.send(embed=embed)
            except discord.HTTPException: pass
    @commands.Cog.listener()
    async def on_message_delete(self,m):
        if not m.guild or m.author.bot: return
        e=discord.Embed(title="Mensaje eliminado",description=(m.content or "[Sin texto]")[:3500],color=discord.Color.red())
        e.add_field(name="Autor",value=f"{m.author} ({m.author.id})",inline=False)
        e.add_field(name="Canal",value=m.channel.mention)
        await self.send(m.guild,e)
    @commands.Cog.listener()
    async def on_message_edit(self,before,after):
        if not before.guild or before.author.bot or before.content==after.content: return
        e=discord.Embed(title="Mensaje editado",color=discord.Color.orange())
        e.add_field(name="Antes",value=(before.content or "[Vacío]")[:1000],inline=False)
        e.add_field(name="Después",value=(after.content or "[Vacío]")[:1000],inline=False)
        e.add_field(name="Autor",value=f"{before.author} · {before.channel.mention}")
        await self.send(before.guild,e)
    @commands.Cog.listener()
    async def on_member_remove(self,m):
        e=discord.Embed(title="Miembro salió",description=f"{m} ({m.id})",color=discord.Color.dark_grey())
        await self.send(m.guild,e)
    @commands.Cog.listener()
    async def on_member_join(self,m):
        e=discord.Embed(title="Miembro entró",description=f"{m} ({m.id})",color=discord.Color.green())
        await self.send(m.guild,e)
async def setup(bot): await bot.add_cog(Logs(bot))
