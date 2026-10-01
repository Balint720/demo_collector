import asyncio
from re import search as regex_search, Pattern

SLEEP_TIME = 0.1

class CS2Console:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port

        self.reader_stream: asyncio.StreamReader | None = None
        self.writer_stream: asyncio.StreamWriter | None = None
        
        self.send_queue = asyncio.Queue()
        self.read_queue = asyncio.Queue()
        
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

    async def send(self, cmd: str | list[str], delay: float = 1):
        await self.send_queue.put(cmd)

        await asyncio.sleep(delay)


    async def read(self):
        return await self.read_queue.get()

    async def wait_for_command(self, re_pattern: str | Pattern[str], delay: float = 0.1):
        line = await self.read()
        while regex_search(re_pattern, line) is None:
            line = await self.read()

        await asyncio.sleep(delay)


    async def _reader_loop(self):
        while self.reader_stream:
            line = await self.reader_stream.readline()

            if not line:
                break
            
            await self.read_queue.put(line.decode().strip())

    async def _writer_loop(self):
        while self.writer_stream:
            input = await self.send_queue.get()

            print("TX:", repr(input))

            self.writer_stream.write(
                (input + "\n").encode()
            )

            await self.writer_stream.drain()