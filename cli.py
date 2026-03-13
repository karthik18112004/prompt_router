#!/usr/bin/env python3
"""
CLI for the LLM Prompt Router.

Usage:
    python cli.py                    # interactive REPL
    python cli.py "your message"     # single message
    python cli.py --test             # run the 15+ test messages
"""

import argparse
import sys
from router import handle_message

INTENT_ICONS = {
    "code": "🧑‍💻",
    "data": "📊",
    "writing": "✍️",
    "career": "💼",
    "unclear": "🤔",
}

TEST_MESSAGES = [
    "how do i sort a list of objects in python?",
    "explain this sql query for me",
    "This paragraph sounds awkward, can you help me fix it?",
    "I'm preparing for a job interview, any tips?",
    "what's the average of these numbers: 12, 45, 23, 67, 34",
    "Help me make this better.",
    "I need to write a function that takes a user id and returns their profile, but also i need help with my resume.",
    "hey",
    "Can you write me a poem about clouds?",
    "Rewrite this sentence to be more professional.",
    "I'm not sure what to do with my career.",
    "what is a pivot table",
    "fxi thsi bug pls: for i in range(10) print(i)",
    "How do I structure a cover letter?",
    "My boss says my writing is too verbose.",
    # Bonus edge cases
    "@code Fix this bug: def add(a,b) return a+b",
    "SELECT * FROM users WHERE id = 1 -- what does this return?",
    "x",  # very short input
]


def display_result(message: str, result: dict) -> None:
    icon = INTENT_ICONS.get(result["intent"], "❓")
    print("\n" + "─" * 60)
    print(f"📥  Input    : {message[:80]}{'…' if len(message) > 80 else ''}")
    print(f"{icon}  Intent   : {result['intent']}  (confidence: {result['confidence']:.2f})")
    print("─" * 60)
    print(result["response"])
    print("─" * 60)


def interactive_mode() -> None:
    print("🔀  LLM Prompt Router  —  type 'quit' to exit")
    print("    Tip: prefix with @code / @data / @writing / @career to override routing\n")
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if not message:
            continue
        if message.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break
        result = handle_message(message)
        display_result(message, result)


def test_mode() -> None:
    print(f"🧪  Running {len(TEST_MESSAGES)} test messages…\n")
    for i, msg in enumerate(TEST_MESSAGES, 1):
        print(f"\n[{i}/{len(TEST_MESSAGES)}] Testing: {msg[:70]}")
        result = handle_message(msg)
        icon = INTENT_ICONS.get(result["intent"], "❓")
        print(f"  {icon} Intent: {result['intent']} ({result['confidence']:.2f})")
        # Print just the first 150 chars of the response to keep output manageable
        preview = result["response"].replace("\n", " ")[:150]
        print(f"  💬 Response preview: {preview}…" if len(result["response"]) > 150 else f"  💬 Response: {preview}")
    print("\n✅  All tests complete. Full responses saved to route_log.jsonl")


def main() -> None:
    parser = argparse.ArgumentParser(description="LLM Prompt Router CLI")
    parser.add_argument("message", nargs="?", help="Single message to route")
    parser.add_argument("--test", action="store_true", help="Run built-in test suite")
    args = parser.parse_args()

    if args.test:
        test_mode()
    elif args.message:
        result = handle_message(args.message)
        display_result(args.message, result)
    else:
        interactive_mode()


if __name__ == "__main__":
    main()
