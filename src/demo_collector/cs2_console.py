import asyncio
from re import search as regex_search, Pattern

COMMAND_SEND_DELAY_DEFAULT = 0.1
COMMAND_READ_DELAY_DEFAULT = 0.1

CONSOLE_PASSWORD = "careful854"

class ConsoleCommands:
    @staticmethod
    def toggle_demoui():
        return "demoui"

    @staticmethod
    def toggle_hitbox(ent_id: int | str) -> str:
        return f"cl_ent_hitbox {ent_id}"

    @staticmethod
    def set_ragdoll_limit(max_ragdolls: int) -> str:
        return f"cl_ragdoll_limit {max_ragdolls}"

    @staticmethod
    def goto_tick(tick: int | str) -> str:
        return f"demo_gototick {tick}"

    @staticmethod
    def create_image_movie(name: str) -> list[str]:
        return [
            f"startmovie {name} png framerate 1",
            f"endmovie"
        ]

    @staticmethod
    def create_image_screenshot(name: str) -> str:
        return f"png_screenshot {name}"

    @staticmethod
    def pause() -> str:
        return "demo_pause"

    @staticmethod
    def resume() -> str:
        return "demo_resume"

    @staticmethod
    def see_hud(drawn: bool) -> str:
        val = "true" if drawn else "false"
        return f"cl_drawhud {val}"

    @staticmethod
    def playdemo_from_demos(path: str):
        return f"playdemo demos/{path}"

    @staticmethod
    def playdemo_full_path(path: str):
        return f"playdemo {path}"

    @staticmethod
    def login(password: str):
        return f"PASS {password}"

    @staticmethod
    def spectate_player(name: str):
        return f"spec_player {name}"

    @staticmethod
    def enable_cheats():
        return "sv_cheats true"

    @staticmethod
    def pause_at_servertick(tick: str | int):
        return f"demo_pauseatservertick {str(tick)}"

class ConsoleReturns:
    state_changed_from_loading_to_ingame = "ChangeGameUIState: CSGO_GAME_UI_STATE_LOADINGSCREEN -> CSGO_GAME_UI_STATE_INGAME"
    demo_paused = "CGameRules - paused"
    @staticmethod
    def demo_skip_finish(tick: str):
        return f"Demo Skipping finished at tick {tick}"
    movie_finish = "Finishing movie"
    screenshot_finish = "Screenshot written to:"

class CS2Console:
    @staticmethod
    async def create_login_console() -> CS2Console:
            console = CS2Console("127.0.0.1", 1212)
            await console.start()

            # Password
            await console.send(ConsoleCommands.login(CONSOLE_PASSWORD))

            return console

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port

        self.reader_stream: asyncio.StreamReader | None = None
        self.writer_stream: asyncio.StreamWriter | None = None
        
        self._send_queue = asyncio.Queue()
        self._read_queue = asyncio.Queue()
        
        self.reader_task = None
        self.writer_task = None

    async def start(self):
        self.reader_stream, self.writer_stream = await asyncio.open_connection(
                self.host,
                self.port
        )

        print("Connected")

        self.reader_task = asyncio.create_task(
            self._reader_loop()
        )
        self.writer_task = asyncio.create_task(
            self._writer_loop()
        )

    async def send(self, cmd: str | list[str], delay: float = COMMAND_SEND_DELAY_DEFAULT):
        if isinstance(cmd, list):
            for i in cmd:
                await self._send_queue.put(i)
                await asyncio.sleep(delay)
        else:
            await self._send_queue.put(cmd)
            await asyncio.sleep(delay)


    async def read(self):
        return await self._read_queue.get()

    async def wait_for_command(
        self,
        re_pattern: str | Pattern[str],
        delay: float = COMMAND_READ_DELAY_DEFAULT,
        timeout: float = 0.0,
    ) -> str | None:
        deadline = asyncio.get_running_loop().time() + timeout if timeout != 0.0 else None
        while True:
            if deadline is None:
                line = await self.read()
            else:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    return
                try:
                    line = await asyncio.wait_for(self.read(), timeout=remaining)
                except TimeoutError:
                    return

            if regex_search(re_pattern, line) is not None:
                await asyncio.sleep(delay)
                return line

        


    async def _reader_loop(self):
        while self.reader_stream:
            line = await self.reader_stream.readline()

            if not line:
                break
            
            await self._read_queue.put(line.decode().strip())

    async def _writer_loop(self):
        while self.writer_stream:
            input = await self._send_queue.get()

            print("TX:", repr(input))

            self.writer_stream.write(
                (input + "\n").encode()
            )

            await self.writer_stream.drain()
            await asyncio.sleep(COMMAND_SEND_DELAY_DEFAULT)