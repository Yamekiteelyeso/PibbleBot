import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff
class TicketControls(discord.ui.View):
    def __init__(self,bot): super().__init__(timeout=None); self.bot=bot
    @discord.ui.button(label="Reclamar",style=discord.ButtonStyle.primary,custom_id="pibble:claim")
    async def claim(self,i,b):
        if not i.user.guild_permissions.manage_messages: return await i.response.send_message("Solo staff.",ephemeral=True)
        r=await self.bot.db.one("SELECT id,claimed_by,status FROM tickets WHERE channel_id=?",(i.channel_id,))
        if not r or r["status"]!="open": return await i.response.send_message("Ticket no disponible.",ephemeral=True)
        if r["claimed_by"]: return await i.response.send_message(f"Ya reclamado por <@{r['claimed_by']}>.",ephemeral=True)
        await self.bot.db.execute("UPDATE tickets SET claimed_by=? WHERE id=?",(i.user.id,r["id"]))
        await i.response.send_message(f"Reclamado por {i.user.mention}.")
    @discord.ui.button(label="Cerrar",style=discord.ButtonStyle.danger,custom_id="pibble:close")
    async def close(self,i,b):
        r=await self.bot.db.one("SELECT id,opener_id,status FROM tickets WHERE channel_id=?",(i.channel_id,))
        if not r or r["status"]!="open": return await i.response.send_message("Ya cerrado.",ephemeral=True)
        if i.user.id!=r["opener_id"] and not i.user.guild_permissions.manage_channels: return await i.response.send_message("No autorizado.",ephemeral=True)
        await self.bot.db.execute("UPDATE tickets SET status='closed' WHERE id=?",(r["id"],))
        await i.response.send_message("Ticket cerrado; el canal se eliminará en unos segundos.")
        await i.channel.delete(delay=8,reason=f"Ticket cerrado por {i.user}")
class TicketPanel(discord.ui.View):
    def __init__(self,bot): super().__init__(timeout=None); self.bot=bot
    @discord.ui.button(label="Crear ticket",style=discord.ButtonStyle.success,custom_id="pibble:create")
    async def create(self,i,b):
        r=await self.bot.db.one("SELECT channel_id FROM tickets WHERE guild_id=? AND opener_id=? AND status='open'",(i.guild_id,i.user.id))
        if r:
            ch=i.guild.get_channel(r["channel_id"])
            if ch: return await i.response.send_message(f"Ya tienes {ch.mention}.",ephemeral=True)
        cfg=await self.bot.db.guild(i.guild_id)
        cat=i.guild.get_channel(cfg["ticket_category_id"]) if cfg["ticket_category_id"] else None
        ow={i.guild.default_role:discord.PermissionOverwrite(view_channel=False),i.user:discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True),i.guild.me:discord.PermissionOverwrite(view_channel=True,send_messages=True,manage_channels=True)}
        if cfg["ticket_support_role_id"]:
            role=i.guild.get_role(cfg["ticket_support_role_id"])
            if role: ow[role]=discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True)
        ch=await i.guild.create_text_channel(f"ticket-{i.user.name[:16]}",category=cat if isinstance(cat,discord.CategoryChannel) else None,overwrites=ow)
        tid=await self.bot.db.execute("INSERT INTO tickets(guild_id,channel_id,opener_id) VALUES(?,?,?)",(i.guild_id,ch.id,i.user.id))
        await ch.send(f"{i.user.mention} · Ticket #{tid}",view=TicketControls(self.bot))
        await i.response.send_message(f"Creado: {ch.mention}",ephemeral=True)
class Tickets(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="ticket-panel",description="Publica el panel de tickets.")
    @staff()
    async def panel(self,i:discord.Interaction,channel:discord.TextChannel):
        await channel.send(embed=discord.Embed(title="Pibble Community · Soporte",description="Pulsa para abrir un ticket privado."),view=TicketPanel(self.bot))
        await i.response.send_message("Panel publicado.",ephemeral=True)
    @app_commands.command(name="ticket-config",description="Configura categoría y rol de soporte.")
    @staff()
    async def config(self,i:discord.Interaction,category:discord.CategoryChannel,support_role:discord.Role):
        await self.bot.db.set(i.guild_id,ticket_category_id=category.id,ticket_support_role_id=support_role.id)
        await i.response.send_message("Configuración guardada.",ephemeral=True)
async def setup(bot): await bot.add_cog(Tickets(bot))
