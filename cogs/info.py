import os
import json
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

BRAWL_API_KEY = os.getenv("BRAWL_API_KEY")
BASE_URL = "https://royaleapi.dev"
HEADERS = {"Authorization": f"Bearer {BRAWL_API_KEY}", "Accept": "application/json"}

class Info(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="mappe", description="Mostra le mappe attualmente attive su Brawl Stars")
    async def mappe(self, interaction: discord.Interaction):
        await interaction.response.defer()
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            async with session.get(f"{BASE_URL}/events/rotation") as resp:
                if resp.status != 200:
                    return await interaction.followup.send("⚠️ Impossibile recuperare la rotazione mappe.")
                eventi = await resp.json()

        embed = discord.Embed(title="🗺️ Eventi e Mappe Attive", color=discord.Color.teal())
        for ev in eventi[:6]:
            modo = ev.get("event", {}).get("mode", "Sconosciuto").capitalize()
            mappa = ev.get("event", {}).get("map", "Sconosciuta")
            embed.add_field(name=f"🎯 {modo}", value=f"Mappa: **{mappa}**", inline=True)
            
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="ultime_partite", description="Mostra gli ultimi 5 risultati di un giocatore")
    async def ultime_partite(self, interaction: discord.Interaction, utente: discord.Member = None):
        await interaction.response.defer()
        target = utente or interaction.user
        
        with open("database.json", "r") as f:
            db = json.load(f)
        user_info = db["utenti"].get(str(target.id))
        if not user_info:
            return await interaction.followup.send(f"❌ {target.display_name} non è registrato.")

        tag_url = user_info["tag"].replace("#", "%23")
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            async with session.get(f"{BASE_URL}/players/{tag_url}/battlelog") as resp:
                if resp.status != 200:
                    return await interaction.followup.send("⚠️ Errore nel recupero storico.")
                data = await resp.json()

        battles = data.get("items", [])[:5]
        embed = discord.Embed(title=f"📜 Ultime 5 partite di {user_info['nome']}", color=discord.Color.dark_blue())
        
        testo = ""
        for b in battles:
            modo = b.get("event", {}).get("mode", "Modalità").capitalize()
            esito = b.get("battle", {}).get("result", "Sconosciuto")
            emoji = "✅" if esito == "victory" else ("❌" if esito == "defeat" else "➖")
            testo += f"{emoji} **{modo}** — Risultato: *{esito.capitalize()}*\n"
            
        embed.description = testo or "Nessuna partita recente trovata."
        await interaction.followup.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Info(bot))
