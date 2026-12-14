import asyncio
import time
from collections import defaultdict, deque

import discord
from discord import app_commands
from discord.ext import commands

from cogs.moderation import staff


class AntiNuke(commands.Cog):
    """Audit-log burst detection with optional, conservative automatic timeout."""

    def __init__(self, bot):
        self.bot = bot
        self.events = defaultdict(deque)
        self.alert_cooldown = {}
        self.seen_entries = {}

    async def _latest_entry(self, guild, actions, target_id=None):
        now = time.monotonic()
        self.seen_entries = {key: stamp for key, stamp in self.seen_entries.items() if now - stamp < 120}
        try:
            async for entry in guild.audit_logs(limit=20):
                age = (discord.utils.utcnow() - entry.created_at).total_seconds()
                if age > 15:
                    break
                if entry.action not in actions:
                    continue
                entry_target = getattr(entry.target, "id", None)
                if target_id is not None and entry_target != target_id:
                    continue
                if entry.id in self.seen_entries:
                    return None
                self.seen_entries[entry.id] = now
                return entry
        except (discord.Forbidden, discord.HTTPException):
            return None
        return None

    async def _quarantine_actor(self, guild, actor, config):
        if not config["anti_nuke_auto_timeout"]:
            return False, "timeout automático desactivado"
        if not isinstance(actor, discord.Member):
            actor = guild.get_member(actor.id)
        if actor is None:
            return False, "responsable no está en el servidor"
        if actor.id == guild.owner_id or actor.guild_permissions.administrator:
            return False, "no se sancionan propietarios ni administradores"
        me = guild.me
        if not me or not me.guild_permissions.moderate_members:
            return False, "al bot le falta Moderar miembros"
        if actor.top_role >= me.top_role or not actor.is_timed_out():
            # The role check is the important guard; existing timeouts can be extended.
            if actor.top_role >= me.top_role:
                return False, "jerarquía de roles insuficiente"
        minutes = max(1, min(int(config["anti_nuke_timeout_minutes"] or 10), 1440))
        try:
            await actor.timeout(
                discord.utils.utcnow() + discord.timedelta(minutes=minutes),
                reason="Pibble Bot: umbral anti-nuke superado",
            )
            return True, f"responsable aislado mediante timeout de {minutes} minutos"
        except (discord.Forbidden, discord.HTTPException):
            return False, "Discord rechazó el timeout; revisa permisos y jerarquía"

    async def record(self, guild, actions, target_id=None):
        config = await self.bot.db.guild(guild.id)
        if not config["anti_nuke_enabled"]:
            return
        if not guild.me or not guild.me.guild_permissions.view_audit_log:
            return

        await asyncio.sleep(1)
        entry = await self._latest_entry(guild, set(actions), target_id)
        if entry is None or entry.user is None:
            return
        actor = entry.user
        if actor.id in {guild.owner_id, self.bot.user.id}:
            return

        await self.bot.db.execute(
            "INSERT INTO audit_events(guild_id,actor_id,action,target) VALUES(?,?,?,?)",
            (guild.id, actor.id, entry.action.name, str(getattr(entry.target, "id", ""))),
        )

        now = time.monotonic()
        key = (guild.id, actor.id)
        bucket = self.events[key]
        bucket.append((now, entry.action.name))
        window = max(5, min(int(config["anti_nuke_window"] or 10), 60))
        while bucket and now - bucket[0][0] > window:
            bucket.popleft()
        threshold = max(3, min(int(config["anti_nuke_threshold"] or 4), 20))
        if len(bucket) < threshold or now - self.alert_cooldown.get(key, 0) < 60:
            return
        self.alert_cooldown[key] = now

        timed_out, outcome = await self._quarantine_actor(guild, actor, config)
        channel = guild.get_channel(config["mod_log_channel_id"]) if config["mod_log_channel_id"] else None
        if isinstance(channel, discord.TextChannel):
            labels = ", ".join(name.replace("_", " ") for _, name in list(bucket)[-8:])
            embed = discord.Embed(
                title="Alerta Anti-Nuke",
                description=(
                    f"Se detectaron **{len(bucket)} acciones destructivas** de {actor.mention} "
                    f"en {window} segundos.\nAcciones: {labels}\n\nResultado: **{outcome}**"
                ),
                color=discord.Color.red(),
            )
            embed.set_footer(text="Revisa el registro de auditoría. La recuperación de canales y roles requiere intervención manual.")
            try:
                await channel.send(embed=embed)
            except discord.HTTPException:
                pass

    @app_commands.command(name="antinuke-config", description="Configura alertas y respuesta anti-nuke.")
    @staff()
    async def configure(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        threshold: app_commands.Range[int, 3, 20] = 4,
        window_seconds: app_commands.Range[int, 5, 60] = 10,
        auto_timeout: bool = False,
        timeout_minutes: app_commands.Range[int, 1, 1440] = 10,
    ):
        await self.bot.db.set(
            interaction.guild_id,
            anti_nuke_enabled=int(enabled),
            anti_nuke_threshold=threshold,
            anti_nuke_window=window_seconds,
            anti_nuke_auto_timeout=int(auto_timeout),
            anti_nuke_timeout_minutes=timeout_minutes,
        )
        state = "activadas" if enabled else "desactivadas"
        response = (
            f"Alertas anti-nuke {state}. Umbral: {threshold} acciones en {window_seconds} segundos.\n"
            f"Timeout automático: {'activado' if auto_timeout else 'desactivado'} "
            f"({timeout_minutes} minutos)."
        )
        await interaction.response.send_message(response, ephemeral=True)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        await self.record(channel.guild, {discord.AuditLogAction.channel_delete}, channel.id)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        await self.record(role.guild, {discord.AuditLogAction.role_delete}, role.id)

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        await self.record(guild, {discord.AuditLogAction.ban}, user.id)

    @commands.Cog.listener()
    async def on_webhooks_update(self, channel):
        await self.record(channel.guild, {
            discord.AuditLogAction.webhook_create,
            discord.AuditLogAction.webhook_delete,
            discord.AuditLogAction.webhook_update,
        }, channel.id)


async def setup(bot):
    await bot.add_cog(AntiNuke(bot))
