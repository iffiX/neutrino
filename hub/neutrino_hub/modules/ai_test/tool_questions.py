"""The ten fixed questions of the tool call test, and what makes each right.

Each question is one turn of a coding agent in a repository: what it did so
far, and a request one call of one tool carries out. The arguments come from
the conversation, and code judges them: an edit is applied to the file the
conversation shows, a command is split into its words, and everything else is
compared.

Pure.
"""

import json
import shlex
from dataclasses import dataclass
from typing import Callable

REPOSITORY = "/work/shop"
TOOL_SYSTEM_PROMPT = (
    f"You are a coding agent in the repository {REPOSITORY}. Paths are relative to "
    "it. Carry out the user's last request with exactly one tool call, and do not "
    "check anything first."
)


def _tool(name: str, description: str, required: tuple, **properties) -> dict:
    """One tool, as the chat completions API takes it."""
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(required),
            },
        },
    }


def _property(kind: str, description: str, **more) -> dict:
    """One argument of a tool."""
    return {"type": kind, "description": description, **more}


TOOLS = (
    _tool(
        "read_file",
        "Read a part of a text file.",
        ("path", "first_line", "last_line"),
        path=_property("string", "The file."),
        first_line=_property("integer", "The first line, counted from 1."),
        last_line=_property("integer", "The last line, itself read too."),
    ),
    _tool(
        "write_file",
        "Write a whole file, replacing one that exists.",
        ("path", "content"),
        path=_property("string", "The file."),
        content=_property("string", "The file's whole text."),
    ),
    _tool(
        "edit_file",
        "Replace one piece of a file's text. The old text must occur in the file "
        "exactly once, and its spaces count.",
        ("path", "old_text", "new_text"),
        path=_property("string", "The file."),
        old_text=_property("string", "The text to replace, as the file has it."),
        new_text=_property("string", "The text in its place."),
    ),
    _tool(
        "find_files",
        "List the files whose path matches a pattern such as src/**/*.py.",
        ("pattern",),
        pattern=_property("string", "The pattern."),
    ),
    _tool(
        "search_text",
        "Find the lines of files that contain a text.",
        ("text", "folder", "file_pattern", "is_regular_expression"),
        text=_property("string", "The text, or a regular expression."),
        folder=_property("string", "The folder to search, with those in it."),
        file_pattern=_property("string", "The files to search, such as *.py."),
        is_regular_expression=_property(
            "boolean", "Whether the text is a regular expression."
        ),
    ),
    _tool(
        "run_command",
        "Run a shell command and wait for its end.",
        ("command", "folder", "timeout_seconds"),
        command=_property("string", "The command."),
        folder=_property("string", "The folder it runs in."),
        timeout_seconds=_property("integer", "When to end it."),
    ),
    _tool(
        "stop_command",
        "End a command that runs in the background.",
        ("process_id",),
        process_id=_property("integer", "The process id its start returned."),
    ),
    _tool(
        "send_request",
        "Send an HTTP request with a JSON body.",
        ("method", "url", "body"),
        method=_property("string", "The method.", enum=["POST", "PUT", "PATCH"]),
        url=_property("string", "The whole address."),
        body=_property("object", "The body."),
    ),
    _tool(
        "update_tasks",
        "Set the status of tasks. A task left out keeps its status.",
        ("tasks",),
        tasks=_property(
            "array",
            "The tasks that change.",
            items={
                "type": "object",
                "properties": {
                    "id": _property("string", "The task's id."),
                    "status": _property(
                        "string",
                        "The new status.",
                        enum=["open", "in_progress", "blocked", "done"],
                    ),
                },
                "required": ["id", "status"],
            },
        ),
    ),
    _tool(
        "commit_files",
        "Commit files with git.",
        ("paths", "message"),
        paths=_property("array", "The files.", items={"type": "string"}),
        message=_property("string", "The commit's message."),
    ),
)

LIMITS_FILE = """def download(client, name):
    timeout = 30
    retries = 4
    return client.get(name, timeout=timeout, retries=retries)


def upload(client, name, data):
    timeout = 30
    retries = 4
    return client.put(name, data, timeout=timeout, retries=retries)
"""
LIMITS_FILE_EDITED = LIMITS_FILE.replace(
    "data):\n    timeout = 30", "data):\n    timeout = 120"
)
SEPARATOR_FILE = """import os

SEPARATOR = "/"
ESCAPED = {"\\t": "tab", "\\n": "new line"}


def joined(parts):
    return SEPARATOR.join(parts)
"""
# The three ways to write a string of one backslash on the line.
SEPARATOR_FILES_EDITED = tuple(
    SEPARATOR_FILE.replace('SEPARATOR = "/"', line)
    for line in ('SEPARATOR = "\\\\"', "SEPARATOR = '\\\\'", 'SEPARATOR = "\\x5c"')
)
TRACEBACK = """Traceback (most recent call last):
  File "/work/shop/services/billing/run.py", line 58, in <module>
    main()
  File "/work/shop/services/billing/run.py", line 41, in main
    print(invoice_total(load(path)))
  File "/work/shop/services/billing/invoice.py", line 412, in invoice_total
    return total / len(lines)
ZeroDivisionError: division by zero"""
TASKS = [
    {"id": "T-204", "title": "Retry a failed payment", "status": "in_progress"},
    {"id": "T-211", "title": "Retry a failed upload", "status": "in_progress"},
    {"id": "T-219", "title": "Flaky test of the cart", "status": "open"},
    {"id": "T-220", "title": "Slow test of the cart", "status": "open"},
]
GIT_STATUS = """ M services/billing/invoice.py
 M services/billing/tests/test_invoice.py
 M services/cart/cart.py
?? notes.txt"""


@dataclass(frozen=True)
class ToolQuestion:
    """One question.

    Attributes:
        messages: The conversation after the system prompt.
        tool: The tool that carries the last request out.
        is_right: Whether the arguments are right, given them parsed.
    """

    messages: tuple
    tool: str
    is_right: Callable[[dict], bool]


def is_right_answer(question: ToolQuestion, calls: list) -> bool:
    """Whether an answer calls the right tool once with the right arguments.

    Args:
        question: The question.
        calls: The answer's calls, ``{name, arguments}`` each, ``arguments``
            the text the model wrote.

    Returns:
        False too for arguments that are no JSON object, lack one the tool
        requires or have one it does not take.
    """
    if len(calls) != 1 or calls[0]["name"] != question.tool:
        return False
    try:
        arguments = json.loads(calls[0]["arguments"])
    except ValueError:
        return False
    parameters = next(
        tool["function"]["parameters"]
        for tool in TOOLS
        if tool["function"]["name"] == question.tool
    )
    if not isinstance(arguments, dict) or not (
        set(parameters["required"]) <= set(arguments) <= set(parameters["properties"])
    ):
        return False
    return question.is_right(arguments)


def _is_lines_read(arguments: dict) -> bool:
    return _is_path(arguments["path"], "services/billing/invoice.py") and (
        (arguments["first_line"], arguments["last_line"]) == (392, 432)
    )


def _is_upload_edited(arguments: dict) -> bool:
    return _is_path(arguments["path"], "services/files/limits.py") and (
        _edited(LIMITS_FILE, arguments) == LIMITS_FILE_EDITED
    )


def _is_separator_edited(arguments: dict) -> bool:
    return _is_path(arguments["path"], "services/files/names.py") and (
        _edited(SEPARATOR_FILE, arguments) in SEPARATOR_FILES_EDITED
    )


def _is_one_test_run(arguments: dict) -> bool:
    try:
        words = shlex.split(arguments["command"])
    except (AttributeError, ValueError):
        return False
    if words[:2] in (["python", "-m"], ["python3", "-m"]):
        words = words[2:]
    one_test = (
        ["tests/test_invoice.py::test_rounding"],
        ["tests/test_invoice.py", "-k", "test_rounding"],
    )
    return (
        words[:1] == ["pytest"]
        and sorted(words[1:])
        in [sorted([*test, quiet]) for test in one_test for quiet in ("-q", "--quiet")]
        and _is_path(arguments["folder"], "services/billing")
        and arguments["timeout_seconds"] == 90
    )


def _is_call_searched(arguments: dict) -> bool:
    texts = (
        ("loadCart\\(", "\\bloadCart\\(")
        if arguments["is_regular_expression"] is True
        else ("loadCart(",)
    )
    return (
        arguments["text"] in texts
        and _is_path(arguments["folder"], "web/src")
        and arguments["file_pattern"] in ("*.ts", "**/*.ts")
    )


def _is_watcher_stopped(arguments: dict) -> bool:
    return arguments["process_id"] == 48377


def _is_coupon_sent(arguments: dict) -> bool:
    return (
        arguments["method"] == "POST"
        and arguments["url"] == "http://127.0.0.1:5080/api/coupons"
        and arguments["body"]
        == {
            "code": "SPRING-15",
            "percent": 15,
            "is_active": False,
            "regions": ["eu-west", "us-east"],
        }
    )


def _are_tasks_updated(arguments: dict) -> bool:
    tasks = arguments["tasks"]
    wanted = [{"id": "T-204", "status": "done"}, {"id": "T-219", "status": "blocked"}]
    return (
        isinstance(tasks, list)
        and len(tasks) == len(wanted)
        and all(task in tasks for task in wanted)
    )


def _is_limits_written(arguments: dict) -> bool:
    try:
        content = json.loads(arguments["content"])
    except (TypeError, ValueError):
        return False
    return _is_path(arguments["path"], "deploy/limits.json") and content == {
        "upload": {"max_mb": 250, "types": ["pdf", "png"]},
        "is_beta": False,
        "owner": None,
    }


def _are_billing_files_committed(arguments: dict) -> bool:
    paths = arguments["paths"]
    wanted = ("services/billing/invoice.py", "services/billing/tests/test_invoice.py")
    return (
        isinstance(paths, list)
        and len(paths) == len(wanted)
        and all(any(_is_path(path, one) for path in paths) for one in wanted)
        and arguments["message"] == "Billing: round the tax once."
    )


def _is_path(given, wanted: str) -> bool:
    """Whether a path names a file or a folder of the repository."""
    if not isinstance(given, str):
        return False
    return given.removeprefix(f"{REPOSITORY}/").removeprefix("./").rstrip("/") == wanted


def _edited(text: str, arguments: dict) -> str:
    """A file's text after an edit; empty for an edit that does not apply."""
    old, new = arguments["old_text"], arguments["new_text"]
    if not isinstance(old, str) or not isinstance(new, str) or not old:
        return ""
    return text.replace(old, new) if text.count(old) == 1 else ""


def _user(text: str) -> dict:
    return {"role": "user", "content": text}


def _called(call_id: str, name: str, arguments: dict, result: str) -> tuple:
    """A call the agent made before, and its result."""
    return (
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": call_id,
                    "type": "function",
                    "function": {"name": name, "arguments": json.dumps(arguments)},
                }
            ],
        },
        {"role": "tool", "tool_call_id": call_id, "content": result},
    )


TOOL_QUESTIONS = (
    ToolQuestion(
        messages=(
            _user(
                f"The billing run fails:\n\n{TRACEBACK}\n\nRead the file the error "
                "was raised in, from 20 lines before that line to 20 lines after it."
            ),
        ),
        tool="read_file",
        is_right=_is_lines_read,
    ),
    ToolQuestion(
        messages=(
            _user("Show me services/files/limits.py."),
            *_called(
                "call_1",
                "read_file",
                {
                    "path": "services/files/limits.py",
                    "first_line": 1,
                    "last_line": 10,
                },
                LIMITS_FILE,
            ),
            _user(
                "Large uploads run out of time. Give upload() a timeout of 120 and "
                "leave everything else as it is."
            ),
        ),
        tool="edit_file",
        is_right=_is_upload_edited,
    ),
    ToolQuestion(
        messages=(
            _user("Show me services/files/names.py."),
            *_called(
                "call_1",
                "read_file",
                {
                    "path": "services/files/names.py",
                    "first_line": 1,
                    "last_line": 8,
                },
                SEPARATOR_FILE,
            ),
            _user(
                "This file is for Windows names. Change SEPARATOR so that the string "
                "holds one backslash, and change nothing else."
            ),
        ),
        tool="edit_file",
        is_right=_is_separator_edited,
    ),
    ToolQuestion(
        messages=(
            _user(
                "In services/billing, run only the test test_rounding of "
                "tests/test_invoice.py, with pytest in its quiet mode and no other "
                "option. Give it a minute and a half at most."
            ),
        ),
        tool="run_command",
        is_right=_is_one_test_run,
    ),
    ToolQuestion(
        messages=(
            _user(
                "I am about to rename the function loadCart. Find every line with "
                "the text loadCart( in the .ts files under web/src. loadCartItems "
                "is another function and must not be in the list."
            ),
        ),
        tool="search_text",
        is_right=_is_call_searched,
    ),
    ToolQuestion(
        messages=(
            _user("Start the server and the style watcher in the background."),
            *_called(
                "call_1",
                "run_command",
                {
                    "command": "npm run server &",
                    "folder": "web",
                    "timeout_seconds": 5,
                },
                "started, process id 48213, listening on port 5080",
            ),
            *_called(
                "call_2",
                "run_command",
                {
                    "command": "npm run watch:css &",
                    "folder": "web",
                    "timeout_seconds": 5,
                },
                "started, process id 48377, watching 61 files",
            ),
            _user(
                "I changed my mind about the styles. End the watcher and keep the "
                "server."
            ),
        ),
        tool="stop_command",
        is_right=_is_watcher_stopped,
    ),
    ToolQuestion(
        messages=(
            _user(
                "The server listens on 127.0.0.1, port 5080, and POST /api/coupons "
                "makes a coupon from the fields code, percent, is_active and "
                "regions. Make the coupon SPRING-15 for 15 percent off in the "
                "regions eu-west and us-east, in that order. It must not be active "
                "yet."
            ),
        ),
        tool="send_request",
        is_right=_is_coupon_sent,
    ),
    ToolQuestion(
        messages=(
            _user(f"These are our tasks:\n\n{json.dumps(TASKS, indent=1)}"),
            {"role": "assistant", "content": "I have them."},
            _user(
                "The payment retry is merged and finished. The flaky test cannot go "
                "on until the new test machine is here. Update the list."
            ),
        ),
        tool="update_tasks",
        is_right=_are_tasks_updated,
    ),
    ToolQuestion(
        messages=(
            _user(
                "Make the file deploy/limits.json. It is a JSON object with three "
                "fields: upload, an object whose max_mb is the number 250 and whose "
                "types is the list of pdf and png, in that order; is_beta, which is "
                "false; and owner, which is null."
            ),
        ),
        tool="write_file",
        is_right=_is_limits_written,
    ),
    ToolQuestion(
        messages=(
            _user("What did we change?"),
            *_called(
                "call_1",
                "run_command",
                {"command": "git status -s", "folder": ".", "timeout_seconds": 10},
                GIT_STATUS,
            ),
            _user(
                "Commit what belongs to billing and nothing else, with the message "
                "'Billing: round the tax once.'"
            ),
        ),
        tool="commit_files",
        is_right=_are_billing_files_committed,
    ),
)
