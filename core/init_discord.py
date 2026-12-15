import discord
import numpy as np

from .db_init import *
from .env_setup import *

INTENTS = discord.Intents.all()
PREFIX = "nexus!"

print("STATS:")
print(f"LOG: Token: {TOKEN}")
print(f"LOG: Owner ID: {OWNER_ID}")
print(f"LOG: Intents: {INTENTS}")
print(f"LOG: Prefix: \"{PREFIX}\"")

print("ATTEMPT: Initializing XP system...")
xp_required = [round(level ** 3 / (0.80002 * level + 1)) for level in range(101)]
print("SUCCESS: XP initialized.")

print("ATTEMPT: Initializing Discord bot...")
bot = discord.Bot(intents=INTENTS, command_prefix=PREFIX)
print("SUCCESS: Discord bot initialized.")

nexus = bot.create_group(
    "nexus", "Nexus commands",
    integration_types=[
        discord.IntegrationType.guild_install,
        discord.IntegrationType.user_install
    ],
    contexts=[
        discord.InteractionContextType.guild,
        discord.InteractionContextType.bot_dm,
        discord.InteractionContextType.private_channel
    ]
)
vip_exclusive = nexus.create_subgroup("vip", "VIP exclusive commands")
owner_exclusive = nexus.create_subgroup("owner", "Owner exclusive commands")

slimequest = bot.create_group(
    "slimequest", "SlimeQuest commands",
    integration_types=[
        discord.IntegrationType.guild_install,
        discord.IntegrationType.user_install
    ],
    contexts=[
        discord.InteractionContextType.guild,
        discord.InteractionContextType.bot_dm,
        discord.InteractionContextType.private_channel
    ]
)