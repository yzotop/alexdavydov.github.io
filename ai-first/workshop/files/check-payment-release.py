"""Check the release rule on the Lena payments exercise from the workshop kit."""

import sys


def new_wrong_matches(audit):
    """Find assignments to a wrong order introduced by the change."""
    return [
        row
        for row in audit
        if row["after"] is not None
        and row["after"] != row["before"]
        and row["after"] != row["expected"]
    ]


def main():
    try:
        from replay import main as replay_comparison

        comparison = replay_comparison()
        totals = comparison["monday_totals"]
        added_correct = totals["с правкой"]["верно"] - totals["без правки"]["верно"]
        wrong = new_wrong_matches(comparison["audit"])
        for label in ("без правки", "с правкой"):
            counts = totals[label]
            print(
                f"{label}: {counts['верно']} верных, "
                f"{counts['ошибка']} ошибочных, {counts['без пары']} без пары"
            )
    except (ImportError, OSError, ValueError, KeyError, TypeError, AssertionError) as error:
        print(f"Проверка входов не выполнена: {error or type(error).__name__}", file=sys.stderr)
        return 2

    print(f"Изменение числа верных пар: {added_correct:+d}")
    for row in wrong:
        print(f"{row['payment']}: получен {row['after']}, ожидался {row['expected']}")
    if wrong:
        print("Проверка выпуска не пройдена. Оставьте рабочую версию.")
        return 1
    print("Проверка выпуска пройдена.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
