import os
import sys
import pty
import fcntl
import struct
import termios
import asyncio
import subprocess
import json
import select

from fastapi import FastAPI, WebSocket
from fastapi.websockets import WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

app = FastAPI()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DIR = os.path.join(ROOT, "public")
GAME_PATH = os.path.join(ROOT, "game.py")

# save codes are tiny, so anything bigger than this isn't a real save
MAX_SAVE_CODE = 4096


def set_terminal_size(fd, rows, cols):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


@app.get("/health")
def health():
    return {"status": "running"}


@app.websocket("/ws")
async def websocket(websocket: WebSocket):
    await websocket.accept()

    # the game thinks it's talking to a real terminal (master is our end)
    master, slave = pty.openpty()
    set_terminal_size(slave, 24, 80)

    # two extra pipes for save/load, kept separate from the terminal output
    command_r, command_w = os.pipe()
    response_r, response_w = os.pipe()

    env = os.environ.copy()
    env["TERM"] = "xterm-256color"
    env["GAME_COMMAND_FD"] = str(command_r)
    env["GAME_RESPONSE_FD"] = str(response_w)

    process = subprocess.Popen(
        [sys.executable, GAME_PATH],
        stdin=slave,
        stdout=slave,
        stderr=slave,
        cwd=ROOT,
        env=env,
        pass_fds=(command_r, response_w),
    )

    # the game has its own copies now, close ours
    os.close(slave)
    os.close(command_r)
    os.close(response_w)

    response_file = os.fdopen(response_r, "r")

    async def send_output():
        # game -> browser (what's drawn on the terminal)
        while True:
            try:
                ready, _, _ = await asyncio.to_thread(
                    select.select, [master], [], [], 0.2
                )

                if not ready:
                    if process.poll() is not None:
                        return
                    continue

                output = await asyncio.to_thread(os.read, master, 4096)

                if not output:
                    return

                await websocket.send_bytes(output)

            except (OSError, WebSocketDisconnect, RuntimeError):
                return

    async def handle_text(text):
        # json messages from the browser: resize, or save/load requests
        try:
            data = json.loads(text)
            kind = data.get("type")

            if kind == "resize":
                cols = max(1, min(int(data["cols"]), 500))
                rows = max(1, min(int(data["rows"]), 500))
                set_terminal_size(master, rows, cols)

            elif kind in ("generate_save", "load_save"):
                code = str(data.get("code", ""))

                if len(code) > MAX_SAVE_CODE:
                    return

                # only pass on the fields the game knows about
                command = json.dumps({"type": kind, "code": code}) + "\n"
                await asyncio.to_thread(os.write, command_w, command.encode("utf-8"))

        except (ValueError, KeyError, TypeError, AttributeError):
            pass  # bad message, just ignore it

    async def receive_input():
        # browser -> game (keypresses and json messages)
        while process.poll() is None:
            try:
                message = await websocket.receive()

                if message["type"] == "websocket.disconnect":
                    return

                if message.get("bytes") is not None:
                    await asyncio.to_thread(os.write, master, message["bytes"])

                elif message.get("text") is not None:
                    await handle_text(message["text"])

            except (WebSocketDisconnect, OSError, RuntimeError):
                return

    async def send_responses():
        # game -> browser, replies to save/load commands
        while True:
            try:
                line = await asyncio.to_thread(response_file.readline)

                if not line:
                    return

                await websocket.send_text(line.strip())

            except (OSError, WebSocketDisconnect, RuntimeError):
                return

    output_task = asyncio.create_task(send_output())
    input_task = asyncio.create_task(receive_input())
    response_task = asyncio.create_task(send_responses())

    try:
        # stop when the browser disconnects or the game exits
        await asyncio.wait(
            [input_task, output_task],
            return_when=asyncio.FIRST_COMPLETED,
        )

    finally:
        # ask the game to quit nicely, kill it if it won't
        if process.poll() is None:
            process.terminate()

        try:
            await asyncio.to_thread(process.wait, 3)
        except subprocess.TimeoutExpired:
            process.kill()
            await asyncio.to_thread(process.wait)

        tasks = [output_task, input_task, response_task]

        for task in tasks:
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)

        response_file.close()

        for fd in (command_w, master):
            try:
                os.close(fd)
            except OSError:
                pass

        try:
            await websocket.close(code=1000)
        except Exception:
            pass


app.mount(
    "/",
    StaticFiles(directory=PUBLIC_DIR, html=True),
    name="public",
)