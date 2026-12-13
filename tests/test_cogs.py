import asyncio
from config import Settings
from core.bot import PibbleBot

def test_all_cogs_load_and_register_slash_commands():
    async def run():
        bot=PibbleBot(Settings("not-a-real-token",":memory:","INFO",set()))
        try:
            for name in ("cogs.admin","cogs.community","cogs.moderation","cogs.security","cogs.tickets","cogs.tools","cogs.welcome"):
                await bot.load_extension(name)
            names={command.name for command in bot.tree.get_commands()}
            assert {"setup","ban","kick","timeout","warn","purge","ticket-panel","rank","daily","ping","avatar"} <= names
        finally:
            await bot.close()
    asyncio.run(run())
