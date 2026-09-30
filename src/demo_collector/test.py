import asyncio

class CS2_Console:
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

    async def send(self, cmd: str | list[str]):
        await self.send_queue.put(cmd)

    async def read(self):
        return await self.read_queue.get()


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


    

async def main():
    console = CS2_Console("127.0.0.1", 1212)

    await console.start()

    async def print_loop(terminal: CS2_Console):
        while terminal:
            line = await terminal.read()
            print(line)

    await asyncio.sleep(5.0)

    asyncio.create_task(print_loop(console))

    await console.send("PASS careful854")

    await asyncio.sleep(5.0)

    await console.send("demo_resume")

    await asyncio.sleep(5.0)

    await console.send("demo_pause")

    await asyncio.Event().wait()


asyncio.run(main())