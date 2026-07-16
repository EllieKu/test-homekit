"""後端啟動入口。

Windows 上必須用此腳本啟動(而非 `python -m uvicorn`):
- aiomqtt 需要 SelectorEventLoop 的 add_reader/add_writer
- uvicorn 在 Windows 會強制使用 ProactorEventLoop(見 uvicorn/loops/asyncio.py)
因此這裡自行以 asyncio.run 驅動 uvicorn Server,確保跑在 SelectorEventLoop 上。
"""
import asyncio
import sys

import uvicorn

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


async def main() -> None:
    config = uvicorn.Config("app.main:app", host="127.0.0.1", port=8000)
    await uvicorn.Server(config).serve()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
