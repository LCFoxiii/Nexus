import discord
import secrets

from core.init_discord import (
    BasicIsBlacklistedMessage,
    nexus,
    xp_required,
)
from core.db_init import EnsureIDExists, FetchLevelAndXP, FetchIDRank
from core.env_setup import *
from general_helpers.find_user import FindUserByID
from general_helpers.embed_helpers import EmbedPrep

class FeedbackModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Feedback Form")

        self.feedback_title = discord.ui.InputText(
            label="Feedback Title",
            placeholder="Enter a title for your feedback",
            required=True,
            max_length=100
        )
        
        self.feedback_content = discord.ui.InputText(
            label="Feedback Content",
            placeholder="Enter your feedback here",
            style=discord.InputTextStyle.long,
            required=True,
            max_length=1000
        )
        
        self.add_item(self.feedback_title)
        self.add_item(self.feedback_content)
    
    async def callback(self, interaction: discord.Interaction):
        title = self.feedback_title.value.strip()
        content = self.feedback_content.value.strip()

        print(f"LOG: User {interaction.user.name} submitted feedback with title '{title}' and content '{content}'.")

        owner = await FindUserByID(OWNER_ID)
        embed = await EmbedPrep(interaction.user, f"Feedback from {interaction.user.name}", f"id: {interaction.user.id}")
        
        embed.add_field(name="Title", value=title, inline=False)
        embed.add_field(name="Content", value=content, inline=False)
        
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        
        owner_dm = await owner.create_dm()
        await owner_dm.send(embed=embed)
        await interaction.response.send_message(
            "Successfully submitted your feedback! Thank you.",
            ephemeral=True
        )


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

    await EnsureIDExists(user_id)
    level, xp = await FetchLevelAndXP(user_id)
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
async def check(ctx: discord.ApplicationContext, target: discord.User,):
    if await BasicIsBlacklistedMessage(ctx):
        return

    target_id = target.id
    await EnsureIDExists(target_id)

    print(f"LOG: User {ctx.author.name} checked stats for user {target.name} (ID: {target_id}).")
    embed = await EmbedPrep(target, f"{target.name}'s Stats", f"Stats for {target.name}")

    embed.set_thumbnail(url=target.display_avatar.url)

    embed.add_field(name="Name", value=target.name, inline=True)
    embed.add_field(name="Display Name", value=target.display_name, inline=True)
    embed.add_field(name="ID", value=target.id, inline=True)
    embed.add_field(name="Account Created", value=target.created_at.strftime("%Y-%m-%d %H:%M:%S"), inline=True)
    if isinstance(target, discord.Member):
        joined_at = target.joined_at.strftime("%Y-%m-%d %H:%M:%S")
    else:
        joined_at = "Not available in DMs"

    embed.add_field(
        name="Joined Server",
        value=joined_at,
        inline=True
    )

    level, xp = await FetchLevelAndXP(target_id)
    xp_needed = xp_required[level]
    total_xp = sum(xp_required[:level]) + xp
    embed.add_field(name="Level", value=level, inline=True)
    embed.add_field(name="XP", value=f"{xp}/{xp_needed}", inline=True)
    embed.add_field(name="Total XP", value=total_xp, inline=True)

    rank_value = await FetchIDRank(target_id)
    rank_name = ["normal", "vip", "blacklisted"][rank_value]
    embed.add_field(name="Rank", value=rank_name, inline=True)

    await ctx.respond(embed=embed)

@nexus.command(name="feedback", description="Sends feedback to the bot developers.")
async def feedback(ctx: discord.ApplicationContext):
    if await BasicIsBlacklistedMessage(ctx):
        return

    modal = FeedbackModal()
    await ctx.send_modal(modal)