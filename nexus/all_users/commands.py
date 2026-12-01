import discord
import secrets

from core.init_discord import (
    BasicIsBlacklistedMessage,
    cursor,
    nexus,
    xp_required,
)
from core.db_init import EnsureIDExists, FetchLevelAndXP, TABLE_NAME
from core.embeds_helper import GeneralEmbedRequirement

@nexus.command(name="random-number", description="Generates a random number.")
async def random_number(ctx: discord.ApplicationContext, min_value: int, max_value: int):
    if await BasicIsBlacklistedMessage(ctx):
        return

    if min_value >= max_value:
        await ctx.respond("Error: Minimum value must be less than maximum value.", ephemeral=True)
        return

    number: int = secrets.randbelow(max_value - min_value + 1) + min_value

    print(f"LOG: User {ctx.author.name} generated a random number between {min_value} and {max_value}. Result: {number}.")
    await ctx.respond(f"Random number: {number}")


@nexus.command(name="level", description="Checks your level and XP.")
async def level(ctx: discord.ApplicationContext):
    user_id = ctx.author.id

    if await BasicIsBlacklistedMessage(ctx):
        return

    EnsureIDExists(user_id)
    level, xp = FetchLevelAndXP(user_id)
    xp_needed = xp_required[level]

    print(f"LOG: User {ctx.author.name} checked their level and XP. Level: {level}, XP: {xp}/{xp_needed}.")
    await ctx.respond(
        f"Your level: {level}\n"
        f"Your XP: {xp}/{xp_needed}\n"
        f"Your total XP: {sum(xp_required[:level]) + xp}\n"
        f"XP needed for next level: {xp_needed - xp}",
        ephemeral=True
    )


@nexus.command(name="id", description="Checks your discord ID")
async def id_(ctx: discord.ApplicationContext):
    await ctx.respond(f"Your ID is: {ctx.author.id}")


@nexus.command(name="check", description="Checks a user's stats.")
async def check(ctx: discord.ApplicationContext, target: discord.Member):
    if await BasicIsBlacklistedMessage(ctx):
        return

    target_id = target.id
    EnsureIDExists(target_id)

    print(f"LOG: User {ctx.author.name} checked stats for user {target.name} (ID: {target_id}).")
    embed = discord.Embed(
        title=f"{target.name}'s Stats",
        description=f"Stats for {target.name}",
        color=discord.Colour.blurple(),
    )
    GeneralEmbedRequirement(ctx, embed)

    embed.set_thumbnail(url=target.display_avatar.url)

    embed.add_field(name="Name", value=target.name, inline=True)
    embed.add_field(name="Display Name", value=target.display_name, inline=True)
    embed.add_field(name="ID", value=target.id, inline=True)
    embed.add_field(name="Account Created", value=target.created_at.strftime("%Y-%m-%d %H:%M:%S"), inline=True)
    embed.add_field(name="Joined Server", value=target.joined_at.strftime("%Y-%m-%d %H:%M:%S"), inline=True)

    level, xp = FetchLevelAndXP(target_id)
    xp_needed = xp_required[level]
    total_xp = sum(xp_required[:level]) + xp
    embed.add_field(name="Level", value=level, inline=True)
    embed.add_field(name="XP", value=f"{xp}/{xp_needed}", inline=True)
    embed.add_field(name="Total XP", value=total_xp, inline=True)

    cursor.execute(
        f"SELECT rank FROM {TABLE_NAME} WHERE user_id = ?",
        (target_id,)
    )
    result = cursor.fetchone()
    rank_value = result[0]
    rank_name = ["normal", "vip", "blacklisted"][rank_value]
    embed.add_field(name="Rank", value=rank_name, inline=True)

    await ctx.respond(embed=embed)
