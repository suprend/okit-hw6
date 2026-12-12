"""Run the homework checks and write their results to a Markdown report."""

import argparse
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEM_TEST = "tests/ru/hse/client/TestServerClientSystem.py"


def commands(unit_only: bool) -> list[tuple[str, list[str]]]:
    vulture = ["vulture", "src"]
    whitelist = "vulture_whitelist.py"
    if (ROOT / whitelist).is_file():
        vulture.append(whitelist)

    pytest = ["pytest"]
    if unit_only:
        pytest.append(f"--ignore={SYSTEM_TEST}")

    checks = [
        ("Black", ["black", "--check", "--diff", "src", "tests"]),
        ("Flake8", ["flake8", "src", "--extend-ignore=CCR001"]),
        (
            "Cognitive complexity",
            ["flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"],
        ),
        (
            "Pyrefly",
            [
                "pyrefly",
                "check",
                "--config",
                "pyrefly.toml",
                "--python-interpreter-path",
                sys.executable,
            ],
        ),
        ("Vulture", vulture),
        ("Bandit", ["bandit", "--recursive", "src"]),
        ("pytest", pytest),
    ]
    return [(name, [sys.executable, "-m", *args]) for name, args in checks]


def fenced(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    text = text.removesuffix("\n")
    return f"{fence}\n{text}\n{fence}\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("static-analysis.md"))
    parser.add_argument(
        "--unit-only",
        action="store_true",
        help=f"Run pytest with --ignore={SYSTEM_TEST}.",
    )
    args = parser.parse_args()

    env = {**os.environ, "PYTHONUTF8": "1"}
    rows = [
        "# Static analysis and tests\n\n",
        "| Check | Exit code |\n",
        "| --- | ---: |\n",
    ]
    details = []
    failed = False
    for name, command in commands(args.unit_only):
        try:
            result = subprocess.run(
                command,
                cwd=ROOT,
                env=env,
                check=False,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
            )
            status, stdout, stderr = result.returncode, result.stdout, result.stderr
        except OSError as error:
            status, stdout, stderr = 1, "", f"Could not start command: {error}"

        print(f"{name}: {status}", flush=True)
        failed = failed or status != 0
        rows.append(f"| {name} | {status} |\n")
        details.extend(
            (
                f"\n## {name}\n\n",
                "Command\n\n",
                fenced(shlex.join(command)),
                f"\nExit code: {status}\n",
                "\nStandard output\n\n",
                fenced(stdout),
                "\nStandard error\n\n",
                fenced(stderr),
            )
        )

    args.output.write_text("".join(rows + details), encoding="utf-8", newline="\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
