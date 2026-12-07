from .items import *
from core.init_discord import *
from ..init.database import creation

# I gave up trying to split these into separate files.
SELECTED_ITEM = "->" # cursor's design.
INVENTORY_SLOT_START = 1
INVENTORY_SLOT_END = 32
INVENTORY_SLOT_LAYOUT = [
    ("Armor", HELMET, "Helmet"),
    ("Armor", CHESTPLATE, "Chestplate"),
    ("Armor", LEGGINGS, "Leggings"),
    ("Armor", BOOTS, "Boots"),
    ("Weapons", WEAPON, "Weapon"),
    ("Weapons", SHIELD, "Shield"),
] + [
    ("Items", slot, f"Slot {slot}")
    for slot in range(INVENTORY_SLOT_START, INVENTORY_SLOT_END + 1)
]


def SQInventorySlotHasNoItems(slot_entry):
    return slot_entry is None or slot_entry.get("item_id") is None


async def SQMoveItemToEmptySlot(user_id, slot_from, slot_to):
    await creation.sq_connection.execute(
        f"""
            UPDATE {creation.TABLE_INVENTORY}
            SET slot = ?
            WHERE {creation.ID_NAME} = ?
              AND slot = ?
        """,
        (slot_to, user_id, slot_from)
    )
    await creation.sq_connection.commit()


async def SQGetInventoryItems(user_id):
    async with creation.sq_connection.execute(
        f"SELECT item_id, quantity, slot FROM {creation.TABLE_INVENTORY} WHERE {creation.ID_NAME} = ? ORDER BY slot ASC",
        (user_id,)
    ) as db_cursor:
        return await db_cursor.fetchall()


def SQResolveInventoryCursorIndex(category, cat_slot):
    category = category.strip().lower()

    if category in ["armor", "armors", ARMOR_ITEM]:
        armor_slots = [HELMET, CHESTPLATE, LEGGINGS, BOOTS]
        if 1 <= cat_slot <= len(armor_slots):
            return next(
                index
                for index, (_, slot, _) in enumerate(INVENTORY_SLOT_LAYOUT)
                if slot == armor_slots[cat_slot - 1]
            )
    elif category in ["weapons", "weapon", WEAPON_ITEM, SHIELD_ITEM]:
        weapon_slots = [WEAPON, SHIELD]
        if 1 <= cat_slot <= len(weapon_slots):
            return next(
                index
                for index, (_, slot, _) in enumerate(INVENTORY_SLOT_LAYOUT)
                if slot == weapon_slots[cat_slot - 1]
            )
    elif category in ["items", "item", REGULAR_ITEM]:
        if INVENTORY_SLOT_START <= cat_slot <= INVENTORY_SLOT_END:
            return next(
                index
                for index, (_, slot, _) in enumerate(INVENTORY_SLOT_LAYOUT)
                if slot == cat_slot
            )

    return None


def build_inventory_sections(inventory_items, cursor_position):
    inventory_by_slot = {
        slot: {
            "item_id": item_id,
            "quantity": quantity,
        }
        for item_id, quantity, slot in inventory_items
    }

    sections = {
        "Armor": [],
        "Weapons": [],
        "Items": [],
    }

    slot_entries = []

    for index, (section_name, slot, display_name) in enumerate(INVENTORY_SLOT_LAYOUT):
        inventory_entry = inventory_by_slot.get(slot)

        if SQInventorySlotHasNoItems(inventory_entry):
            line = f"{display_name}: Empty"
            slot_entries.append({
                "slot": slot,
                "item_id": None,
                "quantity": None,
                "section": section_name,
                "display_name": display_name,
            })
        else:
            item_id = inventory_entry["item_id"]
            quantity = inventory_entry["quantity"]
            item_name = items_dict.get(item_id, {}).get("name", f"Item {item_id}")
            line = f"{display_name}: {item_name} x{quantity}"
            slot_entries.append({
                "slot": slot,
                "item_id": item_id,
                "quantity": quantity,
                "section": section_name,
                "display_name": display_name,
            })

        if index == cursor_position:
            line = f"{SELECTED_ITEM} {line}"

        sections[section_name].append(line)

    return sections, slot_entries


def SQBuildInventoryEmbed(author_name, sections):
    embed = discord.Embed(title=f"{author_name}'s Inventory")
    embed.add_field(name="Armor", value="\n".join(sections["Armor"]) if sections["Armor"] else "None", inline=False)
    embed.add_field(name="Weapons", value="\n".join(sections["Weapons"]) if sections["Weapons"] else "None", inline=False)
    embed.add_field(name="Items", value="\n".join(sections["Items"]) if sections["Items"] else "Your inventory is empty.", inline=False)
    return embed


def SQBuildInventoryState(author_name, inventory_items, cursor_position):
    sections, slot_entries = build_inventory_sections(inventory_items, cursor_position)
    return SQBuildInventoryEmbed(author_name, sections), sections, slot_entries

def SQStatToString(stat_string):
    return str(stat_string).replace('_', ' ').title()

def SQGetSpecialSlotFromType(item_type, armor_subtype):
    if item_type == ARMOR_ITEM:
        if armor_subtype == HELMET_ITEM:
            return HELMET
        elif armor_subtype == CHESTPLATE_ITEM:
            return CHESTPLATE
        elif armor_subtype == LEGGINGS_ITEM:
            return LEGGINGS
        elif armor_subtype == BOOTS_ITEM:
            return BOOTS
    elif item_type == WEAPON_ITEM:
        return WEAPON
    elif item_type == SHIELD_ITEM:
        return SHIELD
    else:
        return None
    
async def SQFindFirstEmptySlot(user_id) -> int | None:
    async with creation.sq_connection.execute(
        f"""
            SELECT slot
            FROM {creation.TABLE_INVENTORY}
            WHERE {creation.ID_NAME} = ?
            ORDER BY slot ASC
        """,
        (user_id,)
    ) as db_cursor:
        occupied_rows = await db_cursor.fetchall()
    occupied_slots = {row[0] for row in occupied_rows}

    for slot in range(INVENTORY_SLOT_START, INVENTORY_SLOT_END + 1):
        if slot not in occupied_slots:
            return slot

    return None

def IsItemSellable(item_id):
    item_entry = items_dict.get(item_id)
    if not item_entry:
        return False

    values = item_entry.get("values", {})
    return any(value is not None for value in values.values())


async def SQIncCurrency(user_id, copper=0, silver=0, gold=0):
    await creation.sq_connection.execute(
        f"""
            UPDATE {creation.TABLE_CURRENCY}
            SET copper_slime_coins = copper_slime_coins + ?,
                silver_slime_coins = silver_slime_coins + ?,
                gold_slime_coins = gold_slime_coins + ?
            WHERE {creation.ID_NAME} = ?
        """,
        (copper, silver, gold, user_id)
    )
    await creation.sq_connection.commit()

async def SQSellItem(user_id: int, slot: int, amount: int, coins: list) -> bool:
    
    # Check if the slot is occupied
    async with creation.sq_connection.execute(
        f"""
            SELECT {creation.ID_NAME_ITEM}, quantity
            FROM {creation.TABLE_INVENTORY}
            WHERE {creation.ID_NAME} = ?
              AND slot = ?
        """,
        (user_id, slot)
    ) as db_cursor:
        existing_stack = await db_cursor.fetchone()

    if existing_stack is None:
        return False

    item_id, current_quantity = existing_stack

    if amount <= 0 or amount > current_quantity:
        return False

    new_quantity = current_quantity - amount

    if new_quantity > 0:
        await creation.sq_connection.execute(
            f"""
                UPDATE {creation.TABLE_INVENTORY}
                SET quantity = ?
                WHERE {creation.ID_NAME} = ?
                  AND slot = ?
            """,
            (new_quantity, user_id, slot)
        )
    else:
        await creation.sq_connection.execute(
            f"""
                DELETE FROM {creation.TABLE_INVENTORY}
                WHERE {creation.ID_NAME} = ?
                  AND slot = ?
            """,
            (user_id, slot)
        )

    copper, silver, gold = coins
    await SQIncCurrency(user_id, copper=copper, silver=silver, gold=gold)

    await creation.sq_connection.commit()
    return True