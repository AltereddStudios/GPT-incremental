# variables + imports
import base64
import json
import os
import subprocess
import time
import threading
import zlib

from prompt_toolkit import PromptSession
from prompt_toolkit.application import Application
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.styles import Style

money = 100.0
total_earned = 100.0

daily_users = 1
processing_power = 1

daily_users_cost = 15
processing_power_cost = 20

daily_users_level = 1
processing_power_level = 1

cost_multiplier = 1.25

ai_name = " "

ai_optimisation_cost = 180
ai_optimisation_level = 0
ai_optimisation_unlocked = False

viral_marketing_cost = 220
viral_marketing_level = 0
viral_marketing_unlocked = False

hardware_expansion_cost = 260
hardware_expansion_level = 0
hardware_expansion_unlocked = False

tier2_unlock_cost = 250
tier2_cost_multiplier = 1.4

# rebirthing
model_version = 0
release_base_cost = 5000
release_pending = False

running = True

# thread locking on money to remove purchase interference
money_lock = threading.Lock()

message = ""


# game calculations
def calculate_income():
    base_income = (
        0.3
        * (daily_users ** 0.8)
        * (processing_power ** 0.8)
    )

    optimisation_multiplier = 1 + (0.15 * ai_optimisation_level)
    release_multiplier = 1 + (0.2 * model_version)

    return base_income * optimisation_multiplier * release_multiplier


def get_release_cost():
    return release_base_cost * (3 ** model_version)


def money_update():
    global money, total_earned

    interval = 0.08
    next_update = time.monotonic() + interval

    while running:
        delay = next_update - time.monotonic()

        if delay > 0:
            time.sleep(delay)

        if not running:
            break

        with money_lock:
            earned = calculate_income() * interval

            money += earned
            total_earned += earned

        next_update += interval

# purchasing upgrades
def purchase_upgrade(upgrade_type):
    global money
    global daily_users, processing_power
    global daily_users_level, processing_power_level
    global daily_users_cost, processing_power_cost
    global ai_optimisation_cost, ai_optimisation_level
    global ai_optimisation_unlocked
    global viral_marketing_cost, viral_marketing_level
    global viral_marketing_unlocked
    global hardware_expansion_cost, hardware_expansion_level
    global hardware_expansion_unlocked
    global model_version, release_pending
    global message

    with money_lock:
        if upgrade_type != "release":
            release_pending = False

        if upgrade_type == "processing":
            cost = processing_power_cost

            if money >= cost:
                money -= cost
                processing_power += 1
                processing_power_level += 1

                processing_power_cost = round(cost * cost_multiplier)

                message = "Processing power upgraded!"
            else:
                message = "Insufficient funds!"

        elif upgrade_type == "users":
            cost = daily_users_cost

            if money >= cost:
                money -= cost
                daily_users += 1
                daily_users_level += 1

                daily_users_cost = round(cost * cost_multiplier)

                message = "Daily users upgraded!"
            else:
                message = "Insufficient funds!"

        elif upgrade_type == "optimisation":

            if not ai_optimisation_unlocked:

                if processing_power_level < 10:
                    message = "Requires processing power level 10!"

                elif money >= tier2_unlock_cost:
                    money -= tier2_unlock_cost
                    ai_optimisation_unlocked = True
                    message = "Automatic make no mistakes prompting unlocked!"

                else:
                    message = "You need $250 to unlock this upgrade!"

            elif money >= ai_optimisation_cost:
                money -= ai_optimisation_cost
                ai_optimisation_level += 1

                ai_optimisation_cost = round(
                    ai_optimisation_cost * tier2_cost_multiplier
                )

                message = "Automatic make no mistakes prompting upgraded!"
            else:
                message = "Insufficient funds!"

        elif upgrade_type == "marketing":

            if not viral_marketing_unlocked:

                if daily_users_level < 10:
                    message = "Requires daily users level 10!"

                elif money >= tier2_unlock_cost:
                    money -= tier2_unlock_cost
                    viral_marketing_unlocked = True
                    message = "Feed the marketing team unlocked!"

                else:
                    message = "You need $250 to unlock this upgrade!"

            elif money >= viral_marketing_cost:
                money -= viral_marketing_cost
                viral_marketing_level += 1
                daily_users += 5

                viral_marketing_cost = round(
                    viral_marketing_cost * tier2_cost_multiplier
                )

                message = "Feed the marketing team upgraded!"
            else:
                message = "Insufficient funds!"

        elif upgrade_type == "hardware":

            if not hardware_expansion_unlocked:

                if daily_users_level < 10 or processing_power_level < 10:
                    message = "Requires both base upgrades at level 10!"

                elif money >= tier2_unlock_cost:
                    money -= tier2_unlock_cost
                    hardware_expansion_unlocked = True
                    message = "Worsen the ram/gpu crisis unlocked!"

                else:
                    message = "You need $250 to unlock this upgrade!"

            elif money >= hardware_expansion_cost:
                money -= hardware_expansion_cost
                hardware_expansion_level += 1
                processing_power += 5

                hardware_expansion_cost = round(
                    hardware_expansion_cost * tier2_cost_multiplier
                )

                message = "Worsen the ram/gpu crisis upgraded!"
            else:
                message = "Insufficient funds!"

        elif upgrade_type == "release":
            cost = get_release_cost()

            if money < cost:
                release_pending = False
                message = f"You need ${cost:,} to release a new model!"

            elif not release_pending:
                release_pending = True
                message = "This resets your upgrades! Press R again to confirm."

            else:
                release_pending = False
                model_version += 1

                money = 100.0

                daily_users = 1
                processing_power = 1

                daily_users_cost = 15
                processing_power_cost = 20

                daily_users_level = 1
                processing_power_level = 1

                ai_optimisation_cost = 180
                ai_optimisation_level = 0
                ai_optimisation_unlocked = False

                viral_marketing_cost = 220
                viral_marketing_level = 0
                viral_marketing_unlocked = False

                hardware_expansion_cost = 260
                hardware_expansion_level = 0
                hardware_expansion_unlocked = False

                message = f"Released v{model_version + 1}! Income bonus increased."

    app.invalidate()


# save system
def get_save_data():
    with money_lock:
        return {
            "ai_name": ai_name,

            "money": money,
            "total_earned": total_earned,

            "daily_users": daily_users,
            "processing_power": processing_power,

            "daily_users_level": daily_users_level,
            "processing_power_level": processing_power_level,

            "daily_users_cost": daily_users_cost,
            "processing_power_cost": processing_power_cost,

            "ai_optimisation_cost": ai_optimisation_cost,
            "ai_optimisation_level": ai_optimisation_level,
            "ai_optimisation_unlocked": ai_optimisation_unlocked,

            "viral_marketing_cost": viral_marketing_cost,
            "viral_marketing_level": viral_marketing_level,
            "viral_marketing_unlocked": viral_marketing_unlocked,

            "hardware_expansion_cost": hardware_expansion_cost,
            "hardware_expansion_level": hardware_expansion_level,
            "hardware_expansion_unlocked": hardware_expansion_unlocked,

            "model_version": model_version
        }


def generate_save_code():
    save_json = json.dumps(get_save_data()).encode("utf-8")
    compressed = zlib.compress(save_json)

    return base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")


def load_save_code(save_code):
    global ai_name, money, total_earned
    global daily_users, processing_power
    global daily_users_level, processing_power_level
    global daily_users_cost, processing_power_cost
    global ai_optimisation_cost, ai_optimisation_level
    global ai_optimisation_unlocked
    global viral_marketing_cost, viral_marketing_level
    global viral_marketing_unlocked
    global hardware_expansion_cost, hardware_expansion_level
    global hardware_expansion_unlocked
    global model_version

    try:
        if len(save_code) > 4096:
            return False

        padding = "=" * (-len(save_code) % 4)
        decoded = base64.urlsafe_b64decode(save_code + padding)
        save = json.loads(zlib.decompress(decoded))

        new_name = str(save["ai_name"])[:20]

        new_money = float(save["money"])
        new_total = float(save.get("total_earned", new_money))

        new_users = int(save["daily_users"])
        new_power = int(save["processing_power"])

        new_users_level = int(save["daily_users_level"])
        new_power_level = int(save["processing_power_level"])

        new_users_cost = int(save["daily_users_cost"])
        new_power_cost = int(save["processing_power_cost"])

        # older saves don't have these, so fall back to the starting values
        new_opt_cost = int(save.get("ai_optimisation_cost", 180))
        new_opt_level = int(save.get("ai_optimisation_level", 0))
        new_opt_unlocked = bool(save.get("ai_optimisation_unlocked", False))

        new_mkt_cost = int(save.get("viral_marketing_cost", 220))
        new_mkt_level = int(save.get("viral_marketing_level", 0))
        new_mkt_unlocked = bool(save.get("viral_marketing_unlocked", False))

        new_hw_cost = int(save.get("hardware_expansion_cost", 260))
        new_hw_level = int(save.get("hardware_expansion_level", 0))
        new_hw_unlocked = bool(save.get("hardware_expansion_unlocked", False))

        new_version = int(save.get("model_version", 0))

        with money_lock:
            ai_name = new_name

            money = new_money
            total_earned = new_total

            daily_users = new_users
            processing_power = new_power

            daily_users_level = new_users_level
            processing_power_level = new_power_level

            daily_users_cost = new_users_cost
            processing_power_cost = new_power_cost

            ai_optimisation_cost = new_opt_cost
            ai_optimisation_level = new_opt_level
            ai_optimisation_unlocked = new_opt_unlocked

            viral_marketing_cost = new_mkt_cost
            viral_marketing_level = new_mkt_level
            viral_marketing_unlocked = new_mkt_unlocked

            hardware_expansion_cost = new_hw_cost
            hardware_expansion_level = new_hw_level
            hardware_expansion_unlocked = new_hw_unlocked

            model_version = new_version

        return True

    except Exception:
        return False


# backend
def backend_listener():
    if "GAME_COMMAND_FD" not in os.environ or "GAME_RESPONSE_FD" not in os.environ:
        return

    command_fd = int(os.environ["GAME_COMMAND_FD"])
    response_fd = int(os.environ["GAME_RESPONSE_FD"])

    with os.fdopen(command_fd, "r") as command_pipe:
        with os.fdopen(response_fd, "w", buffering=1) as response_pipe:

            for line in command_pipe:
                try:
                    command = json.loads(line)

                    if command.get("type") == "generate_save":
                        response = {
                            "type": "save_generated",
                            "code": generate_save_code()
                        }

                    elif command.get("type") == "load_save":
                        success = load_save_code(command.get("code", ""))

                        response = {
                            "type": "save_loaded",
                            "success": success,
                            "message": (
                                "Save loaded successfully!"
                                if success
                                else "Invalid save code!"
                            )
                        }

                    else:
                        continue

                    response_pipe.write(json.dumps(response) + "\n")

                except Exception:
                    response_pipe.write(
                        json.dumps({
                            "type": "error",
                            "message": "An error occurred while processing the save."
                        }) + "\n"
                    )


# terminal interface
def center_text(text, width=32):
    whitespace = max(0, (width - len(text)) // 2)
    return " " * whitespace + text


def tier2_lines(number, name, unlocked, cost, level, effect, requirement):
    if unlocked:
        title = f"{number}. {name} - ${cost}\n"
        info = f"   Level: {level}\n   {effect}\n\n"
    else:
        title = f"{number}. {name} - LOCKED\n"
        info = f"   Unlock cost: $250\n   {requirement}\n\n"

    return [("#f9e2af", title), ("#bac2de", info)]


def get_display():
    with money_lock:
        current_money = money

        current_users = daily_users
        current_power = processing_power

        current_users_cost = daily_users_cost
        current_power_cost = processing_power_cost

        current_users_level = daily_users_level
        current_power_level = processing_power_level

        optimisation_unlocked = ai_optimisation_unlocked
        optimisation_cost = ai_optimisation_cost
        optimisation_level = ai_optimisation_level

        marketing_unlocked = viral_marketing_unlocked
        marketing_cost = viral_marketing_cost
        marketing_level = viral_marketing_level

        hardware_unlocked = hardware_expansion_unlocked
        hardware_cost = hardware_expansion_cost
        hardware_level = hardware_expansion_level

        current_income = calculate_income()
        current_ai_name = ai_name
        current_version = model_version
        release_cost = get_release_cost()

    optimisation_requirement = (
        f"Requires processing power level 10 ({current_power_level}/10)"
    )
    marketing_requirement = (
        f"Requires daily users level 10 ({current_users_level}/10)"
    )
    hardware_requirement = (
        "Requires both base upgrades at level 10\n"
        f"   Users: {current_users_level}/10 | Processing: {current_power_level}/10"
    )

    return FormattedText([
        ("#cba6f7", "================================\n"),
        ("#cba6f7", center_text("GPT-Incremental") + "\n"),
        ("#f5c2e7", center_text(current_ai_name) + "\n"),
        ("#fab387", center_text(f"Model v{current_version + 1}") + "\n"),
        ("#cba6f7", "================================\n\n"),

        ("#a6e3a1", f"Money: ${current_money:,.2f}\n"),
        ("#94e2d5", f"Income: ${current_income:,.2f}/second\n\n"),

        ("#89dceb", f"Daily users: {current_users}\n"),
        ("#74c7ec", f"Processing power: {current_power}\n\n"),

        ("#cba6f7", "================================\n"),
        ("#cba6f7", center_text("UPGRADES") + "\n\n"),

        ("#f9e2af", f"1. Better datacenters - ${current_power_cost}\n"),
        ("#bac2de", "   Increases processing power\n\n"),

        ("#f9e2af", f"2. Better advertising - ${current_users_cost}\n"),
        ("#bac2de", "   Increases daily users\n\n"),

        ("#cba6f7", "================================\n"),
        ("#cba6f7", center_text("TIER 2 UPGRADES") + "\n\n"),

        *tier2_lines(
            3, "Automatic make no mistakes prompting",
            optimisation_unlocked, optimisation_cost, optimisation_level,
            "+15% income per level", optimisation_requirement
        ),

        *tier2_lines(
            4, "Feed the marketing team",
            marketing_unlocked, marketing_cost, marketing_level,
            "+5 daily users per level", marketing_requirement
        ),

        *tier2_lines(
            5, "Worsen the ram/gpu crisis",
            hardware_unlocked, hardware_cost, hardware_level,
            "+5 processing power per level", hardware_requirement
        ),

        ("#cba6f7", "================================\n\n"),

        ("#f9e2af", f"R. Release v{current_version + 2} - ${release_cost:,}\n"),
        ("#bac2de", "   Resets upgrades, +20% income forever\n\n"),

        ("#89b4fa", "Select an upgrade: "),
        ("#f5c2e7", message),
    ])


# inputs
bindings = KeyBindings()


@bindings.add("1")
def option_one(event):
    global message
    message = ""
    purchase_upgrade("processing")


@bindings.add("2")
def option_two(event):
    global message
    message = ""
    purchase_upgrade("users")


@bindings.add("3")
def option_three(event):
    global message
    message = ""
    purchase_upgrade("optimisation")


@bindings.add("4")
def option_four(event):
    global message
    message = ""
    purchase_upgrade("marketing")


@bindings.add("5")
def option_five(event):
    global message
    message = ""
    purchase_upgrade("hardware")


@bindings.add("r")
def option_release(event):
    global message
    message = ""
    purchase_upgrade("release")


control = FormattedTextControl(get_display)

layout = Layout(
    HSplit([
        Window(content=control),
    ])
)

style = Style.from_dict({
    "": "#cdd6f4",
})

app = Application(
    layout=layout,
    key_bindings=bindings,
    style=style,
    full_screen=True,
    refresh_interval=0.1,
)


# tutorial + ai name input
def startup(wait):
    global ai_name

    session = PromptSession()

    ai_name = session.prompt(
        "Enter a name (max 20 chars) for your AI: "
    ).strip()[:20]

    if not ai_name:
        ai_name = "my ai"

    tutorial_choice = session.prompt(
        "Would you like to see the tutorial (default is y) [y/n]: "
    ).strip().lower()

    if tutorial_choice != "n":
        subprocess.run(
            "cls" if os.name == "nt" else "clear",
            shell=True
        )

        print("\nWelcome to GPT-Incremental!")
        time.sleep(wait/2)

        print("Your goal is to build the best AI")
        time.sleep(wait/2)

        print(
            "\nYou earn money over time based on the amount "
            "of daily users and processing power your AI has"
        )
        time.sleep(wait)

        print("Use your money to purchase upgrades")
        time.sleep(wait/1.75)

        print(
            "\nOnce you're rich enough, press R to release a new model. "
            "It resets your upgrades but gives a permanent income boost"
        )
        time.sleep(wait/1.25)

        print(
            "\nTo save and load saves, open the save options "
            "menu in the bottom right corner, and copy/paste "
            "your save code"
        )
        time.sleep(wait*1.15)

        print("\nThats all! Good luck and have fun!")
        time.sleep(wait*1.25)


# start game
startup(6)

backend_thread = threading.Thread(
    target=backend_listener,
    daemon=True
)
backend_thread.start()

money_thread = threading.Thread(
    target=money_update,
    daemon=True
)
money_thread.start()

try:
    app.run()

finally:
    running = False
    money_thread.join()