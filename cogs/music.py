import os
import logging
import discord
import wavelink
from discord import app_commands
from discord.ext import commands

log=logging.getLogger("pibble.music")


class Music(commands.Cog):
    def __init__(self,bot):
        self.bot=bot
        self.node_ready=False

    async def cog_load(self):
        uri=os.getenv("LAVALINK_URI","").strip()
        password=os.getenv("LAVALINK_PASSWORD","").strip()
        if not uri or not password:
            log.info("Music disabled: configure LAVALINK_URI and LAVALINK_PASSWORD.")
            return
        try:
            node=wavelink.Node(uri=uri,password=password,identifier="Pibble")
            await wavelink.Pool.connect(nodes=[node],client=self.bot)
            self.node_ready=True
        except Exception:
            log.exception("Could not connect to Lavalink; music commands remain unavailable.")

    async def get_player(self,interaction,connect=False):
        if not self.node_ready:
            await interaction.response.send_message(
                "La música requiere un servidor Lavalink. Configura LAVALINK_URI y LAVALINK_PASSWORD.",
                ephemeral=True)
            return None
        member=interaction.user
        if not isinstance(member,discord.Member) or not member.voice or not member.voice.channel:
            await interaction.response.send_message("Primero entra a un canal de voz.",ephemeral=True)
            return None
        player=interaction.guild.voice_client
        if player and player.channel != member.voice.channel:
            await interaction.response.send_message("Debes estar en el mismo canal de voz que el bot.",ephemeral=True)
            return None
        if player is None and connect:
            try:
                player=await member.voice.channel.connect(cls=wavelink.Player)
            except (discord.HTTPException,wavelink.LavalinkException):
                await interaction.response.send_message("No se pudo conectar al canal de voz.",ephemeral=True)
                return None
        if player is None:
            await interaction.response.send_message("No hay reproducción activa.",ephemeral=True)
            return None
        return player

    @app_commands.command(name="play",description="Reproduce o añade una canción a la cola.")
    async def play(self,interaction:discord.Interaction,query:str):
        if not query.strip() or len(query)>300:
            return await interaction.response.send_message("Indica una búsqueda o URL válida.",ephemeral=True)
        player=await self.get_player(interaction,connect=True)
        if player is None:
            return
        await interaction.response.defer(ephemeral=True)
        try:
            results=await wavelink.Playable.search(query)
            if not results:
                return await interaction.followup.send("No se encontraron resultados.",ephemeral=True)
            tracks=list(results.tracks) if isinstance(results,wavelink.Playlist) else list(results)
            if not tracks:
                return await interaction.followup.send("La búsqueda no devolvió pistas.",ephemeral=True)
            for track in tracks[:50]:
                await player.queue.put_wait(track)
            if not player.playing:
                await player.play(player.queue.get())
            await interaction.followup.send(
                f"Añadido: **{tracks[0].title}**" + (f" y {len(tracks)-1} pistas más." if len(tracks)>1 else "."),
                ephemeral=True)
        except (wavelink.LavalinkException,discord.HTTPException):
            await interaction.followup.send("El servidor de música no pudo procesar esa pista.",ephemeral=True)

    @commands.Cog.listener()
    async def on_wavelink_track_end(self,payload):
        player=payload.player
        if player and not player.queue.is_empty and not player.playing:
            try:
                await player.play(player.queue.get())
            except (wavelink.LavalinkException,discord.HTTPException):
                log.exception("Failed to start next queued track.")

    @app_commands.command(name="skip",description="Salta la canción actual.")
    async def skip(self,interaction:discord.Interaction):
        player=await self.get_player(interaction)
        if player is None: return
        await player.skip()
        await interaction.response.send_message("Canción saltada.",ephemeral=True)

    @app_commands.command(name="pause",description="Pausa la reproducción.")
    async def pause(self,interaction:discord.Interaction):
        player=await self.get_player(interaction)
        if player is None: return
        await player.pause(True)
        await interaction.response.send_message("Reproducción pausada.",ephemeral=True)

    @app_commands.command(name="resume",description="Reanuda la reproducción.")
    async def resume(self,interaction:discord.Interaction):
        player=await self.get_player(interaction)
        if player is None: return
        await player.pause(False)
        await interaction.response.send_message("Reproducción reanudada.",ephemeral=True)

    @app_commands.command(name="stop",description="Detiene la música y vacía la cola.")
    async def stop(self,interaction:discord.Interaction):
        player=await self.get_player(interaction)
        if player is None: return
        player.queue.clear()
        await player.stop()
        await interaction.response.send_message("Reproducción detenida y cola vaciada.",ephemeral=True)

    @app_commands.command(name="queue",description="Muestra la cola de reproducción.")
    async def queue(self,interaction:discord.Interaction):
        player=await self.get_player(interaction)
        if player is None: return
        tracks=list(player.queue)[:15]
        description="\n".join(f"**{n}.** {track.title}" for n,track in enumerate(tracks,1))
        if player.current:
            description=f"**Ahora:** {player.current.title}\n\n"+(description or "Cola vacía.")
        else:
            description=description or "Cola vacía."
        await interaction.response.send_message(
            embed=discord.Embed(title="Pibble Music",description=description[:4000]),
            ephemeral=True)

    @app_commands.command(name="leave",description="Desconecta el bot del canal de voz.")
    async def leave(self,interaction:discord.Interaction):
        player=await self.get_player(interaction)
        if player is None: return
        await player.disconnect()
        await interaction.response.send_message("Desconectado del canal de voz.",ephemeral=True)


async def setup(bot):
    await bot.add_cog(Music(bot))
