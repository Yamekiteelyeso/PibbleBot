from pathlib import Path
import asyncio
import aiosqlite

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS guild_config(
 guild_id INTEGER PRIMARY KEY, welcome_channel_id INTEGER, welcome_message TEXT,
 goodbye_channel_id INTEGER, goodbye_message TEXT, mod_log_channel_id INTEGER,
 ticket_category_id INTEGER, ticket_support_role_id INTEGER, anti_spam INTEGER DEFAULT 1,
 suggestion_channel_id INTEGER, suggestion_review_channel_id INTEGER, giveaway_channel_id INTEGER,
 autorole_id INTEGER, birthday_channel_id INTEGER, birthday_role_id INTEGER, staff_role_id INTEGER,
 log_messages INTEGER DEFAULT 0, log_members INTEGER DEFAULT 0, log_server INTEGER DEFAULT 0,
 anti_nuke_enabled INTEGER DEFAULT 0, anti_nuke_threshold INTEGER DEFAULT 4, anti_nuke_window INTEGER DEFAULT 10,
 anti_nuke_auto_timeout INTEGER DEFAULT 0, anti_nuke_timeout_minutes INTEGER DEFAULT 10
);
CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,target_id INTEGER,moderator_id INTEGER,action TEXT,reason TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,channel_id INTEGER UNIQUE,opener_id INTEGER,claimed_by INTEGER,status TEXT DEFAULT 'open');
CREATE TABLE IF NOT EXISTS stats(guild_id INTEGER,user_id INTEGER,xp INTEGER DEFAULT 0,coins INTEGER DEFAULT 0,last_xp REAL DEFAULT 0,last_daily TEXT,PRIMARY KEY(guild_id,user_id));
CREATE TABLE IF NOT EXISTS suggestions(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,user_id INTEGER,message_id INTEGER,content TEXT,status TEXT DEFAULT 'pending',created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS giveaways(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,channel_id INTEGER,message_id INTEGER,prize TEXT,winners INTEGER,ends_at REAL,ended INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS giveaway_entries(giveaway_id INTEGER,user_id INTEGER,PRIMARY KEY(giveaway_id,user_id));
CREATE TABLE IF NOT EXISTS birthdays(guild_id INTEGER,user_id INTEGER,month INTEGER,day INTEGER,PRIMARY KEY(guild_id,user_id));
CREATE TABLE IF NOT EXISTS invite_joins(guild_id INTEGER,inviter_id INTEGER,joined_id INTEGER,invite_code TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(guild_id,joined_id));
CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,channel_id INTEGER,due_at REAL,text TEXT,sent INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS staff_notes(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,user_id INTEGER,author_id INTEGER,note TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,user_id INTEGER,amount INTEGER,kind TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS custom_commands(guild_id INTEGER,name TEXT,response TEXT,PRIMARY KEY(guild_id,name));
CREATE TABLE IF NOT EXISTS automations(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,keyword TEXT,response TEXT,enabled INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS audit_events(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,actor_id INTEGER,action TEXT,target TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS timed_bans(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,user_id INTEGER,expires_at REAL,reason TEXT,active INTEGER DEFAULT 1);
CREATE INDEX IF NOT EXISTS idx_timed_bans_due ON timed_bans(active,expires_at);
CREATE TABLE IF NOT EXISTS appeals(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,case_id INTEGER UNIQUE,user_id INTEGER,reason TEXT,status TEXT DEFAULT 'pending',reviewer_id INTEGER,review_note TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS shop_items(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,name TEXT,description TEXT,price INTEGER,stock INTEGER DEFAULT -1,active INTEGER DEFAULT 1,UNIQUE(guild_id,name));
CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,user_id INTEGER,item_id INTEGER,quantity INTEGER DEFAULT 1,UNIQUE(guild_id,user_id,item_id));
CREATE TABLE IF NOT EXISTS achievements(id INTEGER PRIMARY KEY AUTOINCREMENT,code TEXT UNIQUE,name TEXT,description TEXT,metric TEXT,threshold INTEGER,reward INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS user_achievements(guild_id INTEGER,user_id INTEGER,achievement_id INTEGER,unlocked_at TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(guild_id,user_id,achievement_id));
CREATE TABLE IF NOT EXISTS missions(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,code TEXT,name TEXT,description TEXT,metric TEXT,target INTEGER,reward INTEGER,period TEXT,period_key TEXT,active INTEGER DEFAULT 1,UNIQUE(guild_id,code,period_key));
CREATE TABLE IF NOT EXISTS mission_progress(guild_id INTEGER,user_id INTEGER,mission_id INTEGER,progress INTEGER DEFAULT 0,claimed INTEGER DEFAULT 0,PRIMARY KEY(guild_id,user_id,mission_id));
"""

class Database:
    def __init__(self,path):
        self.path=path
        self.conn=None
        self.lock=asyncio.Lock()

    async def connect(self):
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        self.conn=await aiosqlite.connect(self.path)
        self.conn.row_factory=aiosqlite.Row
        await self.conn.executescript(SCHEMA)
        existing={r["name"] for r in await (await self.conn.execute("PRAGMA table_info(guild_config)")).fetchall()}
        additions={
            "suggestion_channel_id":"INTEGER","suggestion_review_channel_id":"INTEGER",
            "giveaway_channel_id":"INTEGER","autorole_id":"INTEGER","birthday_channel_id":"INTEGER",
            "birthday_role_id":"INTEGER","staff_role_id":"INTEGER","log_messages":"INTEGER DEFAULT 0",
            "log_members":"INTEGER DEFAULT 0","log_server":"INTEGER DEFAULT 0",
            "anti_nuke_enabled":"INTEGER DEFAULT 0","anti_nuke_threshold":"INTEGER DEFAULT 4",
            "anti_nuke_window":"INTEGER DEFAULT 10","anti_nuke_auto_timeout":"INTEGER DEFAULT 0",
            "anti_nuke_timeout_minutes":"INTEGER DEFAULT 10"
        }
        for name,kind in additions.items():
            if name not in existing:
                await self.conn.execute(f"ALTER TABLE guild_config ADD COLUMN {name} {kind}")
        await self.conn.commit()

    async def close(self):
        if self.conn:
            await self.conn.close()

    async def execute(self,sql,args=()):
        async with self.lock:
            cur=await self.conn.execute(sql,args)
            await self.conn.commit()
            return cur.lastrowid

    async def one(self,sql,args=()):
        async with self.lock:
            cur=await self.conn.execute(sql,args)
            return await cur.fetchone()

    async def all(self,sql,args=()):
        async with self.lock:
            cur=await self.conn.execute(sql,args)
            return await cur.fetchall()

    async def guild(self,gid):
        await self.execute("INSERT OR IGNORE INTO guild_config(guild_id) VALUES(?)",(gid,))
        return await self.one("SELECT * FROM guild_config WHERE guild_id=?",(gid,))

    async def set(self,gid,**values):
        allowed={
            "welcome_channel_id","welcome_message","goodbye_channel_id","goodbye_message",
            "mod_log_channel_id","ticket_category_id","ticket_support_role_id","anti_spam",
            "suggestion_channel_id","suggestion_review_channel_id","giveaway_channel_id",
            "autorole_id","birthday_channel_id","birthday_role_id","staff_role_id",
            "log_messages","log_members","log_server","anti_nuke_enabled",
            "anti_nuke_threshold","anti_nuke_window","anti_nuke_auto_timeout","anti_nuke_timeout_minutes"
        }
        if not values or not set(values)<=allowed:
            raise ValueError("Invalid config")
        await self.guild(gid)
        cols=",".join(f"{k}=?" for k in values)
        await self.execute(f"UPDATE guild_config SET {cols} WHERE guild_id=?",
                           (*values.values(),gid))

    async def transfer(self,guild_id,sender_id,receiver_id,amount):
        async with self.lock:
            await self.conn.execute("BEGIN IMMEDIATE")
            try:
                cur=await self.conn.execute(
                    "UPDATE stats SET coins=coins-? WHERE guild_id=? AND user_id=? AND coins>=?",
                    (amount,guild_id,sender_id,amount))
                if cur.rowcount!=1:
                    await self.conn.rollback()
                    return False
                await self.conn.execute(
                    "INSERT INTO stats(guild_id,user_id,coins) VALUES(?,?,?) "
                    "ON CONFLICT(guild_id,user_id) DO UPDATE SET coins=coins+excluded.coins",
                    (guild_id,receiver_id,amount))
                await self.conn.execute(
                    "INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'transfer_sent')",
                    (guild_id,sender_id,-amount))
                await self.conn.execute(
                    "INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'transfer_received')",
                    (guild_id,receiver_id,amount))
                await self.conn.commit()
                return True
            except Exception:
                await self.conn.rollback()
                raise

    async def claim_daily(self,guild_id,user_id,today,amount):
        async with self.lock:
            await self.conn.execute("BEGIN IMMEDIATE")
            try:
                await self.conn.execute(
                    "INSERT OR IGNORE INTO stats(guild_id,user_id) VALUES(?,?)",
                    (guild_id,user_id))
                cur=await self.conn.execute(
                    "UPDATE stats SET coins=coins+?,last_daily=? "
                    "WHERE guild_id=? AND user_id=? AND (last_daily IS NULL OR last_daily<>?)",
                    (amount,today,guild_id,user_id,today))
                if cur.rowcount!=1:
                    await self.conn.rollback()
                    return False
                await self.conn.execute(
                    "INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'daily')",
                    (guild_id,user_id,amount))
                await self.conn.commit()
                return True
            except Exception:
                await self.conn.rollback()
                raise

    async def purchase_item(self,guild_id,user_id,item_id):
        async with self.lock:
            await self.conn.execute("BEGIN IMMEDIATE")
            try:
                item=await (await self.conn.execute(
                    "SELECT * FROM shop_items WHERE id=? AND guild_id=? AND active=1",
                    (item_id,guild_id))).fetchone()
                if not item:
                    await self.conn.rollback()
                    return "missing"
                if item["stock"]==0:
                    await self.conn.rollback()
                    return "stock"
                await self.conn.execute(
                    "INSERT OR IGNORE INTO stats(guild_id,user_id) VALUES(?,?)",
                    (guild_id,user_id))
                cur=await self.conn.execute(
                    "UPDATE stats SET coins=coins-? WHERE guild_id=? AND user_id=? AND coins>=?",
                    (item["price"],guild_id,user_id,item["price"]))
                if cur.rowcount!=1:
                    await self.conn.rollback()
                    return "funds"
                await self.conn.execute(
                    "INSERT INTO inventory(guild_id,user_id,item_id,quantity) VALUES(?,?,?,1) "
                    "ON CONFLICT(guild_id,user_id,item_id) DO UPDATE SET quantity=quantity+1",
                    (guild_id,user_id,item_id))
                if item["stock"]>0:
                    await self.conn.execute(
                        "UPDATE shop_items SET stock=stock-1 WHERE id=? AND stock>0",
                        (item_id,))
                await self.conn.execute(
                    "INSERT INTO transactions(guild_id,user_id,amount,kind) VALUES(?,?,?,'shop_purchase')",
                    (guild_id,user_id,-item["price"]))
                await self.conn.commit()
                return "ok"
            except Exception:
                await self.conn.rollback()
                raise
