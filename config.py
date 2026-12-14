import os
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()
@dataclass(frozen=True)
class Settings:
    token:str
    database_path:str
    log_level:str
    owner_ids:set[int]
def load_settings():
    token=os.getenv("DISCORD_TOKEN","").strip()
    if not token or token=="replace_me": raise RuntimeError("Configura DISCORD_TOKEN en .env")
    owners={int(x) for x in os.getenv("OWNER_IDS","").split(",") if x.strip().isdigit()}
    return Settings(token,os.getenv("DATABASE_PATH","data/pibble.sqlite3"),os.getenv("LOG_LEVEL","INFO"),owners)
