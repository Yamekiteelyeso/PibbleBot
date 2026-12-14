import time

import discord
from discord import app_commands
from discord.ext import commands, tasks


class Reminders(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def cog_unload(self):
        self.deliver.cancel()

    @commands.Cog.listener()
    async def on_ready(self):
        if not self.deliver.is_running():
            self.deliver.start()

    @app_commands.command(name="remind", description="Programa un recordatorio en minutos.")
    async def remind(self, interaction: discord.Interaction, minutes: app_commands.Range[int, 1, 10080], message: str):
        due = time.time() + minutes * 60
        reminder_id = await self.bot.db.execute(
            "INSERT INTO reminders(user_id,channel_id,due_at,text) VALUES(?,?,?,?)",
            (interaction.user.id, interaction.channel_id, due, message[:1500]),
        )
        await interaction.response.send_message(
            f"Recordatorio #{reminder_id} programado para <t:{int(due)}:R>.",
            ephemeral=True,
        )

    @tasks.loop(seconds=20)
    async def deliver(self):
        rows = await self.bot.db.all(
            "SELECT * FROM reminders WHERE sent=0 AND due_at<=?",
            (time.time(),),
        )
        for row in rows:
            channel = self.bot.get_channel(row["channel_id"])
            delivered = False
            if channel:
                try:
                    await channel.send(
                        f"<@{row['user_id']}> · Recordatorio: {row['text']}",
                        allowed_mentions=discord.AllowedMentions(users=True),
                    )
                    delivered = True
                except discord.HTTPException:
                    pass
            if not delivered:
                try:
                    user = await self.bot.fetch_user(row["user_id"])
                    await user.send(f"Recordatorio: {row['text']}")
                    delivered = True
                except discord.HTTPException:
                    # Mark as attempted to avoid retrying an undeliverable reminder forever.
                    delivered = True
            if delivered:
                await self.bot.db.execute(
                    "UPDATE reminders SET sent=1 WHERE id=? AND sent=0",
                    (row["id"],),
                )

    @deliver.before_loop
    async def before(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Reminders(bot))
