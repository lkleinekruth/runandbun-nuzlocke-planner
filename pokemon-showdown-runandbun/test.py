from __future__ import annotations
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, TextIO


REPOSITORY = Path(__file__).resolve().parent
SHOWDOWN_ENTRYPOINT = REPOSITORY / "pokemon-showdown"

# These are normal Python dictionaries and lists. json.dumps() turns them into
# language-neutral JSON before they cross the process boundary into JavaScript.
BATTLE_OPTIONS = {
    "formatid": "gen8runbun"
}

PLAYER_1 = {
    "name": "Player",
    "team": [
        {
            "species": "Pikachu",
            "ability": "Static",
            "moves": ["Quick Attack"],
            "nature": "Serious",
            "level": 50,
        }
    ],
}

PLAYER_2 = {
    "name": "Opponent",
    "team": [
        {
            "species": "Blissey",
            "ability": "Natural Cure",
            "moves": ["Tackle"],
            "nature": "Serious",
            "level": 50,
        }
    ],
}


def heading(title: str) -> None:
    print(f"\n--- {title} ---")


def start_showdown() -> subprocess.Popen[str]:
    """Start the JavaScript simulator and connect its stdin/stdout to Python."""
    # SHOWDOWN_NODE is optional. Normally, finding "node" on PATH is enough.
    node = os.environ.get("SHOWDOWN_NODE") or shutil.which("node")
    if not node or not Path(node).is_file():
        raise RuntimeError("Node.js is not installed or is not on PATH.")
    if not (REPOSITORY / "node_modules").exists():
        raise RuntimeError(
            'Dependencies are missing. Run "npm install" in the repository first.'
        )

    # The Python controller expects an already compiled checkout. Avoid making
    # every child process invoke the build tool again; development/test commands
    # are responsible for rebuilding after TypeScript changes.
    command = [node, str(SHOWDOWN_ENTRYPOINT), "simulate-battle", "--skip-build"]
    print("Starting subprocess:")
    print("  " + " ".join(command))

    child_environment = os.environ.copy()
    child_environment["PATH"] = str(Path(node).parent) + os.pathsep + child_environment["PATH"]

    return subprocess.Popen(
        command,
        cwd=REPOSITORY,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1,
        env=child_environment,
    )


def send_json(
    process: subprocess.Popen[str],
    command: str,
    python_object: dict[str, Any],
) -> None:
    """Serialize a Python object and send one Showdown protocol command."""
    serialized = json.dumps(python_object, separators=(",", ":"))
    wire_message = f">{command} {serialized}"

    print(f"\npython object ({command}):")
    print(f"  {python_object}")
    print("json sent to node:")
    print(f"  {wire_message}")

    assert process.stdin is not None
    process.stdin.write(wire_message + "\n")
    process.stdin.flush()


def send_choice(process: subprocess.Popen[str], player: str, choice: str) -> None:
    """Send a plain-text player decision through the same stdin channel."""
    wire_message = f">{player} {choice}"
    print(f"  {wire_message}")

    assert process.stdin is not None
    process.stdin.write(wire_message + "\n")
    process.stdin.flush()


def read_message(stdout: TextIO, process: subprocess.Popen[str]) -> str:
    """Read one Showdown message block (blocks are separated by a blank line)."""
    lines: list[str] = []

    while True:
        line = stdout.readline()
        if line == "":
            error_output = process.stderr.read() if process.stderr else ""
            raise RuntimeError(
                "The Showdown subprocess ended unexpectedly.\n" + error_output.strip()
            )

        line = line.rstrip("\r\n")
        if not line:
            if lines:
                return "\n".join(lines)
            continue
        lines.append(line)


def deserialize_request(message: str) -> tuple[str, dict[str, Any]] | None:
    """Extract and deserialize a player's JSON choice request."""
    lines = message.splitlines()
    if len(lines) < 3 or lines[0] != "sideupdate":
        return None

    player = lines[1]
    payload = "\n".join(lines[2:])
    prefix = "|request|"
    if not payload.startswith(prefix):
        return None

    raw_json = payload[len(prefix) :]
    request = json.loads(raw_json)

    print(f"\nraw json received for {player}:")
    print(raw_json)
    print("deserialized python values:")
    print(f"  keys = {list(request)}")

    moves = request.get("active", [{}])[0].get("moves", [])
    print(f"  legal moves = {[move['move'] for move in moves]}")
    return player, request


def choose_first_legal_move(request: dict[str, Any]) -> str:
    """Tiny placeholder policy that can later be replaced by a real agent."""
    for index, move in enumerate(request["active"][0]["moves"], start=1):
        if not move.get("disabled", False):
            return f"move {index}"
    raise RuntimeError("No legal move was found.")


def print_battle_events(message: str) -> bool:
    """Present a few useful events from Showdown's pipe-delimited protocol."""
    reached_next_turn = False
    shown_events: set[str] = set()

    for line in message.splitlines():
        parts = line.split("|")
        if line.startswith("|move|"):
            event = f"MOVE:   {parts[2]} used {parts[3]}"
        elif line.startswith("|-damage|"):
            event = f"DAMAGE: {parts[2]} now has {parts[3]}"
        elif line.startswith("|-boost|"):
            event = f"BOOST:  {parts[2]}'s {parts[3]} rose by {parts[4]}"
        elif line.startswith("|turn|"):
            event = f"TURN:   battle advanced to turn {parts[2]}"
            reached_next_turn = parts[2] == "2"
        else:
            continue

        # Omniscient output can contain equivalent private and public events.
        if event not in shown_events:
            print(f"  {event}")
            shown_events.add(event)

    return reached_next_turn


def run_demo() -> None:
    heading("python controls the pokemon showdown process")
    process = start_showdown()

    try:
        heading("send python data to node")
        send_json(process, "start", BATTLE_OPTIONS)
        send_json(process, "player p1", PLAYER_1)
        send_json(process, "player p2", PLAYER_2)

        heading("read requests from node")
        assert process.stdout is not None
        requests: dict[str, dict[str, Any]] = {}
        while len(requests) < 2:
            decoded = deserialize_request(read_message(process.stdout, process))
            if decoded:
                player, request = decoded
                requests[player] = request

        heading("send player choices")
        for player in ("p1", "p2"):
            choice = choose_first_legal_move(requests[player])
            print(f"{player}: selected {choice!r} from its request")
            send_choice(process, player, choice)

        heading("battle events")
        while True:
            message = read_message(process.stdout, process)
            if print_battle_events(message):
                break

        print("\nstopping after one turn")
        send_choice(process, "forcetie", "")
    finally:
        if process.stdin and not process.stdin.closed:
            process.stdin.close()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=5)


if __name__ == "__main__":
    try:
        run_demo()
    except (KeyError, RuntimeError, json.JSONDecodeError) as error:
        print(f"\nDEMO ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
