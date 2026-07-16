"""模擬 ESP32 觸發器:對 {prefix}/events/{device_id} 發布一則控制事件。

範例
publish_event.py 3fa85f64-5717-4562-b3fc-2c963f66afa6 '{\"power\": true}'
"""
import argparse
import asyncio
import json
import logging
import sys

import aiomqtt

# aiomqtt 需要 SelectorEventLoop;Windows 預設的 ProactorEventLoop 不支援
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("publish_event")


async def publish(host: str, port: int, topic: str, payload: str) -> None:
    async with aiomqtt.Client(host, port=port) as client:
        await client.publish(topic, payload)
        logger.info("已發布 %s -> %s", topic, payload)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="發布 MQTT 控制事件(模擬 ESP32)")
    parser.add_argument("device_id", help="目標設備 id(UUID)")
    parser.add_argument("payload", help='控制指令 JSON,例如 {"power": true}')
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--prefix", default="homekit")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        json.loads(args.payload)
    except json.JSONDecodeError as exc:
        logger.error("payload 不是合法 JSON: %s", exc)
        sys.exit(1)
    topic = f"{args.prefix}/events/{args.device_id}"
    asyncio.run(publish(args.host, args.port, topic, args.payload))


if __name__ == "__main__":
    main()
