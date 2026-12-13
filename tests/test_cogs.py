import asyncio
from config import Settings
from core.bot import PibbleBot

def test_all_cogs_load_and_register_commands():
    async def run():
        bot=PibbleBot(Settings("not-a-real-token",":memory:","INFO",set()))
        try:
            modules=("admin","automation","backup","birthdays","community","economy","giveaways","help","invites","logs","moderation","polls","reminders","roles","security","staff","suggestions","tickets","tools","welcome")
            for name in modules: await bot.load_extension("cogs."+name)
            names={command.name for command in bot.tree.get_commands()}
            assert {"setup","ban","unban","kick","timeout","warn","warnlist","purge","ticket-panel","rank","daily","balance","work","pay","suggest","giveaway","poll","remind","birthday","invites","invite-top","help"} <= names
        finally: await bot.close()
    asyncio.run(run())
