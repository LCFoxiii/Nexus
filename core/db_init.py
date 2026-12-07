import aiosqlite

import discord

from .env_setup import OWNER_ID

# --------------------------------------- #
#            NexusDB contents             #
# --------------------------------------- #
# users:                                  #
# - user_id (int (primary key))           #
# - level (int)                           #
# - xp (int)                              #
# - rank (int)                            #
# --------------------------------------- #
# rank system:                            #
# - 0 = normal user                       #
# - 1 = VIP user                          #
# - 2 = blacklisted user                  #
# etc.                                    #
# --------------------------------------- #

connection: aiosqlite.Connection | None = None

TABLE_NAME = "users"

print("ATTEMPT: Initializing ranks...")
ranks = ["normal", "vip", "blacklisted"]
ranks_dict = {rank: i for i, rank in enumerate(ranks)}
print(f"SUCCESS: Ranks initialized. {ranks_dict}")

table_columns: set[str] = set()


def _require_connection() -> aiosqlite.Connection:
    if connection is None:
        raise RuntimeError("Nexus database is not initialized. Call init_nexus_db() first.")
    return connection


async def init_nexus_db() -> None:
    global connection
    global table_columns

    if connection is not None:
        return

    connection = await aiosqlite.connect("nexus.db")

    print(f"ATTEMPT: Creating table {TABLE_NAME} if it does not exist...")
    await connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
            user_id INTEGER PRIMARY KEY,
            level INTEGER DEFAULT {ranks_dict['normal']},
            xp INTEGER DEFAULT 0,
            rank INTEGER DEFAULT 0
        )
    """
    )
    await connection.commit()
    print(f"SUCCESS: Table {TABLE_NAME} created or already exists.")

    print("ATTEMPT: Attempting migration check...")
    async with connection.execute(f"PRAGMA table_info({TABLE_NAME})") as pragma_cursor:
        rows = await pragma_cursor.fetchall()
        table_columns = {row[1] for row in rows}


async def close_nexus_db() -> None:
    global connection

    if connection is None:
        return

    await connection.close()
    connection = None


async def EnsureIDExists(user_id: int) -> None:
    conn = _require_connection()
    await conn.execute(
        f"INSERT OR IGNORE INTO {TABLE_NAME} (user_id) VALUES (?)",
        (user_id,)
    )
    await conn.commit()


def IsOwner(ctx: discord.ApplicationContext) -> bool:
    return ctx.author.id == OWNER_ID


async def IsIDVIP(user_id: int) -> bool:
    conn = _require_connection()
    async with conn.execute(
        f"SELECT * FROM {TABLE_NAME} WHERE user_id = ? AND rank = {ranks_dict['vip']}",
        (user_id,)
    ) as db_cursor:
        result = await db_cursor.fetchone()
    return result is not None


async def IsAuthorVIP(ctx: discord.ApplicationContext) -> bool:
    user_id = ctx.author.id
    return await IsIDVIP(user_id)


async def GrantIDVIP(user_id: int) -> None:
    conn = _require_connection()
    await EnsureIDExists(user_id)
    await conn.execute(
        f"UPDATE {TABLE_NAME} SET rank = {ranks_dict['vip']} WHERE user_id = ?",
        (user_id,)
    )
    await conn.commit()


async def RevokeIDVIP(user_id: int) -> None:
    conn = _require_connection()
    await EnsureIDExists(user_id)
    await conn.execute(
        f"UPDATE {TABLE_NAME} SET rank = {ranks_dict['normal']} WHERE user_id = ?",
        (user_id,)
    )
    await conn.commit()


async def FetchLevelAndXP(user_id: int) -> tuple[int, int]:
    conn = _require_connection()
    await EnsureIDExists(user_id)
    async with conn.execute(
        f"SELECT level, xp FROM {TABLE_NAME} WHERE user_id = ?",
        (user_id,)
    ) as db_cursor:
        result = await db_cursor.fetchone()
    return result[0], result[1]


async def UpdateLevelAndXP(user_id: int, level: int, xp: int) -> None:
    conn = _require_connection()
    await conn.execute(
        f"UPDATE {TABLE_NAME} SET level = ?, xp = ? WHERE user_id = ?",
        (level, xp, user_id)
    )
    await conn.commit()


async def SetIDRank(user_id: int, rank: int) -> None:
    conn = _require_connection()
    await EnsureIDExists(user_id)
    await conn.execute(
        f"UPDATE {TABLE_NAME} SET rank = ? WHERE user_id = ?",
        (rank, user_id)
    )
    await conn.commit()


async def FetchIDRank(user_id: int) -> int:
    conn = _require_connection()
    await EnsureIDExists(user_id)
    async with conn.execute(
        f"SELECT rank FROM {TABLE_NAME} WHERE user_id = ?",
        (user_id,)
    ) as db_cursor:
        result = await db_cursor.fetchone()
    return result[0]


async def IsIDBlacklisted(user_id: int) -> bool:
    conn = _require_connection()
    async with conn.execute(
        f"SELECT * FROM {TABLE_NAME} WHERE user_id = ? AND rank = {ranks_dict['blacklisted']}",
        (user_id,)
    ) as db_cursor:
        result = await db_cursor.fetchone()
    return result is not None


async def BasicIsNotOwnerMessage(ctx: discord.ApplicationContext) -> bool:
    if not IsOwner(ctx):
        await ctx.respond("ERROR: You are NOT the owner!", ephemeral=True)
        print(f"LOG: User {ctx.author.name} attempted to use an owner command without being the owner.")
        return True
    return False


async def BasicIsNotVIPMessage(ctx: discord.ApplicationContext) -> bool:
    if not await IsAuthorVIP(ctx):
        await ctx.respond("ERROR: You are NOT a VIP!", ephemeral=True)
        print(f"LOG: User {ctx.author.name} attempted to use a VIP command without being a VIP.")
        return True
    return False


async def BasicIsBlacklistedMessage(ctx: discord.ApplicationContext) -> bool:
    if await IsIDBlacklisted(ctx.author.id):
        await ctx.respond("ERROR: Womp womp, you're not able to use the bot now.", ephemeral=True)
        return True
    return False

