import os
import json
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
BRAWL_API_KEY = os.getenv("BRAWL_API_KEY")
BASE_URL = "https://royaleapi.dev"

HEADERS = {
    "Authorization": f"Bearer {BRAWL_API_KEY}",
    "Accept": "application/json"
}

DB_FILE = "database.json"

def load_db():
    with open(DB_FILE, "r") as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)

class BrawlBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.voice_states = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                await self.load_extension(f"cogs.{filename[:-3]}")
        
        self.aggiorna_dati.start()
        await self.tree.sync()

    # Controlla ogni 15 minuti lo storico partite e i trofei dei membri registrati
    @tasks.loop(minutes=15)
    async def aggiorna_dati(self):
        db = load_db()
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            for discord_id, info in db["utenti"].items():
                tag = info["tag"].replace("#", "%23")
                
                # 1. Aggiorna trofei
                async with session.get(f"{BASE_URL}/players/{tag}") as resp_p:
                    if resp_p.status == 200:
                        pdata = await resp_p.json()
                        info["trofei"] = pdata.get("trophies", 0)
                        info["nome"] = pdata.get("name", info["nome"])

                # 2. Calcola vittorie consecutive (Winstreak)
                async with session.get(f"{BASE_URL}/players/{tag}/battlelog") as resp_b:
                    if resp_b.status != 200:
                        continue
                    data = await resp_b.json()
                    battles = data.get("items", [])
                    
                    streak_attuale = 0
                    for battle in battles:
                        esito = battle.get("battle", {}).get("result")
                        if esito == "victory":
                            streak_attuale += 1
                        elif esito == "defeat":
                            break
                    
                    info["streak_attuale"] = streak_attuale
                    if streak_attuale > info.get("record_streak", 0):
                        info["record_streak"] = streak_attuale
        save_db(db)

bot = BrawlBot()

@bot.tree.command(name="collega", description="Collega il tuo tag di Brawl Stars al server")
@app_commands.describe(tag="Il tuo tag giocatore (es. #2PP)")
async def collega(interaction: discord.Interaction, tag: str):
    await interaction.response.defer()
    tag_pulito = tag.upper().strip()
    if not tag_pulito.startswith("#"):
        tag_pulito = f"#{tag_pulito}"
    
    tag_url = tag_pulito.replace("#", "%23")
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        async with session.get(f"{BASE_URL}/players/{tag_url}") as resp:
            if resp.status != 200:
                return await interaction.followup.send("❌ Tag non trovato! Controlla di averlo scritto bene.")
            player_data = await resp.json()

    db = load_db()
    db["utenti"][str(interaction.user.id)] = {
        "tag": tag_pulito,
        "nome": player_data["name"],
        "trofei": player_data.get("trophies", 0),
        "streak_attuale": 0,
        "record_streak": 0
    }
    save_db(db)
    await interaction.followup.send(f"✅ Profilo **{player_data['name']}** (`{tag_pulito}`) collegato con successo!")

@bot.tree.command(name="winstreak", description="Mostra la classifica delle vittorie consecutive del server")
async def winstreak(interaction: discord.Interaction):
    db = load_db()
    utenti = db.get("utenti", {})
    if not utenti:
        return await interaction.response.send_message("Nessun giocatore collegato. Usa `/collega`!")

    classifica = sorted(utenti.values(), key=lambda x: x.get("record_streak", 0), reverse=True)
    
    embed = discord.Embed(title="🔥 Classifica Vittorie Consecutive (Winstreak)", color=discord.Color.orange())
    descrizione = ""
    for i, u in enumerate(classifica[:10], start=1):
        descrizione += f"**{i}. {u['nome']}** — Record: **{u.get('record_streak', 0)}** vittorie *(Attuale: {u.get('streak_attuale', 0)})*\n"
    
    embed.description = descrizione
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="classifica_trofei", description="Mostra la classifica trofei tra i membri del server")
async def classifica_trofei(interaction: discord.Interaction):
    db = load_db()
    utenti = db.get("utenti", {})
    if not utenti:
        return await interaction.response.send_message("Nessun giocatore collegato. Usa `/collega`!")

    classifica = sorted(utenti.values(), key=lambda x: x.get("trofei", 0), reverse=True)
    
    embed = discord.Embed(title="🏆 Classifica Trofei del Server", color=discord.Color.gold())
    descrizione = ""
    for i, u in enumerate(classifica[:10], start=1):
        descrizione += f"**{i}. {u['nome']}** — **{u.get('trofei', 0):,}** 🏆\n"
    
    embed.description = descrizione
    await interaction.response.send_message(embed=embed)

bot.run(DISCORD_TOKEN)
