import random
from datetime import date
import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff


ACHIEVEMENTS = [
    ("first_steps", "Primeros pasos", "Alcanza 100 XP.", "xp", 100, 50),
    ("active_member", "Miembro activo", "Alcanza 1.000 XP.", "xp", 1000, 250),
    ("veteran", "Veterano", "Alcanza 10.000 XP.", "xp", 10000, 1000),
    ("saver", "Ahorrador", "Acumula 5.000 monedas.", "coins", 5000, 200),
]


class Progression(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        for code, name, description, metric, threshold, reward in ACHIEVEMENTS:
            await self.bot.db.execute(
                "INSERT OR IGNORE INTO achievements(code,name,description,metric,threshold,reward) VALUES(?,?,?,?,?,?)",
                (code, name, description, metric, threshold, reward),
            )

    async def ensure_missions(self, guild_id):
        today = date.today().isoformat()
        defaults = [
            ("chat_10", "Conversador", "Envía 10 mensajes hoy.", "messages", 10, 75),
            ("chat_30", "Muy activo", "Envía 30 mensajes hoy.", "messages", 30, 150),
            ("daily_1", "Recompensa diaria", "Reclama tu recompensa diaria.", "daily", 1, 50),
        ]
        for code, name, desc, metric, target, reward in defaults:
            await self.bot.db.execute(
                "INSERT OR IGNORE INTO missions(guild_id,code,name,description,metric,target,reward,period,period_key) "
                "VALUES(?,?,?,?,?,?,?,'daily',?)",
                (guild_id, code, name, desc, metric, target, reward, today),
            )
        return today

    @commands.Cog.listener()
    async def on_message(self, message):
        if not message.guild or message.author.bot:
            return
        today = await self.ensure_missions(message.guild.id)
        rows = await self.bot.db.all(
            "SELECT id,target FROM missions WHERE guild_id=? AND period_key=? AND metric='messages' AND active=1",
            (message.guild.id, today),
        )
        for mission in rows:
            await self.bot.db.execute(
                "INSERT INTO mission_progress(guild_id,user_id,mission_id,progress) VALUES(?,?,?,1) "
                "ON CONFLICT(guild_id,user_id,mission_id) DO UPDATE SET progress=MIN(progress+1,?)",
                (message.guild.id, message.author.id, mission["id"], mission["target"]),
            )

    @app_commands.command(name="missions", description="Consulta tus misiones diarias.")
    async def missions(self, interaction: discord.Interaction):
        today = await self.ensure_missions(interaction.guild_id)
        rows = await self.bot.db.all(
            "SELECT m.id,m.name,m.description,m.target,m.reward,COALESCE(p.progress,0) AS progress,"
            "COALESCE(p.claimed,0) AS claimed FROM missions m LEFT JOIN mission_progress p "
            "ON p.mission_id=m.id AND p.guild_id=m.guild_id AND p.user_id=? "
            "WHERE m.guild_id=? AND m.period_key=? AND m.active=1 ORDER BY m.id",
            (interaction.user.id, interaction.guild_id, today),
        )
        lines = []
        for row in rows:
            state = " · Reclamada" if row["claimed"] else ""
            lines.append(
                f"**{row['name']}** — {row['progress']}/{row['target']}\n"
                f"{row['description']} · Recompensa: {row['reward']} monedas{state}"
            )
        embed = discord.Embed(title="Misiones diarias", description="\n\n".join(lines))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="mission-claim", description="Reclama las misiones completadas.")
    async def mission_claim(self, interaction: discord.Interaction):
        today = await self.ensure_missions(interaction.guild_id)
        total = 0
        async with self.bot.db.lock:
            await self.bot.db.conn.execute("BEGIN IMMEDIATE")
            try:
                rows = await (await self.bot.db.conn.execute(
                    "SELECT m.id,m.reward FROM missions m JOIN mission_progress p "
                    "ON p.mission_id=m.id AND p.guild_id=m.guild_id "
                    "WHERE m.guild_id=? AND m.period_key=? AND p.user_id=? "
                    "AND p.progress>=m.target AND p.claimed=0",
                    (interaction.guild_id, today, interaction.user.id),
                )).fetchall()
                for row in rows:
                    await self.bot.db.conn.execute(
                        "UPDATE mission_progress SET claimed=1 WHERE guild_id=? AND user_id=? AND mission_id=? AND claimed=0",
                        (interaction.guild_id, interaction.user.id, row["id"]),
                    )
                    total += row["reward"]
                if total:
                    await self.bot.db.conn.execute(
                        "INSERT INTO stats(guild_id,user_id,coins) VALUES(?,?,?) "
                        "ON CONFLICT(guild_id,user_id) DO UPDATE SET coins=coins+excluded.coins",
                        (interaction.guild_id, interaction.user.id, total),
                    )
                    await self.bot.db.conn.execute(
                        "INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'mission_reward')",
                        (interaction.guild_id, interaction.user.id, total),
                    )
                await self.bot.db.conn.commit()
            except Exception:
                await self.bot.db.conn.rollback()
                raise
        await interaction.response.send_message(
            f"Reclamaste {total:,} monedas." if total else "No tienes misiones completadas pendientes.",
            ephemeral=True,
        )

    @app_commands.command(name="achievements", description="Consulta tus logros.")
    async def achievements(self, interaction: discord.Interaction):
        rows = await self.bot.db.all(
            "SELECT a.name,a.description,a.reward,CASE WHEN u.achievement_id IS NULL THEN 0 ELSE 1 END AS unlocked "
            "FROM achievements a LEFT JOIN user_achievements u ON u.achievement_id=a.id "
            "AND u.guild_id=? AND u.user_id=? ORDER BY a.threshold",
            (interaction.guild_id, interaction.user.id),
        )
        embed = discord.Embed(title="Logros")
        embed.description = "\n".join(
            f"{'🏆' if row['unlocked'] else '🔒'} **{row['name']}** — {row['description']} (+{row['reward']})"
            for row in rows
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="achievements-check", description="Comprueba y entrega tus logros nuevos.")
    async def check_achievements(self, interaction: discord.Interaction):
        stats = await self.bot.db.one(
            "SELECT xp,coins FROM stats WHERE guild_id=? AND user_id=?",
            (interaction.guild_id, interaction.user.id),
        )
        xp = stats["xp"] if stats else 0
        coins = stats["coins"] if stats else 0
        unlocked = []
        async with self.bot.db.lock:
            await self.bot.db.conn.execute("BEGIN IMMEDIATE")
            try:
                rows = await (await self.bot.db.conn.execute(
                    "SELECT * FROM achievements WHERE (metric='xp' AND threshold<=?) "
                    "OR (metric='coins' AND threshold<=?)",
                    (xp, coins),
                )).fetchall()
                reward = 0
                for row in rows:
                    cur = await self.bot.db.conn.execute(
                        "INSERT OR IGNORE INTO user_achievements(guild_id,user_id,achievement_id) VALUES(?,?,?)",
                        (interaction.guild_id, interaction.user.id, row["id"]),
                    )
                    if cur.rowcount:
                        reward += row["reward"]
                        unlocked.append(row["name"])
                if reward:
                    await self.bot.db.conn.execute(
                        "UPDATE stats SET coins=coins+? WHERE guild_id=? AND user_id=?",
                        (reward, interaction.guild_id, interaction.user.id),
                    )
                    await self.bot.db.conn.execute(
                        "INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'achievement_reward')",
                        (interaction.guild_id, interaction.user.id, reward),
                    )
                await self.bot.db.conn.commit()
            except Exception:
                await self.bot.db.conn.rollback()
                raise
        message = f"Logros desbloqueados: {', '.join(unlocked)}. Recompensa: {reward} monedas." if unlocked else "No hay logros nuevos por reclamar."
        await interaction.response.send_message(message, ephemeral=True)

    @app_commands.command(name="mission-create", description="Crea una misión diaria personalizada.")
    @staff()
    async def mission_create(
        self, interaction: discord.Interaction, code: str, name: str, description: str,
        target: app_commands.Range[int, 1, 10000], reward: app_commands.Range[int, 1, 100000]
    ):
        if not code.replace("_", "").isalnum() or len(code) > 30:
            return await interaction.response.send_message("Código no válido.", ephemeral=True)
        today = date.today().isoformat()
        try:
            await self.bot.db.execute(
                "INSERT INTO missions(guild_id,code,name,description,metric,target,reward,period,period_key) "
                "VALUES(?,?,?,?, 'messages', ?,?,'daily',?)",
                (interaction.guild_id, code, name[:80], description[:200], target, reward, today),
            )
        except Exception:
            return await interaction.response.send_message("Ese código ya existe para hoy.", ephemeral=True)
        await interaction.response.send_message("Misión creada para hoy.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Progression(bot))
