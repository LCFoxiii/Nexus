import discord

from core.init_discord import *
from core.db_init import *

@owner_exclusive.command(name="grant", description="Grant a user roles.")
async def grant(
    ctx: discord.ApplicationContext, target: discord.Member,
    
    # this annoying warning needs to stfu.
    roles: discord.Option(str, "choose roles to grant", choices=["VIP", "Tester"]) # type: ignore
):
    if await BasicIsNotOwnerMessage(ctx):
        return

    mention = target.mention
    user_id = target.id
    rank_value = ranks_dict[roles.lower()]
    await SetIDRank(user_id, rank_value)

    print(f"LOG: Owner granted VIP to user {target.name} (ID: {user_id}).")
    await ctx.respond(f"Granted {mention} cool stuff!", ephemeral=True)


@owner_exclusive.command(name="revoke", description="Revokes a user's roles.")
async def revoke(ctx: discord.ApplicationContext, target: discord.Member):
    if await BasicIsNotOwnerMessage(ctx):
        return

    mention = target.mention
    user_id = target.id

    await SetIDRank(user_id, ranks_dict['normal'])

    print(f"LOG: Owner revoked VIP from user {target.name} (ID: {user_id}).")
    await ctx.respond(f"Ungranted {mention} from cool stuff!", ephemeral=True)


@owner_exclusive.command(name="blacklist", description="Blacklists a user.")
async def blacklist(ctx: discord.ApplicationContext, target: discord.Member):
    if await BasicIsNotOwnerMessage(ctx):
        return

    mention = target.mention
    user_id = target.id

    await SetIDRank(user_id, ranks_dict['blacklisted'])

    print(f"LOG: Owner blacklisted user {target.name} (ID: {user_id}).")
    await ctx.respond(f"Blacklisted {mention}!", ephemeral=True)


@owner_exclusive.command(name="unblacklist", description="Unblacklists a user.")
async def unblacklist(ctx: discord.ApplicationContext, target: discord.Member):
    if await BasicIsNotOwnerMessage(ctx):
        return

    mention = target.mention
    user_id = target.id

    await SetIDRank(user_id, ranks_dict['normal'])

    print(f"LOG: Owner unblacklisted user {target.name} (ID: {user_id}).")
    await ctx.respond(f"Unblacklisted {mention}!", ephemeral=True)
