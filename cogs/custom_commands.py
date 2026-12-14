import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff


class CustomCommands(commands.Cog):
    def __init__(self,bot):
        self.bot=bot
        self.group=app_commands.Group(name="custom",description="Comandos personalizados del servidor.")
        self.group.add_command(self.add)
        self.group.add_command(self.remove)
        self.group.add_command(self.run)
        self.bot.tree.add_command(self.group)

    def cog_unload(self):
        self.bot.tree.remove_command("custom",type=discord.AppCommandType.chat_input)

    @app_commands.command(name="add",description="Crea o actualiza un comando personalizado.")
    @staff()
    async def add(self,i:discord.Interaction,name:str,response:str):
        key=name.casefold().strip()
        if not key.replace("-","").replace("_","").isalnum() or len(key)>32:
            return await i.response.send_message("Nombre no válido; usa letras, números, guion o guion bajo.",ephemeral=True)
        if len(response)>1800:
            return await i.response.send_message("La respuesta supera 1800 caracteres.",ephemeral=True)
        await self.bot.db.execute(
            "INSERT INTO custom_commands(guild_id,name,response) VALUES(?,?,?) "
            "ON CONFLICT(guild_id,name) DO UPDATE SET response=excluded.response",
            (i.guild_id,key,response))
        await i.response.send_message(f"Comando personalizado /custom run {key} guardado.",ephemeral=True)

    @app_commands.command(name="remove",description="Elimina un comando personalizado.")
    @staff()
    async def remove(self,i:discord.Interaction,name:str):
        await self.bot.db.execute("DELETE FROM custom_commands WHERE guild_id=? AND name=?",
                                  (i.guild_id,name.casefold().strip()))
        await i.response.send_message("Comando eliminado si existía.",ephemeral=True)

    @app_commands.command(name="run",description="Ejecuta un comando personalizado.")
    async def run(self,i:discord.Interaction,name:str):
        row=await self.bot.db.one(
            "SELECT response FROM custom_commands WHERE guild_id=? AND name=?",
            (i.guild_id,name.casefold().strip()))
        if not row:
            return await i.response.send_message("Ese comando no existe.",ephemeral=True)
        safe=row["response"].replace("{user}",i.user.mention).replace("{username}",discord.utils.escape_markdown(i.user.name))
        await i.response.send_message(safe,allowed_mentions=discord.AllowedMentions(users=False,roles=False,everyone=False))


async def setup(bot):
    await bot.add_cog(CustomCommands(bot))
