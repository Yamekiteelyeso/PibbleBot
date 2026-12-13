import discord
import html
import io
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
        # Build a safe HTML transcript before deleting the private channel.
        lines = []
        async for message in i.channel.history(limit=500, oldest_first=True):
            stamp = message.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            author = html.escape(f"{message.author} ({message.author.id})")
            body = html.escape(message.content or "[Sin texto]").replace(chr(10), "<br>")
            attachments = "".join(
                f'<div class="attachment"><a href="{html.escape(a.url, quote=True)}">{html.escape(a.filename)}</a></div>'
                for a in message.attachments
            )
            lines.append(
                f'<article><header>{author} <time>{stamp}</time></header>'
                f'<div class="body">{body}</div>{attachments}</article>'
            )
        document = (
            "<!doctype html><html lang='es'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Transcripción de ticket</title><style>"
            "body{font:15px system-ui;background:#10131b;color:#e8eaf0;margin:0;padding:24px}"
            "main{max-width:900px;margin:auto}h1{font-size:22px}article{padding:14px 0;border-bottom:1px solid #303746}"
            "header{font-weight:600;color:#b9c7ff}time{font-weight:400;color:#929bad;font-size:12px;margin-left:8px}"
            ".body{white-space:normal;overflow-wrap:anywhere;margin-top:7px}.attachment{font-size:13px;margin-top:6px}"
            "a{color:#9db7ff}</style><main>"
            f"<h1>Transcripción · {html.escape(i.channel.name)}</h1>"
            f"<p>Servidor: {html.escape(i.guild.name)} · Canal: {i.channel.id}</p>"
            + "".join(lines) + "</main></html>"
        )
        transcript = discord.File(
            io.BytesIO(document.encode("utf-8")),
            filename=f"ticket-{i.channel.id}-transcript.html",
        )
        await self.bot.db.execute("UPDATE tickets SET status='closed' WHERE id=?",(r["id"],))
        await i.response.send_message(
            "Ticket cerrado. Se adjunta la transcripción HTML (máximo 500 mensajes).",
            file=transcript,
            ephemeral=True,
        )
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
