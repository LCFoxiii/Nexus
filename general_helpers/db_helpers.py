async def DBGrab(id, table, columns, id_name, connection):
    async with connection.execute(
        f"SELECT {", ".join(columns)} FROM {table} WHERE {id_name} = ?",
        (id,)
    ) as db_cursor:
        return await db_cursor.fetchone()


async def DBUpdate(id, table, updates, id_name, connection):
    set_clause = ", ".join([f"{column} = ?" for column in updates.keys()])
    values = list(updates.values()) + [id]

    await connection.execute(
        f"UPDATE {table} SET {set_clause} WHERE {id_name} = ?",
        values
    )
    await connection.commit()


async def DBIncrement(id, table, column, increment_value, id_name, connection):
    await connection.execute(
        f"UPDATE {table} SET {column} = {column} + ? WHERE {id_name} = ?",
        (increment_value, id)
    )
    await connection.commit()