import asyncio
import aiosqlite
from database import Database

def test_sqlite_initializes_and_isolates_guild_settings(tmp_path):
    async def run():
        db=Database(str(tmp_path/"pibble.sqlite3"))
        await db.connect()
        try:
            first=await db.guild(100); await db.guild(200)
            assert first["anti_spam"]==1
            await db.set(100,welcome_channel_id=1234,welcome_message="Hola {user}")
            assert (await db.guild(100))["welcome_channel_id"]==1234
            assert (await db.guild(200))["welcome_channel_id"] is None
        finally: await db.close()
    asyncio.run(run())

def test_transfer_is_atomic_and_prevents_negative_balance(tmp_path):
    async def run():
        db=Database(str(tmp_path/"economy.sqlite3")); await db.connect()
        try:
            await db.execute("INSERT INTO stats(guild_id,user_id,coins) VALUES(1,10,50)")
            assert await db.transfer(1,10,20,30)
            assert (await db.one("SELECT coins FROM stats WHERE guild_id=1 AND user_id=10"))["coins"] == 20
            assert (await db.one("SELECT coins FROM stats WHERE guild_id=1 AND user_id=20"))["coins"] == 30
            assert not await db.transfer(1,10,20,100)
        finally: await db.close()
    asyncio.run(run())

def test_migrates_existing_legacy_guild_config(tmp_path):
    async def run():
        path=str(tmp_path/"old.sqlite3")
        conn=await aiosqlite.connect(path)
        await conn.execute("CREATE TABLE guild_config(guild_id INTEGER PRIMARY KEY,welcome_channel_id INTEGER,welcome_message TEXT,goodbye_channel_id INTEGER,goodbye_message TEXT,mod_log_channel_id INTEGER,ticket_category_id INTEGER,ticket_support_role_id INTEGER,anti_spam INTEGER DEFAULT 1)")
        await conn.commit(); await conn.close()
        db=Database(path); await db.connect()
        try:
            row=await db.guild(55)
            assert "suggestion_channel_id" in row.keys()
            assert "birthday_channel_id" in row.keys()
        finally: await db.close()
    asyncio.run(run())
