import asyncio
from typing import Dict

from demoparser2 import DemoParser
from pandas import DataFrame
from cs2_console import CS2Console, ConsoleCommands, ConsoleReturns
import re
import json
import subprocess

import os
import sys

from player_info import PlayerTickInfo, PosInfo

DEMO_PATH = "/home/ram/.local/share/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/demos"
PROCESS_DEMO_PATH = "/home/ram/Projects/counter_strike_cv/solution/collection/processed_demos"
MOVIE_PATH = "/home/ram/.local/share/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/movie"
TICK_NEG_OFFSET = 10
TICKS_TO_MOVE = 20

def get_rows_with_tick(data: DataFrame, tick: int) -> DataFrame:
    return data[data["tick"] == tick]

async def toggle_hitboxes_except_attacker(tickinfo: DataFrame, attacker_ent_id: int, console: CS2Console) -> int:
    for i in tickinfo[tickinfo["entity_id"] != attacker_ent_id]["entity_id"]:
        await console.send(ConsoleCommands.toggle_hitbox(i), 0.1)
    await asyncio.sleep(0.1)

    return 0

async def process_demo(demo_file_name: str) -> None:
    if demo_file_name.startswith('/'):
        parser = DemoParser(demo_file_name)
    else:
        parser = DemoParser(f"{DEMO_PATH}/{demo_file_name}")

    header_df = parser.parse_header()
    event_df = parser.parse_event("player_death", player=["X", "Y", "Z", "pitch", "yaw", "steamid", "entity_id", "active_weapon_name", "team_num", "is_alive"], other=["tick"])
    
    ticks : list[int] = event_df["tick"].to_list()
    for i in range(ticks.__len__()):
        ticks[i] -= TICK_NEG_OFFSET
    
    ticks_df = parser.parse_ticks(["X", "Y", "Z", "pitch", "yaw", "steamid", "entity_id", "active_weapon_name", "team_num", "is_alive"], ticks=ticks)

    folder = await write_tick_data(demo_file_name, header_df, ticks, event_df, ticks_df)

    console = await CS2Console.create_login_console()

    await create_images(ticks, event_df, ticks_df, demo_file_name, console)

    if folder:
        os.mkdir(f"{folder}/images")
        subprocess.run(["scripts/move_movies_to_folder.sh", MOVIE_PATH, f"{folder}/images"])


async def write_tick_data(demo_file_name: str, header: Dict[str, str], ticks: list[int], event_df: DataFrame, ticks_df: DataFrame) -> str:
    main_folder = f"{PROCESS_DEMO_PATH}/{demo_file_name}"
    try:
        os.mkdir(main_folder)
    except FileExistsError:
        print("Folder already exists, we assume files were already written")
        return main_folder

    generic_info_file = open(f"{main_folder}/metadata.json","w+")
    json.dump(header, generic_info_file)
    generic_info_file.close()

    tick_folder = f"{main_folder}/ticks"
    os.mkdir(tick_folder)

    for tick in ticks:
        tickinfo = ticks_df[ticks_df["tick"] == tick]
        eventinfo = event_df[event_df["tick"] - TICK_NEG_OFFSET == tick]
        if (eventinfo is None):
            continue

        # Store data in json
        tick_player_info_file = open(f"{tick_folder}/info_{tick}.json","w+")
        players: list[PlayerTickInfo] = list()
        for player_tick in tickinfo.iloc:
            entry = PlayerTickInfo(
                name=player_tick["name"],
                steamid=player_tick["steamid"],
                pos_info=PosInfo(
                    x=player_tick["X"],
                    y=player_tick["Y"],
                    z=player_tick["Z"],
                    pitch=player_tick["pitch"],
                    yaw=player_tick["yaw"]
                ),
                is_alive=player_tick["is_alive"],
                info_is_this_perspective=(str(player_tick["steamid"].item())==str(eventinfo["attacker_steamid"].head(1).item())),
                weapon=player_tick["active_weapon_name"] if type(player_tick["active_weapon_name"]) is str else "N/A"
            )

            players.append(entry)

        json.dump([player.model_dump() for player in players], tick_player_info_file, indent=4)
        tick_player_info_file.close()

    return main_folder

async def create_images(ticks: list[int], event_df: DataFrame, ticks_df: DataFrame, demo_file_name: str, console: CS2Console) -> None:
    try:
        # Load parsed demo
        await console.send(ConsoleCommands.playdemo_from_demos(demo_file_name))

        await console.wait_for_command(ConsoleReturns.state_changed_from_loading_to_ingame, 3.0)

        # Demo view settings
        await console.send(ConsoleCommands.enable_cheats(), 0.1)
        await console.send(ConsoleCommands.see_hud(False), 0.1)
        await console.send(ConsoleCommands.toggle_demoui(), 0.1)
        # await console.send(ConsoleCommands.set_ragdoll_limit(0))
        await console.send(ConsoleCommands.pause())
        await console.wait_for_command(ConsoleReturns.demo_paused)
        first_pause_line: str | None = None
        while first_pause_line is None:
            await console.send(ConsoleCommands.goto_tick(0))
            first_pause_line = await console.wait_for_command(ConsoleReturns.demo_paused)

        first_pause_line = (result := re.search("[0-9]+", first_pause_line)) and result[0]
        if first_pause_line is None:
            print("Couldn't get offset")
            raise Exception
        
        offset = int(first_pause_line)
        demo_name: str = "NOTFOUND"
        if (filtered_name := re.match(r"[^/].*\.\d[3-5]", demo_file_name)) is not None:
            demo_name = filtered_name.string.split('.')[0]


        for tick in ticks:
            tickinfo = ticks_df[ticks_df["tick"] == tick]
            eventinfo = event_df[event_df["tick"] - TICK_NEG_OFFSET == tick]
            if (eventinfo is None):
                continue


            await console.send(ConsoleCommands.spectate_player(eventinfo["attacker_name"].head(1).item()))

            await console.send(ConsoleCommands.goto_tick(tick-TICKS_TO_MOVE), 0.2)
            await console.send(ConsoleCommands.goto_tick(tick-int(TICKS_TO_MOVE/2)), 0.2)
            await console.send(ConsoleCommands.goto_tick(tick))
            # await console.wait_for_command(ConsoleReturns.demo_skip_finish(str(tick-TICKS_TO_MOVE)), 0.1, 1.0)

            # await console.send(ConsoleCommands.resume(), 0.0)
            # await console.send(ConsoleCommands.pause_at_servertick(tick + offset))

            await console.wait_for_command(ConsoleReturns.demo_paused, 0.5)

            await console.send(ConsoleCommands.create_image_movie(demo_name + "tick_" + str(tick) + "_"), 0.1)
            await console.wait_for_command(ConsoleReturns.movie_finish)
            # await console.send(ConsoleCommands.create_image_screenshot(demo_name + "_tick_" + str(tick) + "_"), 0.1)
            # await console.wait_for_command(ConsoleReturns.screenshot_finish, 0.1, 1.0)

            await toggle_hitboxes_except_attacker(tickinfo=tickinfo,attacker_ent_id=eventinfo["attacker_entity_id"].head(1).item(), console=console)

            await console.send(ConsoleCommands.create_image_movie(demo_name + "_tick_" + str(tick) + "_hitbox_"), 0.1)
            await console.wait_for_command(ConsoleReturns.movie_finish)
            # await console.send(ConsoleCommands.create_image_screenshot(demo_name + "_tick_" + str(tick) + "_hitbox_"), 0.1)
            # await console.wait_for_command(ConsoleReturns.screenshot_finish, 0.1, 1.0)

            await toggle_hitboxes_except_attacker(tickinfo=tickinfo,attacker_ent_id=eventinfo["attacker_entity_id"].head(1).item(), console=console)

            await console.send(ConsoleCommands.resume(), 0.5)
            await console.send(ConsoleCommands.pause())
    except KeyboardInterrupt:
        print("Stop creating images for this demo")
        return



if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: image_creator.py <demo-file-name>")
        exit(2)
    asyncio.run(process_demo(sys.argv[1]))
    exit(0)