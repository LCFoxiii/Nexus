from ..helpers.delays import *
from ..helpers.user_exists import *
from ..helpers.put_in_inventory import *
from ..helpers.inventory_helpers import *

from general_helpers.embed_helpers import *
from general_helpers.find_user import *

import re
import asyncio

class SQGotoModal(discord.ui.Modal):
    def __init__(self, view):
        super().__init__(title="Goto Inventory Slot")
        self.view = view

        self.category = discord.ui.InputText(
            label="Category Name",
            placeholder="e.g. weapon",
            required=True,
            max_length=32
        )

        self.place_number = discord.ui.InputText(
            label="Place Number",
            placeholder="e.g. 1",
            required=True,
            max_length=10
        )

        self.add_item(self.category)
        self.add_item(self.place_number)

    async def callback(self, interaction: discord.Interaction):
        category = self.category.value.strip().lower()
        place_number = self.place_number.value.strip()
        
        print(f"LOG: User {interaction.user.name} is attempting to go to category '{category}' and place number '{place_number}'.")

        if not re.fullmatch(r"[a-z]+", category) or not re.fullmatch(r"[1-9]\d*", place_number):
            await interaction.response.send_message(
                "Invalid category or place number.",
                ephemeral=True
            )
            return

        cat_slot = int(place_number)
        cursor_index = SQResolveInventoryCursorIndex(category, cat_slot)

        if cursor_index is None:
            await interaction.response.send_message(
                "That category or slot does not exist.",
                ephemeral=True
            )
            return

        self.view.cursor_position = cursor_index
        inventory_items = await SQGetInventoryItems(self.view.author.id)
        await self.view.refresh_inventory_message(inventory_items)

        await interaction.response.send_message(
            f"Moved cursor to {category}:{cat_slot}.",
            ephemeral=True
        )

class SQThrowModal(discord.ui.Modal):
    def __init__(self, view):
        super().__init__(title="Throw Away Item")
        self.view = view

        self.amount = discord.ui.InputText(
            label="Amount",
            placeholder="Enter how many items to throw away",
            required=True,
            max_length=10
        )

        self.add_item(self.amount)

    async def callback(self, interaction: discord.Interaction):
        encoded = self.amount.value.strip()

        match = re.fullmatch(r"([1-9]\d*)", encoded)
        print(f"LOG: User {interaction.user.name} is attempting to throw away {encoded} items.")
        if not match:
            await interaction.response.send_message(
                "Invalid format. Please enter a positive integer.",
                ephemeral=True
            )
            return

        amount = int(match.group(1))
        confirmation = SQThrowItemConfirmation(self.view.author, None)

        await interaction.response.send_message(
            f"Are you sure you want to throw away {amount} of this item?",
            view=confirmation,
            ephemeral=True
        )

        await confirmation.wait()

        if not hasattr(self.view, "slot_entries") or not self.view.slot_entries:
            await interaction.followup.send(
                "This item is no longer available to throw away.",
                ephemeral=True
            )
            self.view.stop()
            return

        if confirmation.confirmation:
            selected_slot = self.view.slot_entries[self.view.cursor_position]
            await SQDeleteItem(self.view.author.id, selected_slot["slot"], amount)
            await interaction.followup.send(
                f"Successfully threw away {amount} of the item.",
                ephemeral=True
            )
        else:
            await interaction.followup.send(
                "Item throw canceled.",
                ephemeral=True
            )

        self.view.stop()
        
class SQQuickSellModal(discord.ui.Modal):
    def __init__(self, view):
        super().__init__(title="Quick Sell")
        self.view = view

        self.amount = discord.ui.InputText(
            label="Amount",
            placeholder="Enter how many items to sell",
            required=True,
            max_length=10
        )

        self.add_item(self.amount)

    async def callback(self, interaction: discord.Interaction):
        selected_slot = self.view.slot_entries[self.view.cursor_position]
        item_id = selected_slot["item_id"]
        values = items_dict[item_id]["values"]
        user_id = self.view.author.id

        match = re.fullmatch(r"([1-9]\d*)", self.amount.value.strip())
        
        print(f"LOG: User {interaction.user.name} is attempting to sell {self.amount.value.strip()} of item ID {item_id}.")
        if not match:
            await interaction.response.send_message(
                "Invalid format. Please enter a positive integer.",
                ephemeral=True
            )
            return

        amount = int(match.group(1))

        coins = []
        for value_type, value_amount in values.items():
            if value_amount is not None:
                coins.append(value_amount * amount)
            else:
                coins.append(0)

        await SQSellItem(user_id, selected_slot["slot"], amount, coins)

        await interaction.response.send_message(
            f"Successfully sold {amount} of the item for {coins[0]} copper, {coins[1]} silver, and {coins[2]} gold.",
            ephemeral=True
        )

        self.view.stop()

class SQThrowItemConfirmation(discord.ui.View):
    def __init__(self, author, confirmation):
        super().__init__()
        self.author = author
        self.confirmation = confirmation
        
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("This is not your inventory!", ephemeral=True)
            return False
        return True
    
    @discord.ui.button(label="Throw", style=discord.ButtonStyle.danger)
    async def confirm_swap(self, button: discord.ui.Button, interaction: discord.Interaction):
        self.confirmation = True
        await interaction.response.defer()
        self.stop()
            
    @discord.ui.button(label="Keep", style=discord.ButtonStyle.success)
    async def cancel(self, button: discord.ui.Button, interaction: discord.Interaction):
        self.confirmation = False
        await interaction.response.defer()
        self.stop()

class SQInventorySwapItemsConfirmation(discord.ui.View):
    def __init__(self, author):
        super().__init__()
        self.author = author
        self.result = None
        
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("This is not your inventory!", ephemeral=True)
            return False
        return True
    
    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.success)
    async def confirm_swap(self, button: discord.ui.Button, interaction: discord.Interaction):
        self.result = True
        await interaction.response.defer()
        self.stop()
        
    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger)
    async def cancel(self, button: discord.ui.Button, interaction: discord.Interaction):
        self.result = False
        await interaction.response.defer()
        self.stop()

class SQInventoryInspectEntries(discord.ui.View):
    def __init__(self, author, exit_loop, slot_entries, cursor_position):
        super().__init__()
        self.author = author
        self.exit_loop = exit_loop
        self.slot_entries = slot_entries
        self.cursor_position = cursor_position
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("This is not your inventory!", ephemeral=True)
            return False
        return True
    
    @discord.ui.button(label="Use", style=discord.ButtonStyle.success)
    async def use(self, button: discord.ui.Button, interaction: discord.Interaction):
        cursor_index = self.cursor_position
        item = self.slot_entries[cursor_index]
        item_id = item["item_id"]
        
        item_slot = item["slot"]
        item_name = SQStatToString(items_dict[item_id]["name"])

        # TODO: Implement Use actions.
        # I rhink this should be self explanatory.
        if button.label == "Equip":
            item_type = items_dict[item_id]["item_type"]
            armor_subtype = items_dict[item_id]["armor_subtype"]
            
            # this is guaranteed to be not None.
            special_slot = SQGetSpecialSlotFromType(item_type, armor_subtype)
            equip_item = self.slot_entries[special_slot]
            
            if SQInventorySlotHasNoItems(equip_item):
                await SQMoveItemToEmptySlot(self.author.id, item_slot, special_slot)
                button.disabled = True
                self.exit_loop = True
            else:
                await SQSwap(self.author.id, item_id, equip_item["item_id"], item_slot, special_slot)

            await interaction.message.edit(view=self)
            await interaction.response.send_message(f"Equipped {item_name}.", ephemeral=True)
        
        elif button.label == "Unequip":
            empty_slot = await SQFindFirstEmptySlot(self.author.id)
            
            if empty_slot is None:
                await interaction.response.send_message("No empty slot available to unequip the item. Throw out some items to make space.", ephemeral=True)
                self.stop()
                return
                
            await SQMoveItemToEmptySlot(self.author.id, item_slot, empty_slot)
            
            button.disabled = True
            self.exit_loop = True
            await interaction.message.edit(view=self)
            await interaction.response.send_message(f"Unequipped {item_name}.", ephemeral=True)
        
        elif button.label == "Use":
            # TODO: this is easy to figure out, but not the time to do it.
            # Since I don't have any consumable items yet, I will leave this for later.
            
            pass
        
        await interaction.response.edit_message(view=self)
        self.stop()
    
    @discord.ui.button(label="Throw", style=discord.ButtonStyle.danger)
    async def throw(self, button: discord.ui.Button, interaction: discord.Interaction):
        await interaction.response.send_modal(SQThrowModal(self))
        
    @discord.ui.button(label="Quick Sell", style=discord.ButtonStyle.success)
    async def quick_sell(self, button: discord.ui.Button, interaction: discord.Interaction):
        await interaction.response.send_modal(SQQuickSellModal(self))
        
    @discord.ui.button(label="Exit", style=discord.ButtonStyle.danger)
    async def exit_loop(self, button: discord.ui.Button, interaction: discord.Interaction):
        await interaction.response.send_message("Exiting item inspection.", ephemeral=True)
        self.exit_loop = True
        self.stop()

class SQInventoryMainUI(discord.ui.View):
    def __init__(self, author, exit_main_loop, main_msg, slot_entries, cursor_position, move_entries):
        super().__init__()
        self.author = author
        self.exit_main_loop = exit_main_loop
        self.main_msg = main_msg
        self.slot_entries = slot_entries
        self.cursor_position = cursor_position
        self.move_entries = move_entries
        
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("This is not your inventory!", ephemeral=True)
            return False
        return True

    async def refresh_inventory_message(self, inventory_items):
        embed, sections, slot_entries = SQBuildInventoryState(self.author.name, inventory_items, self.cursor_position)
        self.slot_entries = slot_entries
        await self.main_msg.edit(embed=embed, view=self)
        return embed, sections, slot_entries

    def configure_inspect_use_button(self, button: discord.ui.Button, item_id: int, cursor_index: int):
        item_type = items_dict[item_id]["item_type"]

        if item_type in [WEAPON_ITEM, SHIELD_ITEM, ARMOR_ITEM]:
            if cursor_index in [HELMET, CHESTPLATE, LEGGINGS, BOOTS, WEAPON, SHIELD]:
                button.label = "Unequip"
                button.style = discord.ButtonStyle.danger
            else:
                button.label = "Equip"
                button.style = discord.ButtonStyle.success
        else:
            button.label = "Use"
            button.style = discord.ButtonStyle.success
            
        button.disabled = False
    
    @discord.ui.button(label="Goto", style=discord.ButtonStyle.success)
    async def goto_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        await interaction.response.send_modal(SQGotoModal(self))
    
    @discord.ui.button(label="Move", style=discord.ButtonStyle.secondary)
    async def move_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        selected_slot = self.slot_entries[self.cursor_position]
        
        if (self.move_entries["move_counter"] == 0):
            if SQInventorySlotHasNoItems(selected_slot):
                await interaction.response.send_message("Select a slot with an item first.", ephemeral=True)
                self.stop()
                return

            self.move_entries["move_list"][0] = selected_slot
            self.move_entries["move_counter"] = 1
            await interaction.response.send_message("Please select the destination slot to move the item to.", ephemeral=True)

        elif (self.move_entries["move_counter"] == 1):
            self.move_entries["move_list"][1] = selected_slot
            self.move_entries["move_counter"] = 0
            
            from_slot = self.move_entries["move_list"][0]
            to_slot = self.move_entries["move_list"][1]
            
            if (from_slot["slot"] == to_slot["slot"]):
                await interaction.response.send_message("Cannot move to the same slot.", ephemeral=True)
                self.stop()
                return
            
            if SQInventorySlotHasNoItems(from_slot) and SQInventorySlotHasNoItems(to_slot):
                await interaction.response.send_message("Both slots are empty. Cannot move.", ephemeral=True)

            elif SQInventorySlotHasNoItems(from_slot) or SQInventorySlotHasNoItems(to_slot):
                source_slot = from_slot if not SQInventorySlotHasNoItems(from_slot) else to_slot
                target_slot = to_slot if source_slot is from_slot else from_slot

                await SQMoveItemToEmptySlot(self.author.id, source_slot["slot"], target_slot["slot"])
                await interaction.response.send_message("Item moved successfully.", ephemeral=True)
                inventory_items = await SQGetInventoryItems(self.author.id)
                await self.refresh_inventory_message(inventory_items)

            else:
                confirm_view = SQInventorySwapItemsConfirmation(self.author)
                await interaction.response.send_message(f"Swap {from_slot['display_name']} with {to_slot['display_name']}?", view=confirm_view, ephemeral=True)
                await confirm_view.wait()

                if confirm_view.result:
                    result_swap, reason = await SQSwap(
                        self.author.id,
                        from_slot["item_id"],
                        to_slot["item_id"],
                        from_slot["slot"],
                        to_slot["slot"],
                    )

                    await interaction.followup.send(
                        reason if not result_swap else "Items swapped successfully.",
                        ephemeral=True,
                    )
                    inventory_items = await SQGetInventoryItems(self.author.id)
                    await self.refresh_inventory_message(inventory_items)
                else:
                    await interaction.followup.send("Item swap canceled.", ephemeral=True)
                
        self.stop()
    
    @discord.ui.button(label="Inspect", style=discord.ButtonStyle.secondary)
    async def inspect_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        exit_loop = False
        
        if not self.slot_entries:
            await interaction.response.send_message("No item selected.", ephemeral=True)
            self.stop()
            return

        selected_slot = self.slot_entries[self.cursor_position]
        selected_item_id = selected_slot["item_id"]

        if SQInventorySlotHasNoItems(selected_slot):
            await interaction.response.send_message("That slot is empty.", ephemeral=True)
            self.stop()
            return

        embed = await EmbedPrep(await FindUserByID(interaction.user.id), f"{items_dict[selected_item_id]['name']} - Inspection", items_dict[selected_item_id]['description'])
        
        # TODO: Add more detailed inspection info
        # only asset image left, i guess i'll ask someone to make a few assets for the items.
        
        item = items_dict[selected_item_id]
        quantity = selected_slot["quantity"]
        
        values    = item["values"]
        rarity    = SQStatToString(item["rarity"])
        max_stack = item["max_stack"]
        stats     = item["stats"]
        
        stack_string = f"{quantity}/{max_stack}" if max_stack > 1 else "Not stackable"
        
        value_strings = []
        for value_type, value_amount in values.items():
            if value_amount is not None:
                value_strings.append(f"{SQStatToString(value_type)}: {value_amount}")
            
        stats_strings = []
        for stat_type, stat_amount in stats.items():
            if stat_amount is not None:
                stats_strings.append(f"{SQStatToString(stat_type)}: {stat_amount}")
        
        embed.add_field(name="Rarity", value=rarity, inline=True)
        embed.add_field(name="Price", value="\n".join(value_strings) if value_strings else "Unsellable.", inline=True)
        embed.add_field(name="Stack Size", value=stack_string, inline=True)
        embed.add_field(name="Stats", value="\n".join(stats_strings) if stats_strings else "No useful stats available.", inline=True)

        while not exit_loop:
            await asyncio.sleep(ASYNCIO_SLEEP_DELAY)

            inspect_view = SQInventoryInspectEntries(
                self.author,
                exit_loop,
                self.slot_entries,
                self.cursor_position,
            )
            
            self.configure_inspect_use_button(
                inspect_view.use,
                selected_item_id,
                selected_slot["slot"],
            )
            
            if SQInventorySlotHasNoItems(selected_slot):
                inspect_view.use.disabled = True
            
            if not IsItemSellable(selected_item_id):
                inspect_view.quick_sell.disabled = True
                inspect_view.quick_sell.label = "Not Sellable"
                inspect_view.quick_sell.style = discord.ButtonStyle.gray
            
            if not stats_strings:
                inspect_view.use.disabled = True
                inspect_view.use.label = "Unusable"
                inspect_view.use.style = discord.ButtonStyle.gray
            
            await self.main_msg.edit(embed=embed, view=inspect_view)
            await inspect_view.wait()

            exit_loop = inspect_view.exit_loop
        
        self.stop()
        
    @discord.ui.button(label="Exit", style=discord.ButtonStyle.danger)
    async def exit_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        await interaction.response.send_message("Exiting inventory.", ephemeral=True)
        self.exit_main_loop = True
        self.stop()

@slimequest.command(name="inventory", description="View your inventory.")
async def inventory(ctx: discord.ApplicationContext):
    if await SQUserExistsMessage(ctx):
        return

    user_id = ctx.author.id
    exit_main_loop = False
    main_msg = await ctx.respond("Please wait.")
    cursor_position = 0
    inventory_items = await SQGetInventoryItems(user_id)

    embed, sections, slot_entries = SQBuildInventoryState(ctx.author.name, inventory_items, cursor_position)
    embed.color = discord.Color(await GetDominantRGB(ctx.author))
    embed.set_footer(text="Made with 💜 by the Nexus team")
    
    if slot_entries:
        cursor_position %= len(slot_entries)

    move_entries = {
        "move_list": [None, None],  # [from_slot, to_slot]
        "move_counter": 0
    }

    while True:
        if exit_main_loop:
            break

        await asyncio.sleep(ASYNCIO_SLEEP_DELAY)

        inventory_items = await SQGetInventoryItems(user_id)

        embed, sections, slot_entries = SQBuildInventoryState(ctx.author.name, inventory_items, cursor_position)
        embed.color = discord.Color(await GetDominantRGB(ctx.author))
        embed.set_footer(text="Made with 💜 by the Nexus team")
        
        if slot_entries:
            cursor_position %= len(slot_entries)

        inventory_view = SQInventoryMainUI(ctx.author, exit_main_loop, main_msg, slot_entries, cursor_position, move_entries)

        await main_msg.edit(embed=embed, view=inventory_view)
        await inventory_view.wait()

        cursor_position = inventory_view.cursor_position
        exit_main_loop = inventory_view.exit_main_loop

    await main_msg.edit(content="Exited inventory.", embed=None, view=None, delete_after=MESSAGE_DELETE_DELAY)