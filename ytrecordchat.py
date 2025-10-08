import argparse
import time

from datetime import datetime
from pathlib import Path

import ytchat as ytc


def log(message: str, warning=False):
    print(f"[{datetime.now()}]: {message}")


def warn(message: str):
    print(f"\033[93m[{datetime.now()}]: {message}\033[0m")


def live_record(chat: ytc.Chat, output_path: Path, dt=1):
    log(f"Started live chat recording")

    last_new_chat_time = time.time()
    is_stale = False
    STALE_TIME = 120

    connection_retries = 0
    MAX_CONNECTION_RETRIES = 3

    while True:
        try:
            new_history = chat.fetch()

            if len(new_history) > 0:
                if is_stale:
                    log(f"{len(new_history)} new chat messages after going stale")

                last_new_chat_time = time.time()
                is_stale = False
            elif time.time() - last_new_chat_time > STALE_TIME and not is_stale:
                is_stale = True

                # Warn user that the chat is going stale, which could be a slow chat or
                # a bug within this program.
                warn(f"No new chats have been seen for over {STALE_TIME} seconds")

            chat.write_history(output_path)

            connection_retries = 0
            time.sleep(dt)
        except ConnectionError as e:
            if connection_retries > 3:
                warn("Exceed max connection retries")
                break
            else:
                warn(f"Encountered ConnectionError: {e}")
                warn(
                    f"Retrying ({connection_retries + 1}/{MAX_CONNECTION_RETRIES}) in 3 seconds"
                )
                connection_retries += 1
                time.sleep(3)
        except Exception as e:
            warn(f"Encountered exception: {e}")
            warn(f"Breaking out of loop after exception")
            break

    log(f"Stopped live chat recording at {datetime.now()}")


def main():
    parser = argparse.ArgumentParser(description="YouTube Live Chat Recorder")
    parser.add_argument("url", help="YouTube live stream URL")
    parser.add_argument(
        "-o", "--output", help="Output file name (default: <live_id>.json)"
    )
    parser.add_argument(
        "-c",
        "--chat",
        choices=["top", "live"],
        default="live",
        help="Chat type: 'top' for top chat, 'live' for live chat (default: live)",
    )

    args = parser.parse_args()

    if args.chat == "top":
        log("Using Top chat")
    else:
        log("Using live chat")

    chat = ytc.Chat(args.url, args.chat == "top")

    output_path = args.output if args.output else f"{chat.options.live_id}.json"

    if Path(output_path).exists():
        log(f"Loading existing history from {output_path}")

        does_history_intersect, new_chat_count = chat.load_history(output_path)

        if len(chat.history) > 0:
            latest_timestamp_usec = ytc.get_timestamp_usec(chat.history[-1])

            log(
                f"Found previous data that ended at [{datetime.fromtimestamp(latest_timestamp_usec / 1_000_000)}]"
            )

        if does_history_intersect:
            log(f"[{datetime.now()}] Added {new_chat_count} new chats")
        else:
            warn(
                "All chat history from the server is newer, meaning there might be missed messages in between recovered data and current data!"
            )

    if chat.options.is_replay:
        log("Stream is offline")
        raise NotImplemented("Replay and live chat history merging not implemented")
    else:
        live_record(chat, output_path)


if __name__ == "__main__":
    main()
