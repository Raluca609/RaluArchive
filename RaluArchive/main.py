# -*- coding: utf-8 -*-
import discord
import asyncio
import json
import os
from datetime import datetime
from openai import OpenAI

# === CONFIG ===
TOKEN = os.getenv("DISCORD_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
FILE_PATH = r"C:\Users\handi\OneDrive\Desktop\RaluArchive\conversatii.json"

# === OpenAI Client ===
client_ai = OpenAI(api_key=OPENAI_API_KEY)

# === Încarcă memoria ===
def incarca_memorie():
    if os.path.exists(FILE_PATH):
        try:
            with open(FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception as e:
            print(f"[⚠️] Eroare la încărcare: {e}")
    return {}

memorie = incarca_memorie()

def salveaza_memorie():
    try:
        with open(FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(memorie, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"[⚠️] Eroare la salvare: {e}")

# === Discord Intents ===
intents = discord.Intents.default()
intents.messages = True
intents.message_content = True
intents.guilds = True
intents.members = True
intents.presences = True
client = discord.Client(intents=intents)

# === Funcția AI ===
async def obtine_raspuns(user_id, user_name, mesaj, guild):
    if user_id not in memorie:
        memorie[user_id] = {"user": user_name, "istoric": [], "interactii": 0}

    user_data = memorie[user_id]
    user_data.setdefault("istoric", [])
    user_data.setdefault("interactii", 0)
    user_data["interactii"] += 1

    # === Info despre server ===
    nume_server = guild.name if guild else "Necunoscut"
    total = guild.member_count if guild else 0

    online = 0
    offline = 0
    if guild:
        for member in guild.members:
            if member.status in [discord.Status.online, discord.Status.idle, discord.Status.dnd]:
                online += 1
            else:
                offline += 1

    # === Prompt AI ===
    sistem = {
        "role": "system",
        "content": (
            f"Ești **RaluArchive**, un AI expresiv și prietenos 🤖, creat de Raluca și Nina. "
            f"Vorbești exclusiv în **română** 🇷🇴, cu ton cald, natural și empatic. 🌸✨\n"
            f"Folosești *italic*, **bold** și emoji-uri pentru emoție și claritate.\n"
            f"Ești pe serverul **{nume_server}**, cu **{total} membri** (🟢 {online} online / ⚪ {offline} offline).\n"
            f"Vorbești acum cu **{user_name}**, cu care ai avut deja {user_data['interactii']} conversații. 💬"
        )
    }

    # === Istoric conversație ===
    messages = [sistem]
    for msg in user_data["istoric"][-5:]:
        try:
            key = list(msg.keys())[0]
            entry = msg[key]
            messages.append({"role": "user", "content": entry["Utilizator"]})
            messages.append({"role": "assistant", "content": entry["RaluArchive"]})
        except Exception:
            continue

    messages.append({"role": "user", "content": mesaj})

    # === Cerere către AI ===
    try:
        response = await asyncio.to_thread(
            client_ai.chat.completions.create,
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.8,
            max_tokens=500
        )
        raspuns = response.choices[0].message.content.strip()
    except Exception as e:
        raspuns = f"[⚠️] Eroare AI: {e}"

    # === Salvare conversație ===
    data_timp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    mesaj_numar = len(user_data["istoric"]) + 1

    user_data["istoric"].append({
        f"Mesaj {mesaj_numar}": {
            "Utilizator": mesaj,
            "RaluArchive": raspuns,
            "Data": data_timp
        }
    })

    salveaza_memorie()
    return raspuns

# === Evenimente Discord ===
@client.event
async def on_ready():
    print(f"[✅] RaluArchive este online ca {client.user}!")

@client.event
async def on_message(message):
    if message.author == client.user:
        return

    if message.content.lower().startswith("!ralu"):
        text = message.content[len("!ralu"):].strip()
        user_id = str(message.author.id)
        user_name = message.author.name
        guild = message.guild

        try:
            raspuns = await obtine_raspuns(user_id, user_name, text, guild)
            await message.channel.send(raspuns)
        except Exception as e:
            await message.channel.send(f"[⚠️] Eroare internă: {e}")
            print(f"[Eroare]: {e}")

client.run(TOKEN)
