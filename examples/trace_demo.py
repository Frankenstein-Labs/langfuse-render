"""Send a first trace to a self-hosted Langfuse instance.

Requires: pip install langfuse
Env: LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST
"""

import os
import time

from langfuse import observe

REQUIRED = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_HOST")
missing = [k for k in REQUIRED if not os.environ.get(k)]
if missing:
    raise SystemExit(f"Missing env vars: {', '.join(missing)}")


@observe()
def retrieve(question: str) -> list[str]:
    time.sleep(0.05)
    return ["Langfuse stores traces in ClickHouse.", "Events are queued in Redis."]


@observe()
def answer(question: str) -> str:
    docs = retrieve(question)
    return f"Question: {question}\n" + "\n".join(f"- {d}" for d in docs)


@observe()
def main() -> None:
    print(answer("Where does Langfuse store traces?"))


if __name__ == "__main__":
    main()
