import asyncio

from demoparser2 import DemoParser
from cs2_console import CS2Console
import re

DEMO_PATH = "/home/ram/.local/share/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/demos"
TICK_NEG_OFFSET = -5

COMMAND_SEND_DELAY = 1
COMMAND_READ_DELAY = 0.1

async def test() -> None:
    parsed_demo : str = "benched-gods-vs-banda-chuya-m1-cache.dem"
    parser = DemoParser(f"{DEMO_PATH}/{parsed_demo}")
    event_df = parser.parse_event("player_death", player=["X", "Y", "Z", "pitch", "yaw", "steamid"], other=["tick"])
    ticks : list[int] = event_df["tick"].to_list()
    for i in range(ticks.__len__()):
        ticks[i] -= TICK_NEG_OFFSET
    ticks_df = parser.parse_ticks(["X", "Y", "Z", "pitch", "yaw", "entity_id"], ticks=ticks)
    for row in ticks_df.itertuples():
        involved_players = event_df[event_df["tick"] - TICK_NEG_OFFSET == (row.tick)].filter(["user_steamid", "attacker_steamid"])
        if str(row.steamid) in involved_players.values:
            print(row)

    console = CS2Console("127.0.0.1", 1212)

    await console.start()

    # Password
    await console.send("PASS careful854")

    # Load parsed demo
    await console.send(f"playdemo demos/{parsed_demo}")

    await console.wait_for_command("ChangeGameUIState: CSGO_GAME_UI_STATE_LOADINGSCREEN -> CSGO_GAME_UI_STATE_INGAME", 3.0)

    await console.send("cl_drawhud false", 0.1)
    await console.send("demoui", 0.1)

    await console.send("demo_pause")

    await console.wait_for_command("CGameRules - paused")

    await console.send(f"demo_gototick {ticks_df["tick"][0]}")

    await console.wait_for_command(f"Demo Skipping finished at tick {ticks_df["tick"][0]}")

    await console.send("startmovie test png framerate 1", 0.1)
    await console.send("endmovie")
    await console.send("cl_hitbox_debug true")
    await console.send("startmovie test png framerate 1", 0.1)
    await console.send("endmovie")
    await console.send("cl_hitbox_debug false")

if __name__ == "__main__":
    asyncio.run(test())