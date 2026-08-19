from __future__ import annotations

from .model import OpenAICompatibleModel


def main() -> None:
    model = OpenAICompatibleModel.from_env()
    answer = model.complete(
        [
            {"role": "system", "content": "Reply with exactly OK."},
            {"role": "user", "content": "Connectivity check"},
        ]
    )
    print(f"API connection succeeded. Model replied: {answer[:100]}")


if __name__ == "__main__":
    main()

