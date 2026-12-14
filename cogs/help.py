import discord
from discord.ext import commands
class HelpView(discord.ui.View):
    def __init__(self,bot,owner_id):
        super().__init__(timeout=180); self.bot=bot; self.owner_id=owner_id; self.page=0
        self.pages=[
          ("Moderación","/ban · /unban · /kick · /timeout · /untimeout · /warn · /warnlist · /purge · /slowmode · /lock · /unlock"),
          ("Tickets y soporte","/ticket-config · /ticket-panel · Botones para crear, reclamar y cerrar tickets."),
          ("Comunidad y economía","/rank · /daily · /balance · /work · /pay · /richest · /shop · /buy · /inventory · /missions · /mission-claim · /achievements"),
          ("Administración","/setup · /security · /autorole · /role · /config-welcome · /config-goodbye · /config-modlogs"),
          ("Participación","/suggest · /suggestion-setup · /suggestion-status · /giveaway · /staff-note · /staff-history · /staff-panel · /mission-create · /shop-add"),
          ("Utilidades","/ping · /avatar · /userinfo · /ask · /backup-config · /backup-database · /custom add · /custom remove · /custom run · /autoresponse-add · /autoresponse-remove")
        ]
        self.refresh()
    def refresh(self):
        self.previous.disabled=self.page==0; self.next.disabled=self.page==len(self.pages)-1
    async def interaction_check(self,i):
        if i.user.id!=self.owner_id:
            await i.response.send_message("Este menú pertenece a otra persona.",ephemeral=True); return False
        return True
    @discord.ui.button(label="Anterior",style=discord.ButtonStyle.secondary)
    async def previous(self,i,b):
        self.page-=1; self.refresh()
        title,desc=self.pages[self.page]
        await i.response.edit_message(embed=discord.Embed(title=f"Pibble Bot · {title}",description=desc,color=discord.Color.blurple()),view=self)
    @discord.ui.button(label="Siguiente",style=discord.ButtonStyle.primary)
    async def next(self,i,b):
        self.page+=1; self.refresh()
        title,desc=self.pages[self.page]
        await i.response.edit_message(embed=discord.Embed(title=f"Pibble Bot · {title}",description=desc,color=discord.Color.blurple()),view=self)
class Help(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.hybrid_command(name="help",description="Abre la guía interactiva de Pibble Bot.")
    async def help(self,ctx):
        view=HelpView(self.bot,ctx.author.id); title,desc=view.pages[0]
        embed=discord.Embed(title=f"Pibble Bot · {title}",description=desc,color=discord.Color.blurple())
        if ctx.interaction: await ctx.interaction.response.send_message(embed=embed,view=view,ephemeral=True)
        else: await ctx.send(embed=embed,view=view)
async def setup(bot): await bot.add_cog(Help(bot))
