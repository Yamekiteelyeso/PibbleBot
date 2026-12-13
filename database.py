from pathlib import Path
import aiosqlite
SCHEMA="""
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS guild_config(guild_id INTEGER PRIMARY KEY,welcome_channel_id INTEGER,welcome_message TEXT,goodbye_channel_id INTEGER,goodbye_message TEXT,mod_log_channel_id INTEGER,ticket_category_id INTEGER,ticket_support_role_id INTEGER,anti_spam INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,target_id INTEGER,moderator_id INTEGER,action TEXT,reason TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY AUTOINCREMENT,guild_id INTEGER,channel_id INTEGER UNIQUE,opener_id INTEGER,claimed_by INTEGER,status TEXT DEFAULT 'open');
CREATE TABLE IF NOT EXISTS stats(guild_id INTEGER,user_id INTEGER,xp INTEGER DEFAULT 0,coins INTEGER DEFAULT 0,last_xp REAL DEFAULT 0,last_daily TEXT,PRIMARY KEY(guild_id,user_id));
"""
class Database:
    def __init__(self,path): self.path=path; self.conn=None
    async def connect(self):
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        self.conn=await aiosqlite.connect(self.path); self.conn.row_factory=aiosqlite.Row
        await self.conn.executescript(SCHEMA); await self.conn.commit()
    async def close(self):
        if self.conn: await self.conn.close()
    async def execute(self,sql,args=()):
        c=await self.conn.execute(sql,args); await self.conn.commit(); return c.lastrowid
    async def one(self,sql,args=()):
        c=await self.conn.execute(sql,args); return await c.fetchone()
    async def guild(self,gid):
        await self.execute("INSERT OR IGNORE INTO guild_config(guild_id) VALUES(?)",(gid,))
        return await self.one("SELECT * FROM guild_config WHERE guild_id=?",(gid,))
    async def set(self,gid,**values):
        allowed={"welcome_channel_id","welcome_message","goodbye_channel_id","goodbye_message","mod_log_channel_id","ticket_category_id","ticket_support_role_id","anti_spam"}
        if not values or not set(values)<=allowed: raise ValueError("Invalid config")
        await self.guild(gid)
        cols=",".join(f"{k}=?" for k in values)
        await self.execute(f"UPDATE guild_config SET {cols} WHERE guild_id=?",(*values.values(),gid))
