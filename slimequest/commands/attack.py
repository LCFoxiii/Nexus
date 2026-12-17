
from core.init_discord import *

from ..helpers.user_exists import *
from ..helpers.slime_damage import *
from ..helpers.slimes import *
from ..helpers.adjust_to_percentage import *
from ..helpers.items import *
from ..helpers.put_in_inventory import *
from ..helpers.delays import *

from general_helpers.db_helpers import *

from ..init.database import creation

import random
import asyncio

from .inventory import *


# ---------------------------------------------------------- #
# a little bit of a sneak peek, but                          #
# in the future, everything will be combined into one.       #
# so, using commands for now is just a temporary thing.      #
#                                                            #
# later, there's going to be a "/slimequest play"            #
# command that will combine all of the commands into one.    #
# thus, the discord MMORPG can be played in one command.     #
#                                                            #
# but then again, that is going to be so far in the future   #
# that it might not even be worth mentioning.                #
# but, a thought is a thought.                               #
# ---------------------------------------------------------- #

# helper function
def Attack(adjustions, chances, player_health, slime_info):
    messages = []

    critical_chance = chances["critical"]
    d1f = random.uniform(0, 1)
    base_adjusted_damage = adjustions["player_damage"]

    if critical_chance > d1f:
        critical_damage = base_adjusted_damage * 2

        slime_info["health"] -= critical_damage

        messages.append(
            f"CRITICAL HIT! You dealt {critical_damage} damage to the slime!"
        )

    else:
        slime_info["health"] -= base_adjusted_damage

        messages.append(
            f"+{base_adjusted_damage} damage to the slime!"
        )

    # 25% chance to get splashed.
    d1f = random.uniform(0, 1)

    if d1f < 0.25:
        splash_damage = round(
            adjustions["slime_damage"] * (1 - chances["splash_reduction"])
        )

        player_health -= splash_damage

        messages.append(
            f"You were splashed! You took {splash_damage} damage. "
            f"Your health is now {player_health}."
        )

    return player_health, messages


class SQAttackUI(discord.ui.View):

    def __init__(self, slime_info, author, adjustions, slime_choice, battle_state, chances, player_health, slime_moveset):
        super().__init__()
        self.author = author

        self.slime_info = slime_info
        self.slime_choice = slime_choice

        self.battle_state = battle_state
        self.chances = chances
        self.slime_moveset = slime_moveset

        self.adjustions = adjustions

        self.player_health = player_health
        self.combat_log = "Choose your next action."

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("This is not your battle!", ephemeral=True)
            return False

        return True

    async def finish_turn(self, interaction, messages):
        self.combat_log = "\n".join(messages)
        await interaction.response.defer()
        self.stop()

    def choose_slime_move(self, player_move):
        if self.battle_state["slime_turn_count"] < 0:
            self.battle_state["slime_turn_count"] += 1
            return NOTHING

        d1f = random.uniform(0, 1)
        if self.chances["slime_intelligence"] > d1f:

            # move ordered in:
            # most to the least likely to drain the player's turn.
            if player_move == ATTACK:
                priorities = [PARRY, BLOCK, ATTACK, NOTHING]

            elif player_move == BLOCK:
                priorities = [NOTHING, BLOCK, PARRY, ATTACK]

            elif player_move == PARRY:
                priorities = [NOTHING, BLOCK, PARRY, ATTACK]

            for move in priorities:
                if move in self.slime_moveset:
                    return move

        # Unintelligent slime just picks randomly.
        return random.choice(self.slime_moveset)

    @discord.ui.button(label="Attack", row=0, style=discord.ButtonStyle.red)
    async def attack_button(self, button, interaction):

        messages = []

        self.slime_choice = self.choose_slime_move(ATTACK)

        if self.slime_choice == ATTACK:
            self.battle_state["slime_turn_count"] -= 1
            self.battle_state["player_turn_count"] -= 1

            messages.append("The slime prepares to attack!")

        elif self.slime_choice == BLOCK:
            d1f = random.uniform(0, 1)

            if self.chances["block_penetration"] > d1f:
                self.player_health, attack_messages = Attack(
                    self.adjustions,
                    self.chances,
                    self.player_health,
                    self.slime_info
                )

                messages.extend(attack_messages)
                messages.append("You penetrated the slime's block!")

            else:
                self.battle_state["player_turn_count"] -= 1
                messages.append("The slime blocked your attack! -1 turn.")

        elif self.slime_choice == PARRY:
            self.battle_state["player_turn_count"] -= 2
            messages.append("The slime parried your attack! -2 turns.")

        elif self.slime_choice == NOTHING:
            self.player_health, attack_messages = Attack(
                self.adjustions,
                self.chances,
                self.player_health,
                self.slime_info
            )

            messages.extend(attack_messages)

        await self.finish_turn(interaction, messages)

    @discord.ui.button(label="Defend", row=0, style=discord.ButtonStyle.green)
    async def defend_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        messages = []

        self.slime_choice = self.choose_slime_move(BLOCK)

        if self.slime_choice == ATTACK:
            d1f = random.uniform(0, 1)

            if self.chances["block_penetration"] > d1f:
                damage = round(self.adjustions["slime_damage"] / 1.5)
                self.player_health -= damage

                messages.append("The slime penetrated your block!")
                messages.append(
                    f"You took {damage} damage. Your health is now {self.player_health}."
                )

                await self.finish_turn(interaction, messages)
                return

            messages.append("You defended against the slime's attack. No damage dealt. -1 turn for slime.")
            self.battle_state["slime_turn_count"] -= 1

        elif self.slime_choice == BLOCK:
            messages.append("Both defended. No damage dealt. -1 turn for both.")

            self.battle_state["slime_turn_count"] -= 1
            self.battle_state["player_turn_count"] -= 1

        elif self.slime_choice == PARRY:
            messages.append("You defended, slime parried. No damage dealt. -1 turn for both.")

            self.battle_state["slime_turn_count"] -= 1
            self.battle_state["player_turn_count"] -= 1

        else:
            messages.append("You defended, slime did nothing. -1 turn.")

            self.battle_state["player_turn_count"] -= 1

        await self.finish_turn(interaction, messages)

    @discord.ui.button(label="Parry", row=0, style=discord.ButtonStyle.blurple)
    async def parry_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        d1f = random.uniform(0, 1)
        parry_chance = self.chances["parry"]

        messages = []

        self.slime_choice = self.choose_slime_move(PARRY)

        if parry_chance > d1f:
            messages.append("You failed to parry. -1 turn.")

            self.battle_state["player_turn_count"] -= 1

            await self.finish_turn(interaction, messages)
            return

        if self.slime_choice == ATTACK:
            messages.append("You parried the slime's attack. No damage dealt. -2 turns for slime.")

            self.battle_state["slime_turn_count"] -= 2

        elif self.slime_choice == BLOCK:
            messages.append("You parried, slime blocked. No damage dealt. -1 turn.")

            self.battle_state["player_turn_count"] -= 1

        elif self.slime_choice == PARRY:
            messages.append("Both parried. No damage dealt. -1 turn for both.")

            self.battle_state["slime_turn_count"] -= 1
            self.battle_state["player_turn_count"] -= 1

        else:
            messages.append("You parried, slime did nothing. -1 turn.")

            self.battle_state["player_turn_count"] -= 1

        await self.finish_turn(interaction, messages)

    @discord.ui.button(label="Run", row=0, style=discord.ButtonStyle.blurple)
    async def run_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        d1f = random.uniform(0, 1)
        escape_chance = self.chances["escape"]

        if escape_chance > d1f:
            self.battle_state["is_running"] = True

            messages = ["You successfully escaped from the slime!"]

        else:
            self.battle_state["player_turn_count"] -= 1

            messages = ["You failed to escape from the slime! -1 turn."]

        await self.finish_turn(interaction, messages)

    @discord.ui.button(label="Inventory", row=1, style=discord.ButtonStyle.gray)
    async def inventory_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        ctx = await bot.get_application_context(interaction)

        await inventory(ctx=ctx)

        await interaction.followup.send(
            "You opened your inventory. -1 turn.",
            ephemeral=True,
            delete_after=MESSAGE_DELETE_DELAY
        )

        self.battle_state["player_turn_count"] -= 1
        self.combat_log = "You opened your inventory. -1 turn."
        self.stop()


@slimequest.command(name="attack", description="TEMP: Creates a slime and put you in a simulated battle with it.")
async def attack(ctx: discord.ApplicationContext):
    await ctx.defer()

    if await SQUserExistsMessage(ctx):
        return

    random_slime = random.choice(list(slime_entries.keys()))

    author = ctx.author
    user_id = author.id

    # this should fix the bug where the slime's health is not reset after the battle.
    slime_info_ = slime_entries[random_slime]
    slime_info = slime_info_.copy()

    battle_states = {
        "player_turn_count": 0,
        "slime_turn_count": 0,
        "is_running": False
    }

    slime_name = slime_info["name"]
    slime_description = slime_info["description"]
    slime_damage = slime_info["damage"]
    slime_defense = slime_info["defense"]
    slime_speed = slime_info["speed"]
    slime_penetration = slime_info["penetration"]

    # fancy slime stuff
    slime_moveset = slime_info["moveset"] # think of this as the slime's "personality".
    guaranteed_loot = slime_info["guaranteed_loot"]
    randomized_loot = slime_info["possible_loot"]
    slime_intelligence = slime_info["intelligence"]

    # fancy inventory stuff
    shield_defense_boost = 0
    helmet_defense_boost = 0
    chestplate_defense_boost = 0
    leggings_defense_boost = 0
    boots_defense_boost = 0

    shield_splash_protection = 0
    helmet_splash_protection = 0
    chestplate_splash_protection = 0
    leggings_splash_protection = 0
    boots_splash_protection = 0

    for equipment_slot in [SHIELD, HELMET, CHESTPLATE, LEGGINGS, BOOTS]:
        async with creation.sq_connection.execute(
            f"""
                SELECT {creation.ID_NAME_ITEM}
                FROM {creation.TABLE_INVENTORY}
                WHERE {creation.ID_NAME} = ? AND slot = ?
            """,
            (user_id, equipment_slot)
        ) as db_cursor:
            equipment = await db_cursor.fetchone()

        if not equipment:
            continue

        equipment_id = equipment[0]
        equipment_info = items_dict[equipment_id]

        defense_boost = equipment_info["stats"]["defense_boost"]
        splash_protection = equipment_info["stats"]["slime_splash_protection"]

        if equipment_slot == SHIELD:
            shield_defense_boost = defense_boost
            shield_splash_protection = splash_protection

        elif equipment_slot == HELMET:
            helmet_defense_boost = defense_boost
            helmet_splash_protection = splash_protection

        elif equipment_slot == CHESTPLATE:
            chestplate_defense_boost = defense_boost
            chestplate_splash_protection = splash_protection

        elif equipment_slot == LEGGINGS:
            leggings_defense_boost = defense_boost
            leggings_splash_protection = splash_protection

        elif equipment_slot == BOOTS:
            boots_defense_boost = defense_boost
            boots_splash_protection = splash_protection

    async with creation.sq_connection.execute(
        f"""
            SELECT {creation.ID_NAME_ITEM}
            FROM {creation.TABLE_INVENTORY}
            WHERE {creation.ID_NAME} = ? AND slot = ?
        """,
        (user_id, WEAPON)
    ) as db_cursor:
        weapon = await db_cursor.fetchone()

    equipped_weapon = weapon[0] if weapon else None
    weapon_info = items_dict[equipped_weapon] if equipped_weapon else None
    weapon_damage_boost = weapon_info["stats"]["damage_boost"] if weapon_info else 0
    weapon_block_penetration = weapon_info["stats"]["block_penetration"] if weapon_info else 0

    combined_defense_boost = shield_defense_boost + helmet_defense_boost + chestplate_defense_boost + leggings_defense_boost + boots_defense_boost
    combined_splash_protection = shield_splash_protection + helmet_splash_protection + chestplate_splash_protection + leggings_splash_protection + boots_splash_protection

    player_base_damage, player_defense, player_health, player_speed, player_dexterity, crit_chance = await DBGrab(
        user_id,
        creation.TABLE_STATS,
        ["damage", "defense", "health", "speed", "dexterity", "critical_chance"],
        creation.ID_NAME,
        creation.sq_connection
    )

    adjustions = {
        "player_damage": SQGetDamage(slime_defense, player_base_damage + weapon_damage_boost),
        "slime_damage": SQGetDamage(player_defense + combined_defense_boost, slime_damage),
    }

    chances = {
        "escape": SQAdjustToPercentage(player_speed, slime_speed, 100),
        "critical": SQAdjustToPercentage(player_dexterity + crit_chance, slime_speed, 200),
        "parry": SQAdjustToPercentage(player_dexterity, 0, 100),
        "splash_reduction": SQAdjustToPercentage(combined_splash_protection, 0, 500),
        "block_penetration": SQAdjustToPercentage(weapon_block_penetration, 0, 100),
        "slime_penetration": SQAdjustToPercentage(slime_penetration, player_dexterity + shield_defense_boost, 200),
        "slime_intelligence": SQAdjustToPercentage(slime_intelligence, 0, 100)
    }

    embed = discord.Embed(
        title=slime_name,
        description=slime_description,
        color=discord.Color.blue()
    )

    embed.add_field(name="Slime Health", value=f"{slime_info['health']}", inline=True)
    embed.add_field(name="Your Health", value=f"{player_health}", inline=True)
    embed.add_field(name="Your turn(s)", value=f"{battle_states['player_turn_count']}", inline=True)
    embed.add_field(name="Slime turn(s)", value=f"{battle_states['slime_turn_count']}", inline=True)
    embed.add_field(name="Battle Log", value="Choose your next action.", inline=False)

    fight_msg = await ctx.respond(
        f"You encountered a {slime_name}!",
        embed=embed
    )

    while True:
        await asyncio.sleep(ASYNCIO_SLEEP_DELAY)

        if slime_info["health"] <= 0:
            rewards_message: str = ""

            currency_rewards = slime_info["rewards"]["currency"]
            stats_rewards = slime_info["rewards"]["stats"]

            if currency_rewards:
                for key, coins in currency_rewards.items():
                    await DBIncrement(user_id, creation.TABLE_CURRENCY, key, coins, creation.ID_NAME, creation.sq_connection)
                    rewards_message += f"+{coins} {str(key).replace('_', ' ').title()}!\n"

            if stats_rewards:
                for key, value in stats_rewards.items():
                    await DBIncrement(user_id, creation.TABLE_STATS, key, value, creation.ID_NAME, creation.sq_connection)
                    rewards_message += f"+{value} {str(key).replace('_', ' ').title()}!\n"

            # inventory rewards
            for item_id, quantity in guaranteed_loot.items():
                await SQPutItemInInventory(user_id, item_id, quantity)
                rewards_message += f"+{quantity} {items_dict[item_id]['name']}!\n"

            for item_id, (max_quantity, chance) in randomized_loot.items():
                d1f = random.uniform(0, 1)

                if chance > d1f:
                    quantity = random.randint(1, max_quantity)
                    await SQPutItemInInventory(user_id, item_id, quantity)
                    rewards_message += f"+{quantity} {items_dict[item_id]['name']}!\n"

            embed.color = discord.Color.green()
            embed.description = f"{slime_description}\n\nYou defeated the {slime_name}!"
            embed.set_field_at(0, name="Slime Health", value="0", inline=True)
            embed.set_field_at(1, name="Your Health", value=f"{player_health}", inline=True)
            embed.set_field_at(4, name="Battle Log", value="Victory!", inline=False)

            if rewards_message:
                embed.add_field(name="Rewards", value=rewards_message, inline=False)

            await fight_msg.edit(
                content=None,
                embed=embed,
                view=None
            )
            break

        if player_health <= 0:
            player_health = 0

            embed.color = discord.Color.red()
            embed.description = f"{slime_description}\n\nYou were defeated by the {slime_name}!"
            embed.set_field_at(1, name="Your Health", value="0", inline=True)
            embed.set_field_at(4, name="Battle Log", value="Defeat!", inline=False)

            await fight_msg.edit(
                content=None,
                embed=embed,
                view=None
            )
            break

        if battle_states["is_running"]:
            embed.color = discord.Color.orange()
            embed.description = f"{slime_description}\n\nYou ran away from the {slime_name}!"
            embed.set_field_at(1, name="Your Health", value=f"{player_health}", inline=True)
            embed.set_field_at(4, name="Battle Log", value="You escaped successfully.", inline=False)

            await fight_msg.edit(
                content=None,
                embed=embed,
                view=None
            )
            break

        # This should make the slime attack the player until the player has turns again.
        if battle_states["player_turn_count"] < 0:
            player_health -= adjustions["slime_damage"]
            battle_states["player_turn_count"] += 1

            embed.set_field_at(
                1,
                name="Your Health",
                value=f"{player_health}",
                inline=True
            )
            embed.set_field_at(
                2,
                name="Your turn(s)",
                value=f"{battle_states['player_turn_count']}",
                inline=True
            )
            attack_line = (
                f"The {slime_name} attacked you for {adjustions['slime_damage']} damage! "
                f"Your health is now {player_health}."
            )

            embed.set_field_at(
                4,
                name="Battle Log",
                value=f"{embed.fields[4].value}\n{attack_line}"[-1024:],
                inline=False
            )

            await fight_msg.edit(
                embed=embed,
                view=None
            )

            continue

        slime_choice = NOTHING
        battle_view = SQAttackUI(
            slime_info,
            author,
            adjustions,
            slime_choice,
            battle_states,
            chances,
            player_health,
            slime_moveset
        )

        await fight_msg.edit(embed=embed, view=battle_view)
        await battle_view.wait()

        player_health = battle_view.player_health

        embed.set_field_at(0, name="Slime Health", value=f"{slime_info['health']}", inline=True)
        embed.set_field_at(1, name="Your Health", value=f"{player_health}", inline=True)
        embed.set_field_at(2, name="Your turn(s)", value=f"{battle_states['player_turn_count']}", inline=True)
        embed.set_field_at(3, name="Slime turn(s)", value=f"{battle_states['slime_turn_count']}", inline=True)
        embed.set_field_at(4, name="Battle Log", value=battle_view.combat_log[:1024], inline=False)

    # Update the player's health in the database after the battle.
    await DBUpdate(user_id, creation.TABLE_STATS, {"health": player_health}, creation.ID_NAME, creation.sq_connection)
