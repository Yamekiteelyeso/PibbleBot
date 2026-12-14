import discord
from discord import app_commands
from discord.ext import commands
from cogs.moderation import staff


class Shop(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="shop-add", description="Añade un artículo a la tienda del servidor.")
    @staff()
    async def add_item(
        self, interaction: discord.Interaction, name: str,
        price: app_commands.Range[int, 1, 100000000],
        description: str, stock: int = -1
    ):
        if not name.strip() or len(name) > 80 or len(description) > 300:
            return await interaction.response.send_message("Nombre o descripción no válidos.", ephemeral=True)
        if stock < -1:
            return await interaction.response.send_message("Stock: -1 para ilimitado o un número desde 0.", ephemeral=True)
        try:
            item_id = await self.bot.db.execute(
                "INSERT INTO shop_items(guild_id,name,description,price,stock) VALUES(?,?,?,?,?)",
                (interaction.guild_id, name.strip(), description, price, stock),
            )
        except Exception:
            return await interaction.response.send_message("Ya existe un artículo con ese nombre.", ephemeral=True)
        await interaction.response.send_message(f"Artículo creado con ID **{item_id}**.", ephemeral=True)

    @app_commands.command(name="shop-remove", description="Desactiva un artículo de la tienda.")
    @staff()
    async def remove_item(self, interaction: discord.Interaction, item_id: int):
        await self.bot.db.execute(
            "UPDATE shop_items SET active=0 WHERE id=? AND guild_id=?",
            (item_id, interaction.guild_id),
        )
        await interaction.response.send_message("Artículo desactivado si existía.", ephemeral=True)

    @app_commands.command(name="shop", description="Consulta la tienda del servidor.")
    async def shop(self, interaction: discord.Interaction):
        rows = await self.bot.db.all(
            "SELECT id,name,description,price,stock FROM shop_items WHERE guild_id=? AND active=1 ORDER BY id DESC LIMIT 20",
            (interaction.guild_id,),
        )
        embed = discord.Embed(title="Tienda Pibble", color=discord.Color.blurple())
        if not rows:
            embed.description = "La tienda todavía no tiene artículos."
        for row in rows:
            stock = "Ilimitado" if row["stock"] < 0 else str(row["stock"])
            embed.add_field(
                name=f"#{row['id']} · {row['name']} — {row['price']:,} monedas",
                value=f"{row['description']}\nStock: {stock}",
                inline=False,
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="buy", description="Compra un artículo de la tienda.")
    async def buy(self, interaction: discord.Interaction, item_id: int):
        result = await self.bot.db.purchase_item(interaction.guild_id, interaction.user.id, item_id)
        messages = {
            "ok": "Compra realizada. El artículo está en tu inventario.",
            "missing": "Ese artículo no existe o está desactivado.",
            "stock": "Ese artículo está agotado.",
            "funds": "No tienes monedas suficientes.",
        }
        await interaction.response.send_message(messages[result], ephemeral=True)

    @app_commands.command(name="inventory", description="Consulta tus artículos.")
    async def inventory(self, interaction: discord.Interaction, member: discord.Member = None):
        target = member or interaction.user
        rows = await self.bot.db.all(
            "SELECT s.name,s.description,i.quantity FROM inventory i "
            "JOIN shop_items s ON s.id=i.item_id "
            "WHERE i.guild_id=? AND i.user_id=? ORDER BY s.name LIMIT 25",
            (interaction.guild_id, target.id),
        )
        embed = discord.Embed(title=f"Inventario · {target.display_name}")
        embed.description = "\n".join(
            f"**{row['name']}** × {row['quantity']} — {row['description']}" for row in rows
        ) or "Inventario vacío."
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Shop(bot))
