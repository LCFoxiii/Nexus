from ..helpers.delays import *
from ..helpers.items import *
from ..helpers.user_exists import *
from ..helpers.adjust_to_percentage import *

from core.init_discord import *
from ..init.database import creation

from general_helpers.find_user import *
from general_helpers.embed_helpers import *

@slimequest.command(name="profile", description="Displays a user's profile")
async def profile(ctx: discord.ApplicationContext, user: discord.User = None):
    if user is None:
        user = ctx.author

    user_id = user.id

    if not await SQUserExists(user_id):
        await ctx.respond(f"ERROR: User {user.name} does not exist in the database. Please use \"/slimequest register\" to register yourself.", ephemeral=True)
        print(f"LOG: User {user.name} attempted to view a profile but does not exist in the database.")
        return
    
    # checks are not needed as I found out just now, whoops :p
    # no need to check if user is None.
    user = await FindUserByID(user_id)

    async with creation.sq_connection.execute(
        f"SELECT name, gender FROM {creation.TABLE_USERS} WHERE {creation.ID_NAME} = ?",
        (user_id,)
    ) as db_cursor:
        result_user = await db_cursor.fetchone()

    async with creation.sq_connection.execute(
        f"SELECT {creation.COPPER}, {creation.SILVER}, {creation.GOLD} FROM {creation.TABLE_CURRENCY} WHERE {creation.ID_NAME} = ?",
        (user_id,)
    ) as db_cursor:
        result_currency = await db_cursor.fetchone()

    async with creation.sq_connection.execute(
        f"SELECT {creation.LEVEL}, {creation.XP}, {creation.HEALTH}, {creation.MANA}, {creation.DEXTERITY}, {creation.STRENGTH}, {creation.DEFENSE}, {creation.SPEED}, {creation.DAMAGE}, {creation.CRITICAL_CHANCE} FROM {creation.TABLE_STATS} WHERE {creation.ID_NAME} = ?",
        (user_id,)
    ) as db_cursor:
        result_stats = await db_cursor.fetchone()
    
    name, gender = result_user
    copper, silver, gold = result_currency
    level, xp, health, mana, dexterity, strength, defense, speed, damage, critical_chance = result_stats
    
    critical_chance = str(SQAdjustToPercentage(critical_chance, 0, 200) * 100) + "%"
    gender_str = "Male" if gender == 0 else "Female" if gender == 1 else "Other / Non-Binary"
    
    currency_str = None
    
    if 0 == copper == silver == gold:
        currency_str = "Broke LMAOAOAOA 😭🫵🫵🫵🫵🫵"
    else:
        currency_str = f"Copper: {copper}\nSilver: {silver}\nGold: {gold}"
    
    embed = await EmbedPrep(user, f"{name}'s Profile", f"Level: {level}\nGender: {gender_str}")
    
    embed.add_field(name="Currency", value=currency_str, inline=False)
    embed.add_field(
        name="Stats",
        value=f"XP: {xp}\nHealth: {health}\nMana: {mana}\nDexterity: {dexterity}\nStrength: {strength}\nDefense: {defense}\nSpeed: {speed}\nDamage: {damage}\nCritical Chance: {critical_chance}",
        inline=False
    )

    embed.set_thumbnail(url=user.display_avatar.url)
    
    await ctx.respond(embed=embed, ephemeral=True)