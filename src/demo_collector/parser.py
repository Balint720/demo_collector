from demoparser2 import DemoParser

DEMO_PATH = "raw_demos"

def test() -> None:
    parser = DemoParser(f"{DEMO_PATH}/inox-division-vs-ex-zero-tenacity-m1-cache.dem")
    event_df = parser.parse_event("player_death", player=["X", "Y", "Z", "pitch", "yaw", "steamid"], other=["tick"])
    ticks : list[int] = event_df["tick"].to_list()
    for i in range(ticks.__len__()):
        ticks[i] -= 5
    ticks_df = parser.parse_ticks(["X", "Y", "Z", "pitch", "yaw"], ticks=ticks)
    for row in ticks_df.itertuples():
        involved_players = event_df[event_df["tick"] - 5 == (row.tick)].filter(["user_steamid", "attacker_steamid"])
        if str(row.steamid) in involved_players.values:
            print(row)


def parse() -> None:
    test()