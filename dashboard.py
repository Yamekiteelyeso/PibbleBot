import os
import hmac
import discord
from aiohttp import web


class Dashboard:
    """Small optional token-protected read-only HTTP dashboard."""

    def __init__(self, bot):
        self.bot=bot
        self.runner=None
        self.site=None
        self.token=os.getenv("DASHBOARD_API_TOKEN","").strip()

    @web.middleware
    async def auth(self,request,handler):
        if request.path.startswith("/api/"):
            supplied=request.headers.get("Authorization","")
            expected=f"Bearer {self.token}"
            if not self.token or not hmac.compare_digest(supplied,expected):
                return web.json_response({"error":"unauthorized"},status=401)
        return await handler(request)

    async def index(self,request):
        return web.Response(text="""<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Pibble Dashboard</title>
<style>body{font:15px system-ui;background:#10131b;color:#e9edf5;margin:0;padding:28px}
main{max-width:900px;margin:auto}input,button{padding:11px;border-radius:8px;border:1px solid #384154;background:#1b2230;color:white}
button{cursor:pointer}pre{white-space:pre-wrap;background:#171d29;padding:16px;border-radius:10px}</style>
<main><h1>Pibble Community</h1><p>Panel de solo lectura. Introduce el token del dashboard configurado por el propietario.</p>
<input id="token" type="password" placeholder="DASHBOARD_API_TOKEN"><button id="load">Cargar servidores</button>
<pre id="result">Esperando autenticación.</pre></main>
<script>document.getElementById('load').onclick=async()=>{const t=document.getElementById('token').value;
const r=await fetch('/api/guilds',{headers:{Authorization:'Bearer '+t}});document.getElementById('result').textContent=r.ok?JSON.stringify(await r.json(),null,2):'Acceso denegado o error del servidor.';};</script></html>""",content_type="text/html")

    async def health(self,request):
        return web.json_response({"ok":True,"service":"pibble-dashboard"})

    async def guilds(self,request):
        data=[]
        for guild in self.bot.guilds:
            tickets=await self.bot.db.one("SELECT COUNT(*) AS n FROM tickets WHERE guild_id=? AND status='open'",(guild.id,))
            data.append({"id":guild.id,"name":guild.name,"members":guild.member_count or 0,
                         "open_tickets":tickets["n"]})
        return web.json_response({"guilds":data})

    async def overview(self,request):
        try:
            guild_id=int(request.match_info["guild_id"])
        except ValueError:
            return web.json_response({"error":"invalid_guild_id"},status=400)
        guild=self.bot.get_guild(guild_id)
        if guild is None:
            return web.json_response({"error":"guild_not_found"},status=404)
        tickets=await self.bot.db.one("SELECT COUNT(*) AS n FROM tickets WHERE guild_id=? AND status='open'",(guild_id,))
        appeals=await self.bot.db.one("SELECT COUNT(*) AS n FROM appeals WHERE guild_id=? AND status='pending'",(guild_id,))
        cases=await self.bot.db.one("SELECT COUNT(*) AS n FROM cases WHERE guild_id=?",(guild_id,))
        richest=await self.bot.db.all("SELECT user_id,coins FROM stats WHERE guild_id=? ORDER BY coins DESC LIMIT 10",(guild_id,))
        return web.json_response({
            "guild":{"id":guild.id,"name":guild.name,"members":guild.member_count or 0},
            "open_tickets":tickets["n"],"pending_appeals":appeals["n"],"total_cases":cases["n"],
            "top_economy":[{"user_id":r["user_id"],"coins":r["coins"]} for r in richest]
        })

    async def start(self):
        if os.getenv("DASHBOARD_ENABLED","0").lower() not in {"1","true","yes"}:
            return
        if not self.token:
            raise RuntimeError("DASHBOARD_ENABLED requiere DASHBOARD_API_TOKEN")
        app=web.Application(middlewares=[self.auth])
        app.router.add_get("/",self.index)
        app.router.add_get("/health",self.health)
        app.router.add_get("/api/guilds",self.guilds)
        app.router.add_get("/api/guilds/{guild_id}/overview",self.overview)
        self.runner=web.AppRunner(app)
        await self.runner.setup()
        host=os.getenv("DASHBOARD_HOST","127.0.0.1")
        port=int(os.getenv("DASHBOARD_PORT","8080"))
        self.site=web.TCPSite(self.runner,host,port)
        await self.site.start()

    async def close(self):
        if self.runner:
            await self.runner.cleanup()
            self.runner=None
