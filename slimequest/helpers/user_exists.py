from ..init.database import creation
import discord

async def SQUserExists(user_id: int) -> bool:
    async with creation.sq_connection.execute(
        f"SELECT * FROM {creation.TABLE_USERS} WHERE id = ?",
        (user_id,)
    ) as db_cursor:
        result = await db_cursor.fetchone()
    return result is not None

async def SQUserExistsMessage(ctx: discord.ApplicationContext) -> bool:
    user_id = ctx.author.id
    if not await SQUserExists(user_id):
        await ctx.respond(f"ERROR: User {ctx.author.name} does not exist in the database. Please use \"/slimequest register\" to register yourself.", ephemeral=True)
        print(f"LOG: User {ctx.author.name} attempted to use a SlimeQuest command but does not exist in the database.")
        return True
    return False