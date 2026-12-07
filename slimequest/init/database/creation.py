import aiosqlite

sq_connection: aiosqlite.Connection | None = None

# just to make it easier to find tables and stuff.
TABLE_USERS     = "sq_users"
TABLE_CURRENCY  = "sq_currency"
TABLE_STATS     = "sq_stats"
TABLE_INVENTORY = "sq_inventory"
TABLE_ITEMS     = "sq_items"
TABLE_INSTANCE  = "sq_instance"

# ids
ID_NAME = "id"
ID_NAME_INSTANCE = "instance_id"
ID_NAME_ITEM = "item_id"

# currency
COPPER = "copper_slime_coins"
SILVER = "silver_slime_coins"
GOLD = "gold_slime_coins"

# stats
LEVEL = "level"
XP = "xp"
HEALTH = "health"
MANA = "mana"
DEXTERITY = "dexterity"
STRENGTH = "strength"
DEFENSE = "defense"
SPEED = "speed"
DAMAGE = "damage"
CRITICAL_CHANCE = "critical_chance"

def _require_sq_connection() -> aiosqlite.Connection:
    if sq_connection is None:
        raise RuntimeError("SlimeQuest database is not initialized. Call init_sq_db() first.")
    return sq_connection

async def init_sq_db() -> None:
    global sq_connection

    if sq_connection is not None:
        return

    sq_connection = await aiosqlite.connect("slimequest.db")

    # enable foreign keys
    await sq_connection.execute("PRAGMA foreign_keys = ON")

    # users
    await sq_connection.execute(
        f"""
            CREATE TABLE IF NOT EXISTS {TABLE_USERS} (
                {ID_NAME} INTEGER PRIMARY KEY,
                name VARCHAR(32) NOT NULL,
                true_name TEXT NOT NULL,
                gender INTEGER DEFAULT NULL
            )
        """
    )
    
    await sq_connection.execute(
        f"""
            CREATE TABLE IF NOT EXISTS {TABLE_CURRENCY} (
                {ID_NAME} INTEGER PRIMARY KEY,
                {COPPER} INTEGER NOT NULL DEFAULT 0,
                {SILVER} INTEGER NOT NULL DEFAULT 0,
                {GOLD} INTEGER NOT NULL DEFAULT 0
            )
        """
    )

    await sq_connection.execute(
        f"""
            CREATE TABLE IF NOT EXISTS {TABLE_STATS} (
                {ID_NAME} INTEGER PRIMARY KEY,
                {LEVEL} INTEGER NOT NULL DEFAULT 0,
                {XP} INTEGER NOT NULL DEFAULT 0,
                {HEALTH} INTEGER NOT NULL DEFAULT 100,
                {MANA} INTEGER NOT NULL DEFAULT 100,
                {DEXTERITY} INTEGER NOT NULL DEFAULT 0 CHECK (dexterity >= 0 AND dexterity <= 100),
                {STRENGTH} INTEGER NOT NULL DEFAULT 0 CHECK (strength >= 0),
                {DEFENSE} INTEGER NOT NULL DEFAULT 0 CHECK (defense >= 0),
                {SPEED} INTEGER NOT NULL DEFAULT 10 CHECK (speed >= 0 AND speed <= 100),
                {DAMAGE} INTEGER NOT NULL DEFAULT 30 CHECK (damage >= 0),
                {CRITICAL_CHANCE} INTEGER NOT NULL DEFAULT 0 CHECK (critical_chance >= 0 AND critical_chance <= 200)
            )
        """
    )


    # instance
    await sq_connection.execute(
        f"""
            CREATE TABLE IF NOT EXISTS {TABLE_INSTANCE} (
                {ID_NAME_INSTANCE} INTEGER PRIMARY KEY AUTOINCREMENT
            )
        """
    )

    await sq_connection.execute(
        f"""
            CREATE TABLE IF NOT EXISTS {TABLE_INVENTORY} (
                {ID_NAME} INTEGER NOT NULL,
                {ID_NAME_ITEM} INTEGER NOT NULL,
                {ID_NAME_INSTANCE} INTEGER DEFAULT NULL,
                slot INTEGER NOT NULL CHECK (slot <= 32),
                quantity INTEGER NOT NULL DEFAULT 1,

                FOREIGN KEY ({ID_NAME_INSTANCE})
                    REFERENCES {TABLE_INSTANCE}({ID_NAME_INSTANCE}),

                UNIQUE ({ID_NAME}, slot)
            )
        """
    )

    await sq_connection.commit()


async def close_sq_db() -> None:
    global sq_connection

    if sq_connection is None:
        return

    await sq_connection.close()
    sq_connection = None

# possible entries?

# table name: sq_users
# id (int primary key) (could use discord id)
# name (32 char primary key) (false name, inputted by user, so that they think this is their name.)
# true_name (32 char) (true name, could be automatically generated and picked randomly)
# gender (int) (0 = male, 1 = female, other / non-binary = 2) (default could be none.)

# table name: sq_currency
# id (int primary key) (could use discord id)
# copper_slime_coins (int)
# silver_slime_coins (int)
# gold_slime_coins   (int)

# table name: sq_stats
# id (int primary key) (could use discord id)
# level (int)
# xp (int)
# health (int)
# mana (int)
# strength (int)
# defense (int)
# speed (int)

# table name: sq_inventory
# id (int primary key) (could use discord id)
# item_id (int)
# instance_id (int)
# quantity (int)
# slot
# instance_id (reference to sq_instance table, nullable.)

# table name: sq_instance
# id (int primary key) (could use discord id)
# instance_id (int)
# etc.

# items and other shit plans:

# items:
# item id
# item name
# item description
# rarity (0 = common, 1 = uncommon, 2 = rare, 3 = epic, 4 = legendary, 5 = mythic)
# description
# max stack
# level requirement
# slot (inventory slot, not equipment slot)

# equipment:
# equipment id
# equipment name
# equipment description
# rarity (0 = common, 1 = uncommon, 2 = rare, 3 = epic, 4 = legendary, 5 = mythic)
# slot (0 = head, 1 = chest, 2 = legs, 3 = feet, 4 = weapon, 5 = accessory)
# base damage
# base defense
# base stats
# durability
# level requirement

# enchantments:
# enchantment id
# enchantment name
# enchantment description
# rarity (0 = common, 1 = uncommon, 2 = rare, 3 = epic, 4 = legendary, 5 = mythic)
# stat bonus
# level requirement