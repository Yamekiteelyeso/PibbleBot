import discord
from discord import app_commands
from discord.ext import commands
class Polls(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="poll",description="Crea una encuesta de hasta cinco opciones.")
    async def poll(self,i:discord.Interaction,question:str,option1:str,option2:str,option3:str|None=None,option4:str|None=None,option5:str|None=None):
        opts=[x for x in [option1,option2,option3,option4,option5] if x]
        if any(len(x)>80 for x in opts) or len(question)>220: return await i.response.send_message("Pregunta u opción demasiado larga.",ephemeral=True)
        nums=["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣"]
        e=discord.Embed(title="Encuesta",description="**"+question+"**\n\n"+"\n".join(f"{nums[n]} {v}" for n,v in enumerate(opts)),color=discord.Color.blurple())
        e.set_footer(text=f"Encuesta de {i.user}")
        await i.response.send_message(embed=e)
        msg=await i.original_response()
        for emoji in nums[:len(opts)]: await msg.add_reaction(emoji)
async def setup(bot): await bot.add_cog(Polls(bot))
