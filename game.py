
import base64
import json
import math
import os, subprocess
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


# Variables
money = 100.0
daily_users = 1
processing_power = 1

daily_users_cost = 100
processing_power_cost = 50

daily_users_level = 1
processing_power_level = 1

cost_multiplier = 1.3

ai_name = " "

running = True
money_lock = threading.Lock()

message = ""


# Game calculations
def money_update():
    global money

    interval = 0.08
    next_update = time.monotonic() + interval

    while running:
        delay = next_update - time.monotonic()

        if delay > 0:
            time.sleep(delay)

        if not running:
            break

        with money_lock:
            income = (
                0.25 * (daily_users ** 0.75) * (processing_power ** 0.85)
            )

            money += income * interval

        next_update += interval

        app.invalidate()


def purchase_upgrade(upgrade_type):
    global money
    global daily_users, processing_power
    global daily_users_level, processing_power_level
    global daily_users_cost, processing_power_cost
    global message

    with money_lock:

        if upgrade_type == "processing":
            cost = processing_power_cost

            if money >= cost:
                money -= cost
                processing_power += 1
                processing_power_level += 1

                processing_power_cost = round(
                    processing_power_cost * cost_multiplier
                )

                message = "Processing power upgraded!"

            else:
                message = "Insufficient funds!"

        elif upgrade_type == "users":
            cost = daily_users_cost

            if money >= cost:
                money -= cost
                daily_users += 1
                daily_users_level += 1

                daily_users_cost = round(
                    daily_users_cost * cost_multiplier
                )

                message = "Daily users upgraded!"

            else:
                message = "Insufficient funds!"

    app.invalidate()


# Save functions
def get_save_data():
    with money_lock:
        return {
            "ai_name": ai_name,
            "money": money,
            "daily_users": daily_users,
            "processing_power": processing_power,
            "daily_users_level": daily_users_level,
            "processing_power_level": processing_power_level,
            "daily_users_cost": daily_users_cost,
            "processing_power_cost": processing_power_cost
        }


def generate_save_code():
    save = get_save_data()

    save_json = json.dumps(save).encode("utf-8")
    compressed = zlib.compress(save_json)

    return base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")


def load_save_code(save_code):
    global ai_name, money, daily_users, processing_power, daily_users_level, daily_users_cost, processing_power_level, processing_power_cost, message
 
    try:
        if not isinstance(save_code, str) or len(save_code) > 4096:
            raise ValueError("Invalid save code")

        padding = "=" * (-len(save_code) % 4)

        decoded = base64.b64decode(
            save_code + padding,
            altchars=b"-_",
            validate=True
        )

        decompressed = zlib.decompress(decoded)
        save = json.loads(decompressed)

        required_keys = [
            "ai_name",
            "money",
            "daily_users",
            "processing_power",
            "daily_users_level",
            "processing_power_level",
            "daily_users_cost",
            "processing_power_cost"
        ]

        if not isinstance(save, dict):
            raise ValueError("Invalid save data")

        if not all(key in save for key in required_keys):
            raise ValueError("Missing save data")

        if not isinstance(save["ai_name"], str):
            raise ValueError("Invalid AI name")

        numeric_keys = required_keys[1:]

        for key in numeric_keys:
            if isinstance(save[key], bool) or not isinstance(save[key], (int, float)):
                raise ValueError("Invalid number")

            if not math.isfinite(save[key]):
                raise ValueError("Invalid number")

            if save[key] < 0:
                raise ValueError("Negative number")

        with money_lock:
            ai_name = save["ai_name"][:20]
            money = float(save["money"])
            daily_users = int(save["daily_users"])
            processing_power = int(save["processing_power"])
            daily_users_level = int(save["daily_users_level"])
            processing_power_level = int(save["processing_power_level"])
            daily_users_cost = int(save["daily_users_cost"])
            processing_power_cost = int(save["processing_power_cost"])

        message = "Save loaded successfully!"
        app.invalidate()
        return True

    except (
        ValueError,
        TypeError,
        KeyError,
        zlib.error,
        json.JSONDecodeError,
        base64.binascii.Error
    ):
        message = "Invalid save code!"
        app.invalidate()
        return False


# communication with backend for saving

# Backend communication for saving

def backend_listener():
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
                        success = load_save_code(
                            command.get("code", "")
                        )

                        response = {
                            "type": "save_loaded",
                            "success": success,
                            "message": message
                        }

                    else:
                        continue

                    response_pipe.write(
                        json.dumps(response) + "\n"
                    )

                except Exception:
                    response_pipe.write(
                        json.dumps({
                            "type": "error",
                            "message": "An error occurred while processing the save."
                        }) + "\n"
                    )

# Interface
def center_text(text, width=32):
    whitespace = max(0, (width-len(text))//2)
    return " " * whitespace + text

def get_display():

    with money_lock:
        current_money = money
        current_users = daily_users
        current_power = processing_power
        current_users_cost = daily_users_cost
        current_power_cost = processing_power_cost

        current_income = (
            0.25 * (daily_users ** 0.75) * (processing_power ** 0.85)
        )

    return FormattedText([
        ("#ffffff", "================================\n"),
        ("#cba6f7", center_text("GPT-Incremental") + "\n"),
        ("#f5c2e7", center_text(ai_name) + "\n"),
        ("#ffffff", "================================\n\n"),

        ("#a6e3a1", f"Money: ${current_money:.2f}\n"),
        ("#94e2d5", f"Income: ${current_income:.2f}/second\n\n"),

        ("#89dceb", f"Daily users: {current_users}\n"),
        ("#74c7ec", f"Processing power: {current_power}\n\n"),

        ("#ffffff", "================================\n"),
        ("#cba6f7", center_text("UPGRADES") + "\n\n"),

        ("#f9e2af", f"1. Better datacenters - ${current_power_cost}\n"),
        ("#bac2de", "   Increases processing power\n\n"),

        ("#f9e2af", f"2. Better advertising - ${current_users_cost}\n"),
        ("#bac2de", "   Increases daily users\n\n"),

        ("#ffffff", "================================\n\n"),

        ("#89b4fa", "Select an upgrade: \n\n"),
        ("#f38ba8", message),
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

def startup(wait):
    global ai_name, message

    session = PromptSession()

    ai_name = session.prompt("Enter a name (max 20 chars) for your AI: ").strip()[:20]

    if not ai_name:
        ai_name = "my ai"

    tutorial_choice = session.prompt("Would you like to see the tutorial (default is y) [y/n]: ").strip().lower()

    if tutorial_choice != "n":
        subprocess.run('cls' if os.name == 'nt' else 'clear', shell=True)
        print("\nWelcome to GPT-Incremental!")
        time.sleep(wait/2)
        print("Your goal is to build the best AI")
        time.sleep(wait/1.5)
        print("\nYou earn money over time based on the amount of daily users and processing power your AI has")
        time.sleep(wait)
        print("Upgrades can be purchased with money by pressing the respective number of the upgrade on your keyboard")
        time.sleep(wait)
        print("\nTo save and load saves, open the save options menu in the bottom right corner, and copy/paste your save code")
        time.sleep(wait*1.15)
        print("\nThats all! Good luck and have fun!")
        time.sleep(wait*1.5)


# Game start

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
