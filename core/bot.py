import logging
from pathlib import Path
import discord
from discord.ext import commands
from database import Database
from dashboard import Dashboard

log=logging.getLogger("pibble")

class PibbleBot(commands.Bot):
    def __init__(self,settings):
        intents=discord.Intents.default()
        intents.members=True
        intents.message_content=True
        super().__init__(command_prefix=commands.when_mentioned,intents=intents,
            allowed_mentions=discord.AllowedMentions(everyone=False,users=True,roles=False))
        self.remove_command("help")
        self.settings=settings
        self.db=Database(settings.database_path)
        self.dashboard=Dashboard(self)

    async def setup_hook(self):
        await self.db.connect()
        for path in sorted(Path("cogs").glob("*.py")):
            if not path.name.startswith("_"):
                await self.load_extension("cogs."+path.stem)
        from cogs.tickets import TicketPanel,TicketControls
        self.add_view(TicketPanel(self))
        self.add_view(TicketControls(self))
        await self.tree.sync()
        await self.dashboard.start()

    async def close(self):
        await self.dashboard.close()
        await self.db.close()
        await super().close()

    async def on_ready(self):
        log.info("Ready: %s",self.user)

    async def on_app_command_error(self,interaction,error):
        log.exception("Application command failed",exc_info=error)
        message="No se pudo completar la acción. Comprueba los permisos del bot."
        try:
            if interaction.response.is_done():
                await interaction.followup.send(message,ephemeral=True)
            else:
                await interaction.response.send_message(message,ephemeral=True)
        except discord.HTTPException:
            pass
