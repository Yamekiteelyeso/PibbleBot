import asyncio
from database import Database

def test_sqlite_initializes_and_isolates_guild_settings(tmp_path):
    async def run():
        db=Database(str(tmp_path/"pibble.sqlite3"))
        await db.connect()
        try:
            first=await db.guild(100)
            second=await db.guild(200)
            assert first["anti_spam"]==1
            await db.set(100,welcome_channel_id=1234,welcome_message="Hola {user}")
            updated=await db.guild(100)
            untouched=await db.guild(200)
            assert updated["welcome_channel_id"]==1234
            assert untouched["welcome_channel_id"] is None
        finally:
            await db.close()
    asyncio.run(run())
