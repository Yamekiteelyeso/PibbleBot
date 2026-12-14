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
            assert first["anti_nuke_auto_timeout"]==0
            await db.set(100,welcome_channel_id=1234,welcome_message="Hola {user}")
            await db.set(100,anti_nuke_enabled=1,anti_nuke_auto_timeout=1,anti_nuke_timeout_minutes=15)
            row=await db.guild(100)
            assert row["welcome_channel_id"]==1234
            assert row["anti_nuke_auto_timeout"]==1
            assert row["anti_nuke_timeout_minutes"]==15
            assert (await db.guild(200))["welcome_channel_id"] is None
            assert (await db.guild(200))["anti_nuke_auto_timeout"]==0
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
            assert row["anti_nuke_auto_timeout"]==0
            assert row["anti_nuke_timeout_minutes"]==10
        finally: await db.close()
    asyncio.run(run())

def test_daily_claim_is_atomic_and_cannot_be_repeated(tmp_path):
    async def run():
        db=Database(str(tmp_path/"daily.sqlite3")); await db.connect()
        try:
            assert await db.claim_daily(1,10,"2026-12-13",100)
            assert not await db.claim_daily(1,10,"2026-12-13",100)
            row=await db.one("SELECT coins,last_daily FROM stats WHERE guild_id=1 AND user_id=10")
            assert row["coins"]==100
            assert row["last_daily"]=="2026-12-13"
        finally:
            await db.close()
    asyncio.run(run())

def test_marketplace_purchase_updates_balance_stock_and_inventory(tmp_path):
    async def run():
        db=Database(str(tmp_path/"shop.sqlite3")); await db.connect()
        try:
            await db.execute("INSERT INTO stats(guild_id,user_id,coins) VALUES(1,10,500)")
            item=await db.execute(
                "INSERT INTO shop_items(guild_id,name,description,price,stock) VALUES(1,'VIP','Rol VIP',200,1)"
            )
            assert await db.purchase_item(1,10,item)=="ok"
            assert await db.purchase_item(1,10,item)=="stock"
            balance=await db.one("SELECT coins FROM stats WHERE guild_id=1 AND user_id=10")
            inventory=await db.one("SELECT quantity FROM inventory WHERE guild_id=1 AND user_id=10 AND item_id=?",(item,))
            stock=await db.one("SELECT stock FROM shop_items WHERE id=?",(item,))
            assert balance["coins"]==300
            assert inventory["quantity"]==1
            assert stock["stock"]==0
        finally:
            await db.close()
    asyncio.run(run())
