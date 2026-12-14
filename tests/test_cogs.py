import asyncio
from pathlib import Path
from config import Settings
from core.bot import PibbleBot


def test_all_cogs_load_and_register_commands():
    async def run():
        bot=PibbleBot(Settings("not-a-real-token",":memory:","INFO",set()))
        try:
            await bot.db.connect()
            modules=sorted(path.stem for path in Path("cogs").glob("*.py") if not path.name.startswith("_"))
            for name in modules:
                await bot.load_extension("cogs."+name)
            names={command.name for command in bot.tree.get_commands()}
            assert {"setup","ban","unban","kick","timeout","warn","warnlist","purge",
                    "ticket-panel","rank","daily","balance","work","pay","suggest",
                    "giveaway","poll","remind","birthday","invites","invite-top","help",
                    "shop","buy","inventory","missions","mission-claim","achievements",
                    "staff-panel","ask","play","custom"} <= names
        finally:
            await bot.close()
    asyncio.run(run())
