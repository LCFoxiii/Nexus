from .items import *
from ..init.database import creation
from general_helpers.db_helpers import *

def _validate_custom_slot_item(slot: int, item_id: int) -> None:
    item_type = items_dict[item_id]["item_type"]

    if slot == WEAPON and item_type != WEAPON_ITEM:
        raise ValueError(f"Item {item_id} is not a weapon and cannot be placed in the weapon slot.")
    elif slot == SHIELD and item_type != SHIELD_ITEM:
        raise ValueError(f"Item {item_id} is not a shield and cannot be placed in the shield slot.")
    elif slot in [HELMET, CHESTPLATE, LEGGINGS, BOOTS] and item_type != ARMOR_ITEM:
        raise ValueError(f"Item {item_id} is not armor and cannot be placed in the armor slot.")


async def SQPutItemInInventory(
    user_id: int,
    item_id: int,
    quantity: int = 1,
) -> int:
    if quantity <= 0:
        return 0

    item = items_dict.get(item_id)

    if item is None:
        raise ValueError(f"Item {item_id} does not exist.")

    max_stack = item["max_stack"]
    
    # 1. fill existing stacks first

    async with creation.sq_connection.execute(
        f"""
            SELECT slot, quantity
            FROM {creation.TABLE_INVENTORY}
            WHERE {creation.ID_NAME} = ?
              AND {creation.ID_NAME_ITEM} = ?
              AND {creation.ID_NAME_INSTANCE} IS NULL
            ORDER BY slot ASC
        """,
        (user_id, item_id)
    ) as db_cursor:
        existing_stacks = await db_cursor.fetchall()

    for slot, current_quantity in existing_stacks:

        if quantity <= 0:
            break

        # How much space is left in this stack?
        space = max_stack - current_quantity

        if space <= 0:
            continue

        amount_to_add = min(quantity, space)

        await creation.sq_connection.execute(
            f"""
                UPDATE {creation.TABLE_INVENTORY}
                SET quantity = quantity + ?
                WHERE {creation.ID_NAME} = ?
                  AND slot = ?
            """,
            (amount_to_add, user_id, slot)
        )

        quantity -= amount_to_add

    if quantity <= 0:
        await creation.sq_connection.commit()
        return 0

    async with creation.sq_connection.execute(
        f"""
            SELECT slot
            FROM {creation.TABLE_INVENTORY}
            WHERE {creation.ID_NAME} = ?
            ORDER BY slot ASC
        """,
        (user_id,)
    ) as db_cursor:
        used_slot_rows = await db_cursor.fetchall()

    used_slots = {
        row[0]
        for row in used_slot_rows
    }

    slot = 1

    while quantity > 0:

        # find the next available slot.
        while slot in used_slots:
            slot += 1

        amount_to_add = min(quantity, max_stack)

        await creation.sq_connection.execute(
            f"""
                INSERT INTO {creation.TABLE_INVENTORY}
                (
                    {creation.ID_NAME},
                    {creation.ID_NAME_ITEM},
                    quantity,
                    slot
                )
                VALUES (?, ?, ?, ?)
            """,
            (user_id, item_id, amount_to_add, slot)
        )

        used_slots.add(slot)
        quantity -= amount_to_add

        slot += 1

    await creation.sq_connection.commit()

    # Anything remaining couldn't be added.
    return quantity

async def SQPutItemInCustomSlot(
    user_id: int,
    item_id: int,
    slot: int,
    quantity: int = 1,
) -> int:
    _validate_custom_slot_item(slot, item_id)

    if quantity <= 0:
        return 0

    item = items_dict.get(item_id)

    if item is None:
        raise ValueError(f"Item {item_id} does not exist.")

    max_stack = item["max_stack"]

    # Check if the slot is already occupied
    async with creation.sq_connection.execute(
        f"""
            SELECT quantity
            FROM {creation.TABLE_INVENTORY}
            WHERE {creation.ID_NAME} = ?
              AND slot = ?
        """,
        (user_id, slot)
    ) as db_cursor:
        existing_stack = await db_cursor.fetchone()
    
    if existing_stack is not None:
        return quantity

    amount_to_add = min(quantity, max_stack)

    await creation.sq_connection.execute(
        f"""
            INSERT INTO {creation.TABLE_INVENTORY}
            (
                {creation.ID_NAME},
                {creation.ID_NAME_ITEM},
                quantity,
                slot
            )
            VALUES (?, ?, ?, ?)
        """,
        (user_id, item_id, amount_to_add, slot)
    )

    await creation.sq_connection.commit()

    # Return any remaining items that couldn't be added
    return quantity - amount_to_add

async def SQSwap(
    user_id: int,
    id_from: int,
    id_to: int,
    slot_from: int,
    slot_to: int,
) -> tuple[bool, str]:
    item_from = items_dict.get(id_from)
    item_to = items_dict.get(id_to)
    
    if not item_from and not item_to:
        return False, "Both slots are empty. Cannot swap empty slots."
    
    if slot_from == slot_to:
        return False, "Cannot swap items in the same slot."
    
    type_from = item_from["item_type"]
    type_to = item_to["item_type"]

    # Validate the swap based on item types and slots
    if (slot_from == WEAPON and type_to != WEAPON_ITEM) or \
        (slot_from == SHIELD and type_to != SHIELD_ITEM) or \
        (slot_from in [HELMET, CHESTPLATE, LEGGINGS, BOOTS] and type_to != ARMOR_ITEM) or \
        (slot_to == WEAPON and type_from != WEAPON_ITEM) or \
        (slot_to == SHIELD and type_from != SHIELD_ITEM) or \
        (slot_to in [HELMET, CHESTPLATE, LEGGINGS, BOOTS] and type_from != ARMOR_ITEM):
        return False, "Items cannot be swapped due to incompatible types and slots."
        
    # Perform the swap in the database
    await creation.sq_connection.execute(
        f"""
            UPDATE {creation.TABLE_INVENTORY}
            SET {creation.ID_NAME_ITEM} = CASE
                WHEN slot = ? THEN ?
                WHEN slot = ? THEN ?
                ELSE {creation.ID_NAME_ITEM}
            END,
            quantity = CASE
                WHEN slot = ? THEN (SELECT quantity FROM {creation.TABLE_INVENTORY} WHERE {creation.ID_NAME} = ? AND slot = ?)
                WHEN slot = ? THEN (SELECT quantity FROM {creation.TABLE_INVENTORY} WHERE {creation.ID_NAME} = ? AND slot = ?)
                ELSE quantity
            END
            WHERE {creation.ID_NAME} = ? AND (slot = ? OR slot = ?)
        """,
        (slot_from, id_to, slot_to, id_from,
         slot_from, user_id, slot_from,
         slot_to, user_id, slot_to,
         user_id, slot_from, slot_to)
    )
    
    await creation.sq_connection.commit()
    return True, "Items swapped successfully."

async def SQDeleteItem(user_id: int, slot: int, amount: int) -> bool:
    async with creation.sq_connection.execute(
        f"""
            SELECT quantity
            FROM {creation.TABLE_INVENTORY}
            WHERE {creation.ID_NAME} = ?
              AND slot = ?
        """,
        (user_id, slot)
    ) as db_cursor:
        existing_stack = await db_cursor.fetchone()

    if existing_stack is None:
        return False

    current_quantity = existing_stack[0]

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

    await creation.sq_connection.commit()
    return True