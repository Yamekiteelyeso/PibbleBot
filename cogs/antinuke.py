import time
from collections import defaultdict, deque

import discord
from discord import app_commands
from discord.ext import commands

from cogs.moderation import staff


class AntiNuke(commands.Cog):
    """Best-effort audit-log burst detection. Disabled by default; alert-only."""

    def __init__(self, bot):
        self.bot = bot
        self.events = defaultdict(deque)
        self.alert_cooldown = {}

    async def record(self, guild, action, target_id=None):
        config = await self.bot.db.guild(guild.id)
        if not config["anti_nuke_enabled"]:
            return
        if not guild.me.guild_permissions.view_audit_log:
            return

        await discord.utils.sleep_until(discord.utils.utcnow() + discord.utils.timedelta(seconds=1))
        entry_found = None
        try:
            async for entry in guild.audit_logs(limit=8, action=action):
                age = (discord.utils.utcnow() - entry.created_at).total_seconds()
                if age > 12:
                    break
                entry_target = getattr(entry.target, "id", None)
                if target_id is not None and entry_target != target_id:
                    continue
                entry_found = entry
                break
        except (discord.Forbidden, discord.HTTPException):
            return

        if entry_found is None or entry_found.user is None:
            return
        actor = entry_found.user
        if actor.id in {guild.owner_id, self.bot.user.id}:
            return

        now = time.monotonic()
        key = (guild.id, actor.id)
        bucket = self.events[key]
        bucket.append((now, action.name))
        window = int(config["anti_nuke_window"] or 10)
        while bucket and now - bucket[0][0] > window:
            bucket.popleft()
        threshold = int(config["anti_nuke_threshold"] or 4)
        if len(bucket) < threshold or now - self.alert_cooldown.get(key, 0) < 60:
            return
        self.alert_cooldown[key] = now

        channel = guild.get_channel(config["mod_log_channel_id"]) if config["mod_log_channel_id"] else None
        if isinstance(channel, discord.TextChannel):
            labels = ", ".join(name.replace("_", " ") for _, name in list(bucket)[-8:])
            embed = discord.Embed(
                title="Alerta Anti-Nuke",
                description=(
                    f"Se detectaron **{len(bucket)} acciones destructivas** de {actor.mention} "
                    f"en {window} segundos.\nAcciones: {labels}"
                ),
                color=discord.Color.red(),
            )
            embed.set_footer(text="Detección por audit log; requiere revisión manual. No se ejecutó una sanción automática.")
            try:
                await channel.send(embed=embed)
            except discord.HTTPException:
                pass

    @app_commands.command(name="antinuke-config", description="Activa o configura las alertas anti-nuke.")
    @staff()
    async def configure(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        threshold: app_commands.Range[int, 3, 20] = 4,
        window_seconds: app_commands.Range[int, 5, 60] = 10,
    ):
        await self.bot.db.set(
            interaction.guild_id,
            anti_nuke_enabled=int(enabled),
            anti_nuke_threshold=threshold,
            anti_nuke_window=window_seconds,
        )
        state = "activadas" if enabled else "desactivadas"
        await interaction.response.send_message(
            f"Alertas anti-nuke {state}. Umbral: {threshold} acciones en {window_seconds} segundos.",
            ephemeral=True,
        )

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        await self.record(channel.guild, discord.AuditLogAction.channel_delete, channel.id)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        await self.record(role.guild, discord.AuditLogAction.role_delete, role.id)

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        await self.record(guild, discord.AuditLogAction.ban, user.id)

    @commands.Cog.listener()
    async def on_webhooks_update(self, channel):
        for action in (
            discord.AuditLogAction.webhook_create,
            discord.AuditLogAction.webhook_delete,
            discord.AuditLogAction.webhook_update,
        ):
            await self.record(channel.guild, action)


async def setup(bot):
    await bot.add_cog(AntiNuke(bot))
