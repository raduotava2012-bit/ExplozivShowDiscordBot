import discord
from discord import app_commands
from discord.ext import commands
import datetime
import os
from typing import Optional

# -----------------------------------------------------------
# PAS IMPORTANT: RULAREA SE VA FACE CITIND TOKEN-UL DIN MEDIU!
# -----------------------------------------------------------
# Inlocuieste "PLACEHOLDER_TOKEN" cu token-ul tau NOU, RESETAT, 
# doar daca rulezi direct pe PC si nu vrei sa folosesti variabile de mediu.
# Daca folosesti Koyeb/Replit/VPS (recomandat), lasa os.environ['DISCORD_TOKEN']
# si seteaza token-ul in platforma respectiva (Secrets/Environment Variables).

TOKEN = os.environ.get('DISCORD_TOKEN') # Incercam sa citim din variabilele de mediu
if not TOKEN:
    print("❌ EROARE: Variabila de mediu DISCORD_TOKEN nu a fost setata.")
    print("Te rog sa rulezi: export DISCORD_TOKEN='TOKENUL_TAU_RESETAT'")
    # Nu putem continua fara token
    # Înlocuieste PLACEHOLDER_TOKEN DOAR daca NU folosesti hosting extern
    # TOKEN = "PLACEHOLDER_TOKEN" 

# -----------------------------------------------------------

# 1. Definirea INTENTS-urilor necesare
# ATENTIE: Activeaza-le si in Discord Developer Portal!
intents = discord.Intents.default()
intents.members = True # Obligatoriu pentru moderare si invitatii
intents.guilds = True  # Obligatoriu pentru a citi invitatiile

bot = commands.Bot(command_prefix="/", intents=intents)

# Cache simplu pentru invitatii. 
# ATENTIE: Datele se pierd la fiecare repornire fara o baza de date.
invites_cache = {}

# Functie utilitara pentru a incarca invitatiile
async def load_invites(guild):
    global invites_cache
    try:
        invites = await guild.invites()
        for invite in invites:
            invites_cache[invite.code] = invite.uses
    except discord.Forbidden:
        print(f"Eroare: Botul nu are permisiunea 'Manage Guild' pe serverul {guild.name}!")

@bot.event
async def on_ready():
    print(f'🤖 Botul {bot.user} s-a conectat cu succes!')
    await bot.change_presence(activity=discord.Game(name="Exploziv Show | /help"))
    
    # Sincronizarea comenzilor Slash (necesara la fiecare pornire/modificare)
    try:
        synced = await bot.tree.sync()
        print(f"S-au sincronizat {len(synced)} comenzi Slash.")
    except Exception as e:
        print(f"Eroare la sincronizarea comenzilor: {e}")

    # Incarcarea invitatiilor la pornire
    for guild in bot.guilds:
        await load_invites(guild)
    print("Cache-ul de invitatii a fost incarcat.")


# --- on_member_join (Logica pentru actualizare cache) ---
@bot.event
async def on_member_join(member):
    # Logica de actualizare a invitatiilor (vezi explicatia in codul original)
    guild = member.guild
    try:
        new_invites = await guild.invites()
        
        # Gasim invitatul nou si actualizam cache-ul
        for invite in new_invites:
            if invite.code in invites_cache and invite.uses > invites_cache[invite.code]:
                # Actualizam cache-ul si iesim
                invites_cache[invite.code] = invite.uses
                return
    except discord.Forbidden:
        print(f"Nu am putut urmari invitatiile pentru {guild.name}.")
        
    # ATENTIE: Fara baza de date, aceasta logica este fragila.


# ----------------------------------------------------------------------
#                         COMENZI UTILIZATOR
# ----------------------------------------------------------------------

# --- COMANDA: /invites ---
@bot.tree.command(name="invites", description="Arata cate invitatii are un utilizator.")
@app_commands.describe(member="Membru caruia vrei sa-i verifici invitatiile. Lasa gol pentru tine.")
async def invites_command(interaction: discord.Interaction, member: Optional[discord.Member] = None):
    target = member or interaction.user
    
    try:
        all_invites = await interaction.guild.invites()
    except discord.Forbidden:
        await interaction.response.send_message("❌ Nu am permisiunea de a citi invitațiile serverului (`Manage Guild`).", ephemeral=True)
        return
        
    user_invites_count = 0
    
    for invite in all_invites:
        if invite.inviter == target:
            # Atentie: Aceasta metoda numara doar link-urile active, nu si membrii plecati.
            user_invites_count += invite.uses 
    
    await interaction.response.send_message(
        f"👑 **{target.display_name}** a invitat **{user_invites_count}** oameni pe server!"
    )


# --- COMANDA: /invites_leaderboard ---
@bot.tree.command(name="invites_leaderboard", description="Arata clasamentul invitatilor de pe server.")
async def invites_leaderboard_command(interaction: discord.Interaction):
    try:
        all_invites = await interaction.guild.invites()
    except discord.Forbidden:
        await interaction.response.send_message("❌ Nu am permisiunea de a citi invitațiile serverului (`Manage Guild`).", ephemeral=True)
        return

    inviter_counts = {}
    for invite in all_invites:
        if invite.uses > 0 and invite.inviter:
            inviter_id = invite.inviter.id
            inviter_counts[inviter_id] = inviter_counts.get(inviter_id, 0) + invite.uses

    if not inviter_counts:
        await interaction.response.send_message("Momentan nu există invitați înregistrați.", ephemeral=True)
        return

    leaderboard = sorted(inviter_counts.items(), key=lambda item: item[1], reverse=True)
    leaderboard_text = ""
    
    for index, (user_id, count) in enumerate(leaderboard[:10]):
        member = interaction.guild.get_member(user_id)
        if member:
            username = member.display_name
            trophy = "🥇" if index == 0 else "🥈" if index == 1 else "🥉" if index == 2 else "🔹"
            leaderboard_text += f"{trophy} **#{index + 1}** {username}: **{count}** invitatii\n"
        
    embed = discord.Embed(
        title="🏆 Clasament Invitații Exploziv Show 🏆",
        description=leaderboard_text,
        color=discord.Color.gold()
    )
    
    await interaction.response.send_message(embed=embed)


# --- COMANDA: /server_stats ---
@bot.tree.command(name="server_stats", description="Arata statistici despre server.")
async def server_stats_command(interaction: discord.Interaction):
    guild = interaction.guild
    
    member_count = guild.member_count
    text_channels = len(guild.text_channels)
    voice_channels = len(guild.voice_channels)
    role_count = len(guild.roles)
    created_at = discord.utils.format_dt(guild.created_at, style='F')
    
    embed = discord.Embed(
        title=f"📊 Statistici Server {guild.name}",
        color=discord.Color.blue()
    )
    
    embed.add_field(name="👥 Membri", value=f"Total: **{member_count}**", inline=True)
    embed.add_field(name="📅 Creat pe", value=created_at, inline=True)
    embed.add_field(name="💻 Canale", value=f"Text: **{text_channels}**, Voce: **{voice_channels}**", inline=True)
    embed.add_field(name="🛡️ Roluri", value=f"**{role_count}**", inline=True)

    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
        
    await interaction.response.send_message(embed=embed)


# ----------------------------------------------------------------------
#                           COMENZI MODERARE
# ----------------------------------------------------------------------

# --- COMANDA DE MODERARE: /ban ---
@bot.tree.command(name="ban", description="Baneaza un utilizator de pe server.")
@app_commands.checks.has_permissions(ban_members=True)
@app_commands.describe(
    member="Utilizatorul pe care vrei sa-l banezi.",
    # Timpul e ignorat pentru simplitate (ban-ul Discord e permanent)
    time="Durata in secunde (optional). Lasa gol pentru ban permanent.",
    reason="Motivul ban-ului (optional)."
)
async def ban_command(interaction: discord.Interaction, member: discord.Member, time: Optional[int] = None, reason: Optional[str] = "Fără motiv specificat"):
    
    if member == interaction.user:
        await interaction.response.send_message("❌ Nu te poți bana singur!", ephemeral=True)
        return
        
    if time is not None and time > 0:
        # Avertisment ca ban-ul va fi permanent oricum
        reason += f" (Cerut temporar: {time}s, dar aplicat permanent)"

    try:
        await member.ban(reason=reason)
        await interaction.response.send_message(
            f"🚫 Utilizatorul **{member.display_name}** a fost **banat**.\nMotiv: *{reason}*", 
            ephemeral=False
        )
    except discord.Forbidden:
        await interaction.response.send_message("❌ Nu am permisiunile necesare (rol mai jos decât cel al utilizatorului sau permisiuni lipsă).", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ A apărut o eroare: {e}", ephemeral=True)

# Tratarea erorii de permisiuni pentru /ban
@ban_command.error
async def ban_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "🛑 Nu ai permisiunea necesară (`Ban Members`) pentru a folosi această comandă.", 
            ephemeral=True
        )
    else:
        await interaction.response.send_message(f"A apărut o eroare: {error}", ephemeral=True)


# --- COMANDA DE MODERARE: /unban ---
@bot.tree.command(name="unban", description="Revoca ban-ul unui utilizator de pe server.")
@app_commands.checks.has_permissions(ban_members=True)
@app_commands.describe(username="Numele utilizatorului de pe lista de ban (Ex: Nume#1234 sau ID-ul).")
async def unban_command(interaction: discord.Interaction, username: str):
    
    try:
        banned_users = [entry async for entry in interaction.guild.bans()]
    except discord.Forbidden:
        await interaction.response.send_message("❌ Nu am permisiunile necesare pentru a vedea lista de ban-uri.", ephemeral=True)
        return

    # Incercam sa gasim utilizatorul
    user_to_unban = None
    if username.isdigit(): # Cautare dupa ID
        user_to_unban = discord.utils.get(banned_users, user__id=int(username))
    else: # Cautare dupa nume sau nume#discriminator
        member_name, member_discriminator = (username.split('#') if '#' in username else (username, None))
        
        for ban_entry in banned_users:
            user = ban_entry.user
            if (user.name == member_name and (member_discriminator is None or user.discriminator == member_discriminator)):
                user_to_unban = ban_entry
                break

    if user_to_unban:
        try:
            await interaction.guild.unban(user_to_unban.user)
            await interaction.response.send_message(
                f"✅ Utilizatorul **{user_to_unban.user.name}** a primit **unban**.", 
                ephemeral=False
            )
        except discord.Forbidden:
            await interaction.response.send_message("❌ Nu am permisiunile necesare pentru a da unban acestui utilizator.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ A apărut o eroare la unban: {e}", ephemeral=True)
    else:
        await interaction.response.send_message(f"❌ Utilizatorul **{username}** nu a fost găsit pe lista de ban-uri.", ephemeral=True)


# --- COMANDA DE MODERARE: /kick ---
@bot.tree.command(name="kick", description="Da kick unui utilizator de pe server.")
@app_commands.checks.has_permissions(kick_members=True)
@app_commands.describe(member="Utilizatorul pe care vrei sa-l dai afara.", reason="Motivul kick-ului.")
async def kick_command(interaction: discord.Interaction, member: discord.Member, reason: str):
    
    if member == interaction.user:
        await interaction.response.send_message("❌ Nu te poți da afară singur!", ephemeral=True)
        return

    try:
        await member.kick(reason=reason)
        await interaction.response.send_message(
            f"👢 Utilizatorul **{member.display_name}** a primit **kick**.\nMotiv: *{reason}*", 
            ephemeral=False
        )
    except discord.Forbidden:
        await interaction.response.send_message("❌ Nu am permisiunile necesare (rol mai jos decât cel al utilizatorului sau permisiuni lipsă).", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ A apărut o eroare: {e}", ephemeral=True)


# --- COMANDA DE MODERARE: /timeout ---
@bot.tree.command(name="timeout", description="Pune un utilizator pe mute/timeout (izolare temporara).")
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.describe(
    member="Utilizatorul pe care vrei sa-l izolezi.",
    time="Durata în secunde (max. 2419200s / 28 zile).",
    reason="Motivul timeout-ului (optional)."
)
async def timeout_command(interaction: discord.Interaction, member: discord.Member, time: int, reason: Optional[str] = "Fără motiv specificat"):
    
    if member == interaction.user:
        await interaction.response.send_message("❌ Nu te poți izola singur!", ephemeral=True)
        return
        
    duration = datetime.timedelta(seconds=time)
    
    if duration > datetime.timedelta(days=28):
        await interaction.response.send_message("❌ Durata timeout-ului nu poate depăși 28 de zile (2419200 secunde).", ephemeral=True)
        return

    try:
        await member.timeout(duration, reason=reason)
        
        # Formatare durata
        hours, remainder = divmod(time, 3600)
        minutes, seconds = divmod(remainder, 60)
        duration_text = f"{f'{hours}h ' if hours else ''}{f'{minutes}m ' if minutes else ''}{f'{seconds}s' if seconds else ''}"
        
        await interaction.response.send_message(
            f"🔇 Utilizatorul **{member.display_name}** a fost izolat (timeout) pentru **{duration_text.strip()}**.\nMotiv: *{reason}*", 
            ephemeral=False
        )
    except discord.Forbidden:
        await interaction.response.send_message("❌ Nu am permisiunile necesare pentru a izola acest utilizator.", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ A apărut o eroare: {e}", ephemeral=True)


# --- COMANDA DE MODERARE: /untimeout ---
@bot.tree.command(name="untimeout", description="Revoca timeout-ul (izolarea) unui utilizator.")
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.describe(member="Utilizatorul căruia vrei să-i revoci izolarea.")
async def untimeout_command(interaction: discord.Interaction, member: discord.Member):
    
    if not member.is_timed_out():
        await interaction.response.send_message(f"❌ Utilizatorul **{member.display_name}** nu este în timeout.", ephemeral=True)
        return

    try:
        await member.timeout(None) 
        await interaction.response.send_message(
            f"🔊 Izolarea utilizatorului **{member.display_name}** a fost **revocată**.", 
            ephemeral=False
        )
    except discord.Forbidden:
        await interaction.response.send_message("❌ Nu am permisiunile necesare pentru a revoca izolarea.", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ A apărut o eroare: {e}", ephemeral=True)


# --- RULAREA BOTULUI ---
if TOKEN:
    try:
        bot.run(TOKEN)
    except discord.errors.LoginFailure:
        print("\n\n#################################################################")
        print("❌ EROARE DE CONECTARE: Token-ul este invalid sau lipseste! ❌")
        print("Asigura-te ca ai resetat token-ul si l-ai setat corect in platforma de hosting.")
        print("#################################################################\n")
