"""Low-level lifecycle and protocol helpers for ordinary Showdown battles."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any, TextIO

from rng_branching import ShowdownRNGClient


REPOSITORY = Path(__file__).resolve().parents[1]
SHOWDOWN_ENTRYPOINT = REPOSITORY / "pokemon-showdown"


class BattleProcess:
    def __init__(self) -> None:
        node = os.environ.get("SHOWDOWN_NODE") or shutil.which("node")
        if not node:
            raise RuntimeError("Node.js is not installed or is not on PATH")
        environment = os.environ.copy()
        environment["PATH"] = str(Path(node).parent) + os.pathsep + environment["PATH"]
        self.process = subprocess.Popen(
            [
                node,
                str(SHOWDOWN_ENTRYPOINT),
                "simulate-battle",
                "--skip-build",
                "--keep-alive",
            ],
            cwd=REPOSITORY,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
            env=environment,
        )
        if self.process.stdin is None or self.process.stdout is None:
            raise RuntimeError("Failed to open Showdown pipes")
        self.stdin = self.process.stdin
        self.stdout: TextIO = self.process.stdout

    def send_json(self, command: str, value: dict[str, Any]) -> None:
        payload = json.dumps(value, separators=(",", ":"))
        self.stdin.write(f">{command} {payload}\n")
        self.stdin.flush()

    def send_choice(self, side: str, choice: str) -> None:
        self.stdin.write(f">{side} {choice}\n")
        self.stdin.flush()

    def read_message(self) -> str:
        lines: list[str] = []
        while True:
            line = self.stdout.readline()
            if line == "":
                stderr = self.process.stderr.read() if self.process.stderr else ""
                detail = f": {stderr.strip()}" if stderr else ""
                raise RuntimeError("Showdown ended unexpectedly" + detail)
            line = line.rstrip("\r\n")
            if not line:
                if lines:
                    return "\n".join(lines)
                continue
            lines.append(line)

    def close(self) -> None:
        if self.process.poll() is None and not self.stdin.closed:
            try:
                self.stdin.write(">forcetie\n")
                self.stdin.flush()
            except OSError:
                pass
        if not self.stdin.closed:
            try:
                self.stdin.close()
            except OSError:
                pass
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=5)
        self.stdout.close()
        if self.process.stderr:
            self.process.stderr.close()


def decode_request(message: str) -> tuple[str, dict[str, Any]] | None:
    lines = message.splitlines()
    if len(lines) < 3 or lines[0] != "sideupdate":
        return None
    prefix = "|request|"
    payload = "\n".join(lines[2:])
    if not payload.startswith(prefix):
        return None
    request = json.loads(payload[len(prefix) :])
    if not isinstance(request, dict):
        raise RuntimeError("Showdown returned an invalid request")
    return lines[1], request


def winner_from_message(message: str) -> str | None:
    for line in message.splitlines():
        if line.startswith("|win|"):
            return line.removeprefix("|win|")
        if line == "|tie|":
            return "tie"
    return None


def read_until_choice_or_end(
    battle: BattleProcess,
    *,
    message_sink: list[str] | None = None,
) -> tuple[dict[str, dict[str, Any]], str | None]:
    requests: dict[str, dict[str, Any]] = {}
    while len(requests) < 2:
        message = battle.read_message()
        if message_sink is not None:
            message_sink.append(message)
        winner = winner_from_message(message)
        if winner is not None:
            return requests, winner
        decoded = decode_request(message)
        if decoded:
            side, request = decoded
            requests[side] = request
    return requests, None


def showdown_seed(seed: int) -> list[int]:
    state = seed & 0xFFFFFFFF
    result: list[int] = []
    for _ in range(4):
        state = (1_664_525 * state + 1_013_904_223) & 0xFFFFFFFF
        result.append(state & 0xFFFF)
    return result


def initial_battle_state(
    format_id: str,
    seed: int,
    trainer_name: str,
    player_team: list[dict],
    opponent_team: list[dict],
) -> tuple[BattleProcess, ShowdownRNGClient, dict]:
    battle = BattleProcess()
    try:
        battle.send_json("start", {"formatid": format_id, "seed": showdown_seed(seed)})
        battle.send_json("player p1", {"name": "Player", "team": player_team})
        battle.send_json(
            "player p2", {"name": trainer_name, "team": opponent_team}
        )
        requests: set[str] = set()
        while len(requests) < 2:
            decoded = decode_request(battle.read_message())
            if decoded:
                requests.add(decoded[0])
        client = ShowdownRNGClient(battle.process)
        return battle, client, client.request_state()
    except Exception:
        battle.close()
        raise
