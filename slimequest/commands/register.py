from core.init_discord import *
from ..helpers.user_exists import *
from ..init.lore.names import *
from ..init.users.user import *

from ..helpers.put_in_inventory import *
from general_helpers.username_filter import *
import re

# TODO: Fix the response.
# TODO: TODO: TODO: idk.

class SQRegisterModal(discord.ui.Modal):
    def __init__(self, user_id: int):
        super().__init__(title="SlimeQuest Registration")
        self.user_id = user_id

        self.character_name = discord.ui.InputText(
            label="Character Name",
            placeholder="Enter your character's name",
            required=True,
            max_length=32
        )

        self.gender = discord.ui.InputText(
            label="Gender",
            placeholder="Male, Female, or Other / Non-Binary",
            required=True,
            max_length=32
        )

        self.add_item(self.character_name)
        self.add_item(self.gender)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "This registration form does not belong to you.",
                ephemeral=True
            )
            return

        user_name = self.character_name.value.strip()
        g_content = self.gender.value.strip().lower()
        
        print(f"LOG: User {interaction.user.name} is attempting to register with name '{user_name}' and gender '{g_content}'.")

        if not user_name:
            await interaction.response.send_message(
                "ERROR: Character name cannot be empty.",
                ephemeral=True
            )
            return

        async with creation.sq_connection.execute(
            f"SELECT * FROM {creation.TABLE_USERS} WHERE name = ?",
            (user_name,)
        ) as db_cursor:
            result = await db_cursor.fetchone() is not None

        if result:
            await interaction.response.send_message(
                f"ERROR: Name {user_name} is already taken. Please use `/slimequest register` again.",
                ephemeral=True
            )
            return
        
        if not re.fullmatch(r"[A-Za-z0-9_]+", user_name):
            await interaction.response.send_message(
                "ERROR: Character name can only contain letters, numbers, and underscores. (A-Z, a-z, 0-9, _)",
                ephemeral=True
            )
            return
        
        if IsUsernameBad(user_name):
            await interaction.response.send_message(
                "ERROR: Character name contains inappropriate content. Please choose a different name.",
                ephemeral=True
            )
            return

        is_male = False
        non_binary_mode = False
        int_gender = 0

        if g_content in ["1", "male", "man", "men", "boy", "m"]:
            is_male = True
            int_gender = 0
        elif g_content in ["2", "female", "woman", "women", "girl", "f"]:
            is_male = False
            int_gender = 1
        elif g_content in ["3", "other", "non-binary", "nonbinary", "non binary", "nb", "n", "o"]:
            non_binary_mode = True
            int_gender = 2
        else:
            await interaction.response.send_message(
                "ERROR: Invalid gender input. Please use Male, Female, or Other / Non-Binary.",
                ephemeral=True
            )
            return

        true_name = GetName(is_male, non_binary_mode)

        await creation.sq_connection.execute(
            f"INSERT INTO {creation.TABLE_USERS} (id, name, true_name, gender) VALUES (?, ?, ?, ?)",
            (self.user_id, user_name, true_name, int_gender)
        )

        await creation.sq_connection.execute(
            f"INSERT INTO {creation.TABLE_CURRENCY} (id) VALUES (?)",
            (self.user_id,)
        )

        await creation.sq_connection.execute(
            f"INSERT INTO {creation.TABLE_STATS} (id) VALUES (?)",
            (self.user_id,)
        )

        await creation.sq_connection.commit()

        sq_online_users.add(self.user_id)

        await SQPutItemInCustomSlot(
            user_id=self.user_id,
            item_id=WOODEN_SWORD,
            slot=WEAPON,
            quantity=1
        )

        await SQPutItemInCustomSlot(
            user_id=self.user_id,
            item_id=WOODEN_SHIELD,
            slot=SHIELD,
            quantity=1
        )

        await SQPutItemInCustomSlot(
            user_id=self.user_id,
            item_id=LEATHER_HELMET,
            slot=HELMET,
            quantity=1
        )

        await SQPutItemInCustomSlot(
            user_id=self.user_id,
            item_id=LEATHER_CHESTPLATE,
            slot=CHESTPLATE,
            quantity=1
        )

        await SQPutItemInCustomSlot(
            user_id=self.user_id,
            item_id=LEATHER_LEGGINGS,
            slot=LEGGINGS,
            quantity=1
        )

        await SQPutItemInCustomSlot(
            user_id=self.user_id,
            item_id=LEATHER_BOOTS,
            slot=BOOTS,
            quantity=1
        )

        await interaction.response.send_message(
            f"Successfully registered user {user_name} with true name {true_name} and gender {int_gender}.",
            ephemeral=True
        )
        
@slimequest.command(name="register", description="TEMP: Registers you.")
async def register(ctx: discord.ApplicationContext):
    user_id = ctx.author.id

    if user_id in sq_online_users:
        await ctx.respond(
            "TEMP: ERROR: User is already online!",
            ephemeral=True
        )
        return

    if await SQUserExists(user_id):
        await ctx.respond(
            f"TEMP: ERROR: User {ctx.author.name} already exists in the database. Please use `/slimequest login` to log in.",
            ephemeral=True
        )
        return

    await ctx.send_modal(SQRegisterModal(user_id))