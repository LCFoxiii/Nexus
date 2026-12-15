from core.init_discord import *
from ..helpers.user_exists import *
from ..init.lore.names import *
from ..init.users.user import *
from general_helpers.username_filter import *
import re

class SQChangeModal(discord.ui.Modal):
    def __init__(self, user_id: int):
        super().__init__(title="Change Character Information")
        self.user_id = user_id

        self.character_name = discord.ui.InputText(
            label="New Character Name",
            placeholder="Enter your new character name",
            required=True,
            max_length=32
        )

        self.gender = discord.ui.InputText(
            label="New Gender",
            placeholder="Male, Female, or Other / Non-Binary",
            required=True,
            max_length=32
        )

        self.add_item(self.character_name)
        self.add_item(self.gender)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "This form does not belong to you.",
                ephemeral=True
            )
            return

        user_name = self.character_name.value.strip()
        g_content = self.gender.value.strip().lower()
        
        print(f"LOG: User {interaction.user.name} is attempting to change their character information to name '{user_name}' and gender '{g_content}'.")

        if not user_name:
            await interaction.response.send_message(
                "ERROR: Character name cannot be empty.",
                ephemeral=True
            )
            return

        if not await SQUserExists(self.user_id):
            await interaction.response.send_message(
                "ERROR: You don't have a SlimeQuest account.",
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

        async with creation.sq_connection.execute(
            f"SELECT * FROM {creation.TABLE_USERS} WHERE name = ? AND id != ?",
            (user_name, self.user_id)
        ) as db_cursor:
            result = await db_cursor.fetchone() is not None

        if result:
            await interaction.response.send_message(
                f"ERROR: Name {user_name} is already taken.",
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
            f"""
                UPDATE {creation.TABLE_USERS}
                SET name = ?, true_name = ?, gender = ?
                WHERE id = ?
            """,
            (user_name, true_name, int_gender, self.user_id)
        )

        await creation.sq_connection.commit()

        await interaction.response.send_message(
            f"Successfully changed your character information!\n\n"
            f"**New Name:** {user_name}\n"
            f"**New True Name:** {true_name}\n"
            f"**New Gender:** {['Male', 'Female', 'Other / Non-Binary'][int_gender]}",
            ephemeral=True
        )
        
@slimequest.command(name="change", description="Changes your character's information.")
async def change(ctx: discord.ApplicationContext):
    user_id = ctx.author.id

    if not await SQUserExists(user_id):
        await ctx.respond(
            "ERROR: You don't have a SlimeQuest account. Please use `/slimequest register` first.",
            ephemeral=True
        )
        return

    await ctx.send_modal(SQChangeModal(user_id))