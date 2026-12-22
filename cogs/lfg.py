import discord
from discord import app_commands
from discord.ext import commands

class LFG(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.stanze_temporanee = set()

    @app_commands.command(name="cerca_team", description="Pubblica un annuncio per cercare compagni di squadra")
    @app_commands.describe(modalita="Es. Ranked, Footbrawl, Sopravvivenza", posti="Quanti giocatori cerchi (1 o 2)")
    async def cerca_team(self, interaction: discord.Interaction, modalita: str, posti: int):
        embed = discord.Embed(
            title="🎮 Ricerca Compagni di Squadra!",
            description=f"{interaction.user.mention} sta cercando **{posti}** giocatori per **{modalita}**!",
            color=discord.Color.purple()
        )
        embed.set_footer(text="Rispondi o entra in vocale per unirti!")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="crea_vocale", description="Crea una stanza vocale temporanea per il tuo team")
    @app_commands.describe(limite="Numero massimo di giocatori (2 o 3)")
    async def crea_vocale(self, interaction: discord.Interaction, limite: int = 3):
        if limite < 2 or limite > 3:
            return await interaction.response.send_message("⚠️ Puoi creare stanze solo da 2 o 3 giocatori.", ephemeral=True)
        
        categoria = interaction.channel.category
        canale = await interaction.guild.create_voice_channel(
            name=f"🔊 Team di {interaction.user.display_name}",
            user_limit=limite,
            category=categoria
        )
        self.stanze_temporanee.add(canale.id)
        await interaction.response.send_message(f"✅ Stanza creata: {canale.mention}! Si eliminerà da sola quando uscirete tutti.")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if before.channel and before.channel.id in self.stanze_temporanee:
            if len(before.channel.members) == 0:
                self.stanze_temporanee.remove(before.channel.id)
                await before.channel.delete()

async def setup(bot):
    await bot.add_cog(LFG(bot))
