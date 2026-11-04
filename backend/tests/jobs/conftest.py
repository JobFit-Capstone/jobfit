import json

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--show-normalized-text",
        action="store_true",
        default=False,
        help="print cleaned text examples from the job normalizer tests",
    )


@pytest.fixture
def show_normalized_text(request):
    if not request.config.getoption("--show-normalized-text"):
        return lambda label, text: None

    def display(label: str, value) -> None:
        if isinstance(value, str):
            rendered = value
        else:
            rendered = json.dumps(value, ensure_ascii=False, indent=2)
        print(f"\n--- {label} ---\n{rendered}")

    return display
