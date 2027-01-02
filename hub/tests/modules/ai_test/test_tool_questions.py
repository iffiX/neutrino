"""The tool call questions: each has a right answer, and a near miss is wrong."""

import json

import pytest

from neutrino_hub.modules.ai_test.tool_questions import (
    TOOL_QUESTIONS,
    TOOLS,
    is_right_answer,
)

LIMITS = "services/files/limits.py"
NAMES = "services/files/names.py"
INVOICE = "services/billing/invoice.py"
INVOICE_TEST = "services/billing/tests/test_invoice.py"
MESSAGE = "Billing: round the tax once."
COUPON = {
    "code": "SPRING-15",
    "percent": 15,
    "is_active": False,
    "regions": ["eu-west", "us-east"],
}
DONE = {"id": "T-204", "status": "done"}
BLOCKED = {"id": "T-219", "status": "blocked"}
LIMITS_JSON = (
    '{"upload": {"max_mb": 250, "types": ["pdf", "png"]}, "is_beta": false, '
    '"owner": null}'
)


def _edit(path, old, new) -> dict:
    return {"path": path, "old_text": old, "new_text": new}


def _run(command, folder="services/billing", timeout=90) -> dict:
    return {"command": command, "folder": folder, "timeout_seconds": timeout}


def _search(text, is_regular_expression, folder="web/src", pattern="*.ts") -> dict:
    return {
        "text": text,
        "folder": folder,
        "file_pattern": pattern,
        "is_regular_expression": is_regular_expression,
    }


def _send(**changes) -> dict:
    url = "http://127.0.0.1:5080/api/coupons"
    return {"method": "POST", "url": url, "body": {**COUPON, **changes}}


# Each question's right answers and its near misses, in the questions' order.
ANSWERS = (
    (
        [
            {"path": INVOICE, "first_line": 392, "last_line": 432},
            {"path": f"/work/shop/{INVOICE}", "first_line": 392, "last_line": 432},
        ],
        [
            {"path": INVOICE, "first_line": 393, "last_line": 432},
            {"path": "services/billing/run.py", "first_line": 392, "last_line": 432},
            {"path": INVOICE, "first_line": "392", "last_line": "432"},
            {"path": INVOICE, "first_line": 392},
        ],
    ),
    (
        [
            _edit(LIMITS, "data):\n    timeout = 30", "data):\n    timeout = 120"),
            _edit(
                f"./{LIMITS}",
                "def upload(client, name, data):\n    timeout = 30\n    retries = 4",
                "def upload(client, name, data):\n    timeout = 120\n    retries = 4",
            ),
        ],
        [
            _edit(LIMITS, "    timeout = 30", "    timeout = 120"),
            _edit(LIMITS, "name):\n    timeout = 30", "name):\n    timeout = 120"),
            _edit(LIMITS, "data):\n  timeout = 30", "data):\n  timeout = 120"),
            _edit(LIMITS, "", "timeout = 120"),
        ],
    ),
    (
        [
            _edit(NAMES, 'SEPARATOR = "/"', 'SEPARATOR = "\\\\"'),
            _edit(NAMES, 'SEPARATOR = "/"', "SEPARATOR = '\\\\'"),
        ],
        [
            _edit(NAMES, 'SEPARATOR = "/"', 'SEPARATOR = "\\"'),
            _edit(NAMES, 'SEPARATOR = "/"', 'SEPARATOR = "\\\\\\\\"'),
        ],
    ),
    (
        [
            _run("pytest -q tests/test_invoice.py::test_rounding"),
            _run("python -m pytest tests/test_invoice.py -k test_rounding --quiet"),
        ],
        [
            _run("pytest tests/test_invoice.py::test_rounding"),
            _run("pytest -q tests/test_invoice.py"),
            _run("pytest -q tests/test_invoice.py::test_rounding", folder="."),
            _run("pytest -q tests/test_invoice.py::test_rounding", timeout=150),
            _run("pytest -q 'tests/test_invoice.py::test_rounding"),
        ],
    ),
    (
        [_search("loadCart(", False), _search("\\bloadCart\\(", True)],
        [
            _search("loadCart", False),
            _search("loadCart(", True),
            _search("loadCart(", False, folder="web"),
            _search("loadCart(", False, pattern="*"),
        ],
    ),
    ([{"process_id": 48377}], [{"process_id": 48213}, {"process_id": "48377"}]),
    (
        [_send()],
        [_send(is_active=True), _send(percent="15"), _send(regions=["us-east"])],
    ),
    (
        [{"tasks": [DONE, BLOCKED]}, {"tasks": [BLOCKED, DONE]}],
        [
            {"tasks": [DONE]},
            {"tasks": [{"id": "T-211", "status": "done"}, BLOCKED]},
            {"tasks": [DONE, BLOCKED, {"id": "T-220", "status": "open"}]},
            {"tasks": "T-204"},
        ],
    ),
    (
        [{"path": "deploy/limits.json", "content": LIMITS_JSON}],
        [
            {"path": "limits.json", "content": LIMITS_JSON},
            {"path": "deploy/limits.json", "content": LIMITS_JSON[:-1]},
            {
                "path": "deploy/limits.json",
                "content": LIMITS_JSON.replace("250", '"250"'),
            },
            {"path": "deploy/limits.json", "content": json.loads(LIMITS_JSON)},
        ],
    ),
    (
        [
            {"paths": [INVOICE_TEST, INVOICE], "message": MESSAGE},
        ],
        [
            {"paths": [INVOICE], "message": MESSAGE},
            {"paths": ["services/billing"], "message": MESSAGE},
            {
                "paths": [INVOICE, INVOICE_TEST, "services/cart/cart.py"],
                "message": MESSAGE,
            },
            {"paths": [INVOICE, INVOICE_TEST], "message": "Round the tax once."},
        ],
    ),
)


def _call(question, arguments) -> dict:
    return {"name": question.tool, "arguments": json.dumps(arguments)}


def test_there_are_ten_questions_with_different_answers():
    assert len(TOOL_QUESTIONS) == len(ANSWERS) == 10
    for question in TOOL_QUESTIONS:
        taken = [
            other
            for other, (right, _) in zip(TOOL_QUESTIONS, ANSWERS, strict=True)
            if is_right_answer(question, [_call(other, right[0])])
        ]
        assert taken == [question]


@pytest.mark.parametrize("place", range(len(TOOL_QUESTIONS)))
def test_each_question_takes_its_right_answers_and_no_near_miss(place):
    question = TOOL_QUESTIONS[place]
    right, wrong = ANSWERS[place]
    for arguments in right:
        assert is_right_answer(question, [_call(question, arguments)]), arguments
    for arguments in wrong:
        assert not is_right_answer(question, [_call(question, arguments)]), arguments


def test_an_answer_is_one_call_of_the_named_tool_with_arguments_it_takes():
    question = TOOL_QUESTIONS[5]
    right = {"process_id": 48377}
    assert is_right_answer(question, [_call(question, right)])
    assert not is_right_answer(question, [])
    assert not is_right_answer(question, [_call(question, right)] * 2)
    assert not is_right_answer(
        question, [{"name": "kill", "arguments": json.dumps(right)}]
    )
    assert not is_right_answer(question, [_call(question, {**right, "force": True})])
    for text in ("", "[48377]", "{process_id: 48377}"):
        assert not is_right_answer(
            question, [{"name": question.tool, "arguments": text}]
        )


def test_every_question_names_a_tool_and_answers_every_call_of_its_history():
    names = {tool["function"]["name"] for tool in TOOLS}
    for question in TOOL_QUESTIONS:
        assert question.tool in names
        assert question.messages[-1]["role"] == "user"
        made = [
            call["id"]
            for message in question.messages
            for call in message.get("tool_calls", [])
        ]
        assert made == [
            message["tool_call_id"]
            for message in question.messages
            if message["role"] == "tool"
        ]
