import os
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands


class AI(commands.Cog):
    """Optional OpenAI-compatible chat completion provider."""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ask", description="Consulta al asistente IA configurado por el administrador.")
    @app_commands.checks.cooldown(1, 20, key=lambda i: (i.guild_id, i.user.id))
    async def ask(self, interaction: discord.Interaction, prompt: str):
        api_key = os.getenv("AI_API_KEY", "").strip()
        endpoint = os.getenv("AI_API_URL", "https://api.openai.com/v1/chat/completions").strip()
        model = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
        if not api_key:
            return await interaction.response.send_message(
                "La IA no está configurada. El administrador debe definir AI_API_KEY, AI_API_URL y AI_MODEL en el hosting.",
                ephemeral=True)
        if not prompt.strip() or len(prompt) > 3000:
            return await interaction.response.send_message("El texto debe tener entre 1 y 3000 caracteres.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "Eres el asistente de la comunidad Pibble. Responde en español, con claridad y sin afirmar que puedes ejecutar acciones en Discord."},
                {"role": "user", "content": prompt.strip()},
            ],
            "temperature": 0.6,
            "max_tokens": 700,
        }
        timeout = aiohttp.ClientTimeout(total=35)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    endpoint,
                    json=payload,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                ) as response:
                    if response.status != 200:
                        return await interaction.followup.send(
                            f"El proveedor IA respondió con HTTP {response.status}. Revisa endpoint, modelo y cuota.",
                            ephemeral=True)
                    data = await response.json()
            answer = data["choices"][0]["message"]["content"].strip()
            if not answer:
                answer = "El proveedor no devolvió una respuesta."
            await interaction.followup.send(answer[:1900], ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
        except (aiohttp.ClientError, KeyError, IndexError, ValueError):
            await interaction.followup.send("No se pudo contactar al proveedor IA o la respuesta no tuvo el formato esperado.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(AI(bot))
