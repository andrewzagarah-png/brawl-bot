import os
import json
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

BRAWL_API_KEY = os.getenv("BRAWL_API_KEY")
BASE_URL = "https://royaleapi.dev"
HEADERS = {"Authorization": f"Bearer {BRAWL_API_KEY}", "Accept": "application/json"}

class Profili(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="profilo", description="Mostra le statistiche di Brawl Stars di un utente")
    async def profilo(self, interaction: discord.Interaction, utente: discord.Member = None):
        await interaction.response.defer()
        target = utente or interaction.user
        
        with open("database.json", "r") as f:
            db = json.load(f)
            
        user_info = db["utenti"].get(str(target.id))
        if not user_info:
            return await interaction.followup.send(f"❌ {target.display_name} non ha ancora collegato il suo tag con `/collega`.")

        tag_url = user_info["tag"].replace("#", "%23")
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            async with session.get(f"{BASE_URL}/players/{tag_url}") as resp:
                if resp.status != 200:
                    return await interaction.followup.send("⚠️ Errore nel recupero dati da Supercell.")
                data = await resp.json()

        embed = discord.Embed(title=f"📊 Profilo di {data['name']} ({data['tag']})", color=discord.Color.blue())
        embed.add_field(name="🏆 Trofei Attuali", value=f"{data['trophies']:,}", inline=True)
        embed.add_field(name="🥇 Record Trofei", value=f"{data['highestTrophies']:,}", inline=True)
        embed.add_field(name="⚔️ Vittorie 3v3", value=f"{data['3vs3Victories']:,}", inline=True)
        embed.add_field(name="🔥 Record Winstreak", value=f"{user_info.get('record_streak', 0)} di fila", inline=True)
        embed.add_field(name="🛡️ Club", value=data.get("club", {}).get("name", "Nessuno"), inline=True)
        
        await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Profili(bot))
