import time
import discord
from discord import app_commands
from discord.ext import commands, tasks
from cogs.moderation import staff


class AdvancedModeration(commands.Cog):
    """Persistent timed bans and a reviewable appeal workflow."""

    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.expire_timed_bans.start()

    def cog_unload(self):
        self.expire_timed_bans.cancel()

    @tasks.loop(seconds=30)
    async def expire_timed_bans(self):
        rows = await self.bot.db.all(
            "SELECT id,guild_id,user_id FROM timed_bans WHERE active=1 AND expires_at<=?",
            (time.time(),),
        )
        for row in rows:
            guild = self.bot.get_guild(row["guild_id"])
            if guild is None:
                continue
            try:
                user = await self.bot.fetch_user(row["user_id"])
                await guild.unban(user, reason="Pibble Bot: terminó la sanción temporal")
            except discord.NotFound:
                pass
            except (discord.Forbidden, discord.HTTPException):
                # Keep it active so the next cycle can retry after permissions/API issues.
                continue
            await self.bot.db.execute("UPDATE timed_bans SET active=0 WHERE id=?", (row["id"],))

    @expire_timed_bans.before_loop
    async def before_expiry_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="tempban", description="Banea a un usuario por tiempo limitado.")
    @staff()
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def tempban(
        self,
        interaction: discord.Interaction,
        user_id: app_commands.Range[int, 1, 9223372036854775807],
        minutes: app_commands.Range[int, 1, 525600],
        reason: str,
    ):
        try:
            user = await self.bot.fetch_user(user_id)
        except discord.NotFound:
            return await interaction.response.send_message("No se encontró ese usuario.", ephemeral=True)
        existing = await self.bot.db.one(
            "SELECT id FROM timed_bans WHERE guild_id=? AND user_id=? AND active=1",
            (interaction.guild_id, user_id),
        )
        if existing:
            return await interaction.response.send_message(
                "Ese usuario ya tiene una sanción temporal activa.", ephemeral=True
            )
        await interaction.response.defer(ephemeral=True)
        await interaction.guild.ban(
            user, reason=f"{interaction.user}: {reason}", delete_message_seconds=0
        )
        expires_at = time.time() + minutes * 60
        await self.bot.db.execute(
            "INSERT INTO timed_bans(guild_id,user_id,expires_at,reason) VALUES(?,?,?,?)",
            (interaction.guild_id, user_id, expires_at, reason[:1000]),
        )
        case_id = await self.bot.db.execute(
            "INSERT INTO cases(guild_id,target_id,moderator_id,action,reason) VALUES(?,?,?,?,?)",
            (interaction.guild_id, user_id, interaction.user.id, "TEMPBAN", reason[:1000]),
        )
        await interaction.followup.send(
            f"Usuario baneado durante {minutes} minutos. Caso #{case_id}.", ephemeral=True
        )

    @app_commands.command(name="appeal", description="Presenta una apelación de una sanción.")
    async def appeal(self, interaction: discord.Interaction, case_id: int, reason: str):
        if len(reason.strip()) < 10:
            return await interaction.response.send_message(
                "Explica el motivo con al menos 10 caracteres.", ephemeral=True
            )
        case = await self.bot.db.one(
            "SELECT id,action FROM cases WHERE id=? AND guild_id=? AND target_id=?",
            (case_id, interaction.guild_id, interaction.user.id),
        )
        if not case:
            return await interaction.response.send_message(
                "No se encontró una sanción tuya con ese número de caso.", ephemeral=True
            )
        previous = await self.bot.db.one("SELECT id,status FROM appeals WHERE case_id=?", (case_id,))
        if previous and previous["status"] == "pending":
            return await interaction.response.send_message(
                "Ya existe una apelación pendiente para ese caso.", ephemeral=True
            )
        if previous:
            return await interaction.response.send_message(
                "Ese caso ya fue revisado. Contacta al equipo si necesitas más información.",
                ephemeral=True,
            )
        appeal_id = await self.bot.db.execute(
            "INSERT INTO appeals(guild_id,case_id,user_id,reason) VALUES(?,?,?,?)",
            (interaction.guild_id, case_id, interaction.user.id, reason[:1500]),
        )
        config = await self.bot.db.guild(interaction.guild_id)
        channel = interaction.guild.get_channel(config["mod_log_channel_id"]) if config["mod_log_channel_id"] else None
        if isinstance(channel, discord.TextChannel):
            embed = discord.Embed(title=f"Apelación #{appeal_id} · Caso #{case_id}", color=discord.Color.orange())
            embed.add_field(name="Usuario", value=f"{interaction.user.mention} ({interaction.user.id})", inline=False)
            embed.add_field(name="Sanción", value=case["action"])
            embed.add_field(name="Motivo", value=reason[:1000], inline=False)
            await channel.send(embed=embed)
        await interaction.response.send_message(
            f"Apelación #{appeal_id} enviada al equipo de moderación.", ephemeral=True
        )

    @app_commands.command(name="appeal-review", description="Aprueba o rechaza una apelación.")
    @app_commands.choices(decision=[app_commands.Choice(name="Aceptar", value="accepted"), app_commands.Choice(name="Rechazar", value="rejected")])
    @staff()
    async def appeal_review(
        self,
        interaction: discord.Interaction,
        appeal_id: int,
        decision: app_commands.Choice[str],
        note: str,
    ):
        appeal = await self.bot.db.one(
            "SELECT id,status,user_id,case_id FROM appeals WHERE id=? AND guild_id=?",
            (appeal_id, interaction.guild_id),
        )
        if not appeal or appeal["status"] != "pending":
            return await interaction.response.send_message(
                "Apelación inexistente o ya revisada.", ephemeral=True
            )
        status = decision.value
        await self.bot.db.execute(
            "UPDATE appeals SET status=?,reviewer_id=?,review_note=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=?",
            (status, interaction.user.id, note[:1000], appeal_id),
        )
        config = await self.bot.db.guild(interaction.guild_id)
        channel = interaction.guild.get_channel(config["mod_log_channel_id"]) if config["mod_log_channel_id"] else None
        if isinstance(channel, discord.TextChannel):
            color = discord.Color.green() if status == "accepted" else discord.Color.red()
            embed = discord.Embed(title=f"Apelación #{appeal_id} · {status}", description=note[:1000], color=color)
            embed.add_field(name="Usuario", value=f"<@{appeal['user_id']}>")
            embed.add_field(name="Caso", value=f"#{appeal['case_id']}")
            embed.add_field(name="Revisó", value=interaction.user.mention)
            await channel.send(embed=embed)
        await interaction.response.send_message(
            f"Apelación #{appeal_id}: {status}. La resolución queda registrada; cualquier retirada de sanción debe ejecutarse explícitamente.",
            ephemeral=True,
        )

mport time
import discord
from discord import app_commands
from discord.ext import commands, tasks
from cogs.moderation import staff


class AdvancedModeration(commands.Cog):
    """Persistent timed bans and a reviewable appeal workflow."""

    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.expire_timed_bans.start()

    def cog_unload(self):
        self.expire_timed_bans.cancel()

    @tasks.loop(seconds=30)
    async def expire_timed_bans(self):
        rows = await self.bot.db.all(
            "SELECT id,guild_id,user_id FROM timed_bans WHERE active=1 AND expires_at<=?",
            (time.time(),),
        )
        for row in rows:
            guild = self.bot.get_guild(row["guild_id"])
            if guild is None:
                continue
            try:
                user = await self.bot.fetch_user(row["user_id"])
                await guild.unban(user, reason="Pibble Bot: terminó la sanción temporal")
            except discord.NotFound:
                pass
            except (discord.Forbidden, discord.HTTPException):
                # Keep it active so the next cycle can retry after permissions/API issues.
                continue
            await self.bot.db.execute("UPDATE timed_bans SET active=0 WHERE id=?", (row["id"],))

    @expire_timed_bans.before_loop
    async def before_expiry_loop(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="tempban", description="Banea a un usuario por tiempo limitado.")
    @staff()
    @app_commands.checks.bot_has_permissions(ban_members=True)
    async def tempban(
        self,
        interaction: discord.Interaction,
        user_id: app_commands.Range[int, 1, 9223372036854775807],
        minutes: app_commands.Range[int, 1, 525600],
        reason: str,
    ):
        try:
            user = await self.bot.fetch_user(user_id)
        except discord.NotFound:
            return await interaction.response.send_message("No se encontró ese usuario.", ephemeral=True)
        existing = await self.bot.db.one(
            "SELECT id FROM timed_bans WHERE guild_id=? AND user_id=? AND active=1",
            (interaction.guild_id, user_id),
        )
        if existing:
            return await interaction.response.send_message(
                "Ese usuario ya tiene una sanción temporal activa.", ephemeral=True
            )
        await interaction.response.defer(ephemeral=True)
        await interaction.guild.ban(
            user, reason=f"{interaction.user}: {reason}", delete_message_seconds=0
        )
        expires_at = time.time() + minutes * 60
        await self.bot.db.execute(
            "INSERT INTO timed_bans(guild_id,user_id,expires_at,reason) VALUES(?,?,?,?)",
            (interaction.guild_id, user_id, expires_at, reason[:1000]),
        )
        case_id = await self.bot.db.execute(
            "INSERT INTO cases(guild_id,target_id,moderator_id,action,reason) VALUES(?,?,?,?,?)",
            (interaction.guild_id, user_id, interaction.user.id, "TEMPBAN", reason[:1000]),
        )
        await interaction.followup.send(
            f"Usuario baneado durante {minutes} minutos. Caso #{case_id}.", ephemeral=True
        )

    @app_commands.command(name="appeal", description="Presenta una apelación de una sanción.")
    async def appeal(self, interaction: discord.Interaction, case_id: int, reason: str):
        if len(reason.strip()) < 10:
            return await interaction.response.send_message(
                "Explica el motivo con al menos 10 caracteres.", ephemeral=True
            )
        case = await self.bot.db.one(
            "SELECT id,action FROM cases WHERE id=? AND guild_id=? AND target_id=?",
            (case_id, interaction.guild_id, interaction.user.id),
        )
        if not case:
            return await interaction.response.send_message(
                "No se encontró una sanción tuya con ese número de caso.", ephemeral=True
            )
        previous = await self.bot.db.one("SELECT id,status FROM appeals WHERE case_id=?", (case_id,))
        if previous and previous["status"] == "pending":
            return await interaction.response.send_message(
                "Ya existe una apelación pendiente para ese caso.", ephemeral=True
            )
        if previous:
            return await interaction.response.send_message(
                "Ese caso ya fue revisado. Contacta al equipo si necesitas más información.",
                ephemeral=True,
            )
        appeal_id = await self.bot.db.execute(
            "INSERT INTO appeals(guild_id,case_id,user_id,reason) VALUES(?,?,?,?)",
            (interaction.guild_id, case_id, interaction.user.id, reason[:1500]),
        )
        config = await self.bot.db.guild(interaction.guild_id)
        channel = interaction.guild.get_channel(config["mod_log_channel_id"]) if config["mod_log_channel_id"] else None
        if isinstance(channel, discord.TextChannel):
            embed = discord.Embed(title=f"Apelación #{appeal_id} · Caso #{case_id}", color=discord.Color.orange())
            embed.add_field(name="Usuario", value=f"{interaction.user.mention} ({interaction.user.id})", inline=False)
            embed.add_field(name="Sanción", value=case["action"])
            embed.add_field(name="Motivo", value=reason[:1000], inline=False)
            await channel.send(embed=embed)
        await interaction.response.send_message(
            f"Apelación #{appeal_id} enviada al equipo de moderación.", ephemeral=True
        )

    @app_commands.command(name="appeal-review", description="Aprueba o rechaza una apelación.")
    @app_commands.choices(decision=[app_commands.Choice(name="Aceptar", value="accepted"), app_commands.Choice(name="Rechazar", value="rejected")])
    @staff()
    async def appeal_review(
        self,
        interaction: discord.Interaction,
        appeal_id: int,
        decision: app_commands.Choice[str],
        note: str,
    ):
        appeal = await self.bot.db.one(
            "SELECT id,status,user_id,case_id FROM appeals WHERE id=? AND guild_id=?",
            (appeal_id, interaction.guild_id),
        )
        if not appeal or appeal["status"] != "pending":
            return await interaction.response.send_message(
                "Apelación inexistente o ya revisada.", ephemeral=True
            )
        status = decision.value
        await self.bot.db.execute(
            "UPDATE appeals SET status=?,reviewer_id=?,review_note=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=?",
            (status, interaction.user.id, note[:1000], appeal_id),
        )
        config = await self.bot.db.guild(interaction.guild_id)
        channel = interaction.guild.get_channel(config["mod_log_channel_id"]) if config["mod_log_channel_id"] else None
        if isinstance(channel, discord.TextChannel):
            color = discord.Color.green() if status == "accepted" else discord.Color.red()
            embed = discord.Embed(title=f"Apelación #{appeal_id} · {status}", description=note[:1000], color=color)
            embed.add_field(name="Usuario", value=f"<@{appeal['user_id']}>")
            embed.add_field(name="Caso", value=f"#{appeal['case_id']}")
            embed.add_field(name="Revisó", value=interaction.user.mention)
            await channel.send(embed=embed)
        await interaction.response.send_message(
            f"Apelación #{appeal_id}: {status}. La resolución queda registrada; cualquier retirada de sanción debe ejecutarse explícitamente.",
            ephemeral=True,
        )

    @appeal_review.autocomplete("decision")
    async def decision_autocomplete(self, interaction: discord.Interaction, current: str):
        return [
            app_commands.Choice(name="Aceptar", value="accepted"),
            app_commands.Choice(name="Rechazar", value="rejected"),
        ]


async def setup(bot):
    await bot.add_cog(AdvancedModeration(bot))
