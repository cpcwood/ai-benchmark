import json
from pathlib import Path

SPEC = Path(__file__).resolve().parent / "spec"
SHOWN_FAILURES = 20


def main() -> None:
    cases = [
        case
        for path in sorted(SPEC.glob("*.json"))
        for case in json.loads(path.read_text())
    ]
    failures = [case["name"] for case in cases if not passes(case)]
    for name in failures[:SHOWN_FAILURES]:
        print("FAIL", name)
    print(json.dumps({"passed": len(cases) - len(failures), "total": len(cases)}))


def passes(case: dict) -> bool:
    try:
        import solution

        result = getattr(solution, case["call"])(*case["arguments"])
    # Any crash in the solution counts as a failed case.
    except Exception:  # noqa: BLE001
        return False
    expected = case["expected"]
    return type(result) is type(expected) and result == expected


if __name__ == "__main__":
    main()
