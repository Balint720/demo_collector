import asyncio

from demoparser2 import DemoParser
from pandas import DataFrame
from cs2_console import CS2Console, ConsoleCommands, ConsoleReturns
import re

DEMO_PATH = "/home/ram/.local/share/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/demos"
TICK_NEG_OFFSET = 6

def get_rows_with_tick(data: DataFrame, tick: int) -> DataFrame:
    return data[data["tick"] == tick]

async def toggle_hitboxes_except_attacker(tickinfo: DataFrame, attacker_ent_id: int, console: CS2Console) -> int:
    for i in tickinfo[tickinfo["entity_id"] != attacker_ent_id]["entity_id"]:
        await console.send(ConsoleCommands.toggle_hitbox(i), 0.01)

    return 0

async def test() -> None:
    parsed_demo : str = "benched-gods-vs-banda-chuya-m1-cache.dem"
    parser = DemoParser(f"{DEMO_PATH}/{parsed_demo}")
    event_df = parser.parse_event("player_death", player=["X", "Y", "Z", "pitch", "yaw", "steamid", "entity_id"], other=["tick"])
    ticks : list[int] = event_df["tick"].to_list()
    for i in range(ticks.__len__()):
        ticks[i] -= TICK_NEG_OFFSET
    ticks_df = parser.parse_ticks(["X", "Y", "Z", "pitch", "yaw", "entity_id"], ticks=ticks)
    for row in ticks_df.itertuples():
        involved_players = event_df[event_df["tick"] - TICK_NEG_OFFSET == (row.tick)].filter(["user_steamid", "attacker_steamid"])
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

    for tick in ticks:
        tickinfo = ticks_df[ticks_df["tick"] == tick]
        eventinfo = event_df[event_df["tick"] - TICK_NEG_OFFSET == tick]
        if (eventinfo is None):
            continue

        await console.send(ConsoleCommands.goto_tick(tick))
        await console.send(ConsoleCommands.goto_tick(tick+1))

        await console.wait_for_command(ConsoleReturns.demo_skip_finish)

        await console.send(ConsoleCommands.spectate_player(eventinfo["attacker_name"].item()))

        await console.send(ConsoleCommands.create_images("test_" + str(tick)), 0.1)
        await toggle_hitboxes_except_attacker(tickinfo=tickinfo,attacker_ent_id=eventinfo["attacker_entity_id"].item(), console=console)
            
        await console.send(ConsoleCommands.create_images("test_" + str(tick) + "_hitbox"), 0.1)
        await toggle_hitboxes_except_attacker(tickinfo=tickinfo,attacker_ent_id=eventinfo["attacker_entity_id"].item(), console=console)

if __name__ == "__main__":
    asyncio.run(test())