import asyncio

from demoparser2 import DemoParser
from pandas import DataFrame
from cs2_console import CS2Console, ConsoleCommands, ConsoleReturns
import re
import json

from player_info import PlayerTickInfo, PosInfo

DEMO_PATH = "/home/ram/.local/share/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/demos"
TICKINFO_PATH = "/home/ram/.local/share/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/tickinfo"
TICK_NEG_OFFSET = 5
TICKS_TO_MOVE = 3

def get_rows_with_tick(data: DataFrame, tick: int) -> DataFrame:
    return data[data["tick"] == tick]

async def toggle_hitboxes_except_attacker(tickinfo: DataFrame, attacker_ent_id: int, console: CS2Console) -> int:
    for i in tickinfo[tickinfo["entity_id"] != attacker_ent_id]["entity_id"]:
        await console.send(ConsoleCommands.toggle_hitbox(i), 0.1)
    await asyncio.sleep(0.1)

    return 0

async def test() -> None:
    parsed_demo : str = "benched-gods-vs-banda-chuya-m1-cache.dem"
    parser = DemoParser(f"{DEMO_PATH}/{parsed_demo}")
    event_df = parser.parse_event("player_death", player=["X", "Y", "Z", "pitch", "yaw", "steamid", "entity_id", "active_weapon_name", "team_num", "is_alive"], other=["tick"])
    ticks : list[int] = event_df["tick"].to_list()
    for i in range(ticks.__len__()):
        ticks[i] -= TICK_NEG_OFFSET
    ticks_df = parser.parse_ticks(["X", "Y", "Z", "pitch", "yaw", "steamid", "entity_id", "active_weapon_name", "team_num", "is_alive"], ticks=ticks)
    # for row in ticks_df.itertuples():
        # involved_players = event_df[event_df["tick"] - TICK_NEG_OFFSET == (row.tick)].filter(["user_steamid", "attacker_steamid"])
        # if str(row.steamid) in involved_players.values:
        #     print(row)

    console = CS2Console("127.0.0.1", 1212)

    await console.start()

    # Password
    await console.send(ConsoleCommands.login("careful854"))

    # Load parsed demo
    await console.send(ConsoleCommands.playdemo_from_demos(parsed_demo))

    await console.wait_for_command(ConsoleReturns.state_changed_from_loading_to_ingame, 3.0)

    # Demo view settings
    await console.send(ConsoleCommands.see_hud(False), 0.1)
    await console.send(ConsoleCommands.toggle_demoui(), 0.1)
    await console.send(ConsoleCommands.pause())
    await console.wait_for_command(ConsoleReturns.demo_paused)

    await create_images(ticks, event_df, ticks_df, console)

async def write_tick_data(ticks: list[int], event_df: DataFrame, ticks_df: DataFrame) -> None:
    for tick in ticks:
        tickinfo = ticks_df[ticks_df["tick"] == tick]
        eventinfo = event_df[event_df["tick"] - TICK_NEG_OFFSET == tick]
        if (eventinfo is None):
            continue

        # Store data in json
        tick_player_info_file = open(f"{TICKINFO_PATH}/info_{tick}.json","w+")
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
                info_is_this_perspective=(str(player_tick["steamid"].item())==str(eventinfo["attacker_steamid"].item())),
                weapon=player_tick["active_weapon_name"] if type(player_tick["active_weapon_name"]) is str else "N/A"
            )

            players.append(entry)

        json.dump([player.model_dump() for player in players], tick_player_info_file, indent=4)
        tick_player_info_file.close()

async def create_images(ticks: list[int], event_df: DataFrame, ticks_df: DataFrame, console: CS2Console) -> None:
    for tick in ticks:
        tickinfo = ticks_df[ticks_df["tick"] == tick]
        eventinfo = event_df[event_df["tick"] - TICK_NEG_OFFSET == tick]
        if (eventinfo is None):
            continue

        await console.send(ConsoleCommands.spectate_player(eventinfo["attacker_name"].item()))

        for i in range(TICKS_TO_MOVE - 1, 0, -1):
            await console.send(ConsoleCommands.goto_tick(tick-i), 0.2)

        await console.wait_for_command(ConsoleReturns.demo_skip_finish, 0.5)

        await console.send(ConsoleCommands.create_images("tick_" + str(tick) + "_"), 0.1)
        await console.wait_for_command(ConsoleReturns.movie_finish)

        await toggle_hitboxes_except_attacker(tickinfo=tickinfo,attacker_ent_id=eventinfo["attacker_entity_id"].item(), console=console)    
        await console.send(ConsoleCommands.create_images("tick_" + str(tick) + "_hitbox_"), 0.1)
        await console.wait_for_command(ConsoleReturns.movie_finish)
        await toggle_hitboxes_except_attacker(tickinfo=tickinfo,attacker_ent_id=eventinfo["attacker_entity_id"].item(), console=console)

if __name__ == "__main__":
    asyncio.run(test())