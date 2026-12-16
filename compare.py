"""Compare the same topics locally without rendering or changing release history."""
import argparse
import itertools
import time

import requests

import config
import rewrite
import sources


def compare(posts):
    for post in posts:
        for name, model in config.MODELS.items():
            row = [post["title"], name, model]
            if not config.api_key(model):
                yield row + ["Нет ключа"]
                continue
            start = time.monotonic()
            try:
                draft = rewrite.adapt(post, [], models=[model])
                if draft:
                    row += [draft["title"], *[p["text"] for p in draft["parts"]],
                            "Редактор — " + str(draft["review"])]
                else:
                    row.append("Сценарий отклонён")
            except (ValueError, RuntimeError, requests.RequestException) as exc:
                row.append(str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__)
            yield row + [f"{time.monotonic()-start:.1f} с"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=3, choices=range(1, 201), metavar="N")
    args = parser.parse_args()
    if not all(config.api_key(m) for m in config.MODELS.values()):
        parser.error("Для сравнения заполни GROQ_API_KEY и NVIDIA_API_KEY в .env")
    config.OUT_DIR.mkdir(exist_ok=True)
    target = config.OUT_DIR / "comparison.txt"
    with target.open("w", encoding="utf-8") as report:
        for result in compare(itertools.islice(sources.bank(set()), args.n)):
            print(*result, sep="\n", end="\n\n", file=report, flush=True)
            print(result[1], result[3], result[-1], flush=True)
    print(target)
