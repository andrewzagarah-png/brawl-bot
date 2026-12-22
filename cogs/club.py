import os
import json
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

BRAWL_API_KEY = os.getenv("BRAWL_API_KEY")
BASE_URL = "https://royaleapi.dev"
HEADERS = {"Authorization": f"Bearer {BRAWL_API_KEY}", "Accept": "application/json"}

class Club(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="imposta_club", description="[Admin] Imposta il tag del club ufficiale del server")
    @app_commands.checks.has_permissions(administrator=True)
    async def imposta_club(self, interaction: discord.Interaction, tag_club: str):
        tag_pulito = tag_club.upper().strip()
        if not tag_pulito.startswith("#"):
            tag_pulito = f"#{tag_pulito}"
            
        with open("database.json", "r") as f:
            db = json.load(f)
        db["club_tag"] = tag_pulito
        with open("database.json", "w") as f:
            json.dump(db, f, indent=4)
            
        await interaction.response.send_message(f"✅ Tag del club impostato su `{tag_pulito}`!")

    @app_commands.command(name="club", description="Mostra le informazioni e i membri del club")
    async def club(self, interaction: discord.Interaction):
        await interaction.response.defer()
        with open("database.json", "r") as f:
            db = json.load(f)
        
        tag_club = db.get("club_tag")
        if not tag_club:
            return await interaction.followup.send("⚠️ Nessun club impostato. Un admin deve usare `/imposta_club`.")

        tag_url = tag_club.replace("#", "%23")
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            async with session.get(f"{BASE_URL}/clubs/{tag_url}") as resp:
                if resp.status != 200:
                    return await interaction.followup.send("❌ Errore nel recupero dati del club.")
                data = await resp.json()

        embed = discord.Embed(title=f"🛡️ {data['name']} ({data['tag']})", description=data.get("description", ""), color=discord.Color.green())
        embed.add_field(name="🏆 Trofei Totali", value=f"{data['trophies']:,}", inline=True)
        embed.add_field(name="👥 Membri", value=f"{len(data['members'])}/30", inline=True)
        embed.add_field(name="🚪 Trofei Richiesti", value=f"{data['requiredTrophies']:,}", inline=True)
        
        top_membri = "\n".join([f"**{m['name']}** ({m['role']}) - {m['trophies']:,} 🏆" for m in data['members'][:10]])
        embed.add_field(name="🔝 Top 10 Membri", value=top_membri, inline=False)
        
        await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Club(bot))
