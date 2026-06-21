"""Command-line interface for headless research runs."""

from __future__ import annotations

import argparse
import logging
import sys
import time
import uuid

from dotenv import load_dotenv

from deep_researcher.config.models import get_model_by_id
from deep_researcher.config.settings import get_settings
from deep_researcher.runtime.executor import ResearchExecutor
from deep_researcher.runtime.stream_parser import EventKind

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deep Researcher — autonomous multi-agent research agent",
    )
    parser.add_argument(
        "--query",
        "-q",
        help="Research question to investigate",
    )
    parser.add_argument(
        "--model",
        "-m",
        default="anthropic:claude-sonnet-4-0",
        help="Model id (default: anthropic:claude-sonnet-4-0)",
    )
    parser.add_argument(
        "--compute",
        "-c",
        default=None,
        help="Compute allocation value (reasoning_effort, thinking_budget, etc.)",
    )
    parser.add_argument(
        "--thread-id",
        "-t",
        default=None,
        help="Thread id for checkpoint resume",
    )
    parser.add_argument(
        "--timeout",
        default=None,
        type=int,
        help="Wall-clock timeout in seconds (default: DEEP_RESEARCHER_RUN_TIMEOUT_SECONDS)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Print stream events to stdout",
    )
    return parser


def _print_event(event: object) -> None:
    from deep_researcher.runtime.stream_parser import StreamEvent

    if not isinstance(event, StreamEvent):
        return
    if event.kind == EventKind.TOOL_CALL:
        print(f"[tool] {event.tool_name}: {event.content[:200]}")
    elif event.kind == EventKind.SUBAGENT:
        print(f"[subagent] {event.content[:200]}")
    elif event.kind == EventKind.TODO_UPDATE:
        print(f"[todo] {event.content[:200]}")
    elif event.kind == EventKind.MESSAGE and event.content:
        print(f"[message] {event.content[:300]}")


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.query:
        parser.print_help()
        return 0

    model_spec = get_model_by_id(args.model)
    if model_spec is None:
        logger.error("Unknown model: %s", args.model)
        return 1

    compute_value: str | int | None = args.compute
    if compute_value is not None and model_spec.compute_param == "thinking_budget":
        compute_value = int(compute_value)

    settings = get_settings()
    if args.timeout is not None:
        settings = settings.model_copy(update={"run_timeout_seconds": args.timeout})

    thread_id = args.thread_id or str(uuid.uuid4())
    executor = ResearchExecutor(settings=settings)

    def on_event(event: object) -> None:
        if args.verbose:
            _print_event(event)

    run = executor.start_run(
        query=args.query,
        model_spec=model_spec,
        compute_value=compute_value,
        thread_id=thread_id,
        on_event=on_event if args.verbose else None,
    )

    deadline = time.monotonic() + settings.run_timeout_seconds + 5
    while run.running:
        if time.monotonic() > deadline:
            logger.error("CLI wait exceeded configured timeout")
            return 1
        time.sleep(0.5)

    if run.error:
        logger.error("Run failed: %s", run.error)
        return 1

    if run.final_report:
        print("\n" + "=" * 80)
        print("FINAL REPORT")
        print("=" * 80 + "\n")
        print(run.final_report)
    elif run.messages:
        for msg in run.messages:
            if msg["role"] == "assistant":
                print(msg["content"])
                break

    print(f"\nThread ID: {thread_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
