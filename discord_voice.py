import discord
from discord.ext import commands
import requests
from tts_engine import speak
from discord.ext.commands import CommandNotFound
import os
from dotenv import load_dotenv

load_dotenv()

# Set up the bot
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# --- NEW: The AI's Memory and Personality ---
chat_history = [
    {
        "role": "system", 
        "content": "You are Misba,a witty, highly intelligent AI assistant named Misba. You give short, punchy answers without markdown formatting. You are sarcastic but ultimately helpful."
    }
]

@bot.event
async def on_ready():
    print(f"✅ Discord Agent logged in as {bot.user}")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, CommandNotFound):
        return
    raise error

@bot.command()
async def call(ctx):
    """Commands the bot to join your current voice channel."""
    if ctx.author.voice:
        channel = ctx.author.voice.channel
        await channel.connect()
        print("Joined voice channel!")
    else:
        await ctx.send("You need to join a voice channel first.")

@bot.command()
async def ask(ctx, *, question):
    """Ask a question with full conversation memory."""
    await ctx.send("🧠 Thinking...")
    
    # 1. Add the user's new question to the memory bank
    chat_history.append({"role": "user", "content": question})
    
    # Keep memory from getting too large (keeps the system prompt + last 10 messages)
    if len(chat_history) > 11:
        chat_history.pop(1) 
        
    # 2. Send the ENTIRE memory bank to Ollama using the /api/chat endpoint
    response = requests.post("http://localhost:11434/api/chat", json={
        "model": "llama3.2",
        "messages": chat_history,
        "stream": False
    }).json()
    
    ai_reply = response["message"]["content"]
    
    # 3. Add the AI's answer to the memory bank so it remembers what it just said
    chat_history.append({"role": "assistant", "content": ai_reply})
    
    await ctx.send(f"**Misba:** {ai_reply}")
    
    # 4. Speak the answer
    speak(ai_reply) 
    
    voice_client = ctx.voice_client
    if voice_client and not voice_client.is_playing():
        voice_client.play(discord.FFmpegPCMAudio("output.wav"))

# REPLACE THIS WITH YOUR REAL TOKEN
bot.run(os.getenv("DISCORD_TOKEN"))
