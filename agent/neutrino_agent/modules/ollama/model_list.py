"""The chat models the module's Ollama holds, each with its two context lengths, for the report.

``/api/tags`` lists the models, and ``/api/show`` names each one's
capabilities, its Modelfile's ``num_ctx`` and its trained length, read once
per digest. Every request is a line in the server's log and the agent reports
every few seconds, so the list is read again only once a manifest under the
models folder changed, the last read failed or the list is old. A read runs
on a thread of its own, and the report waits for it a second at most.

Not pure: holds a thread and calls Ollama's API on loopback. The parsing is
pure.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import http.client
import json
import os
import threading
import time
import urllib.request

from neutrino_agent.modules.ollama.constants import (
    OLLAMA_API_ANSWER_LIMIT_BYTES,
    OLLAMA_API_TIMEOUT_S,
    OLLAMA_COMPLETION_CAPABILITY,
    OLLAMA_CONTEXT_PARAMETER,
    OLLAMA_HOST,
    OLLAMA_LIST_TTL_S,
    OLLAMA_LIST_WAIT_S,
    OLLAMA_SHOW_PATH,
    OLLAMA_TAGS_PATH,
)

# Opens loopback with no proxy, whatever proxy the system names.
LOOPBACK_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api_answer(
    port: int,
    path: str,
    body: "dict | None" = None,
    timeout_s: float = OLLAMA_API_TIMEOUT_S,
) -> dict:
    """One answer of Ollama's API on loopback.

    Args:
        port: The server's port.
        path: The route.
        body: What a ``POST`` sends; None for a ``GET``.
        timeout_s: How long the read waits.

    Returns:
        The answer's object.

    Raises:
        OSError: When the server does not answer in HTTP, or refuses.
        ValueError: For an answer that is no JSON object.
    """
    request = urllib.request.Request(
        f"http://{OLLAMA_HOST}:{port}{path}",
        data=None if body is None else json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with LOOPBACK_OPENER.open(request, timeout=timeout_s) as answer:
            found = json.loads(answer.read(OLLAMA_API_ANSWER_LIMIT_BYTES))
    except http.client.HTTPException as error:
        raise OSError(f"{path} answered no HTTP: {error!r}") from error
    if not isinstance(found, dict):
        raise ValueError(f"{path} answered no object")
    return found


def tag_digests(tags: dict) -> dict:
    """The models ``/api/tags`` lists, each with its digest. Pure.

    Args:
        tags: The answer.

    Returns:
        Name to digest, empty for a model that names none.
    """
    found = {}
    for model in tags.get("models") or []:
        if isinstance(model, dict) and model.get("name"):
            found[str(model["name"])] = str(model.get("digest", "") or "")
    return found


def shown_model(answer: dict) -> dict:
    """What ``/api/show`` says of one model. Pure.

    Args:
        answer: The answer.

    Returns:
        ``{is_chat, modelfile_context_length, trained_context_length}``:
        ``is_chat`` false when ``capabilities`` is a list without
        ``completion``, as for an embedding model; the ``num_ctx`` of
        ``parameters`` and the ``<architecture>.context_length`` of
        ``model_info``, each 0 where it names none.
    """
    capabilities = answer.get("capabilities")
    info = answer.get("model_info")
    info = info if isinstance(info, dict) else {}
    architecture = info.get("general.architecture")
    parameters = answer.get("parameters")
    modelfile = 0
    for line in parameters.splitlines() if isinstance(parameters, str) else []:
        words = line.split()
        if len(words) == 2 and words[0] == OLLAMA_CONTEXT_PARAMETER:
            modelfile = _count(words[1])
    return {
        "is_chat": not isinstance(capabilities, list)
        or OLLAMA_COMPLETION_CAPABILITY in capabilities,
        "modelfile_context_length": modelfile,
        "trained_context_length": _count(info.get(f"{architecture}.context_length")),
    }


class OllamaModelList:
    """The list last read of the module's server, read again while the server runs."""

    def __init__(
        self,
        *,
        manifests_dir: str,
        log=print,
        call=api_answer,
        clock=time.monotonic,
        wait_s: float = OLLAMA_LIST_WAIT_S,
    ):
        """
        Args:
            manifests_dir: The folder Ollama keeps one file per model in.
            log: Callable used for progress messages.
            call: Called as :func:`api_answer` is.
            clock: The monotonic clock the list's age is read on.
            wait_s: How long :meth:`models` waits for a read.
        """
        self._manifests_dir = manifests_dir
        self._log = log
        self._call = call
        self._clock = clock
        self._wait_s = wait_s
        self._lock = threading.Lock()
        self._thread: "threading.Thread | None" = None
        # The models last read by name, as :func:`shown_model` reads each;
        # None before the first read.
        self._models: "dict | None" = None
        # Digest to what ``/api/show`` said of it.
        self._shown: dict = {}
        # When the last good read ran, and the port and the manifests it saw.
        self._read_at = None
        self._read_of = None
        self._is_failing = False

    def models(self, port: int, setting: int) -> "list | None":
        """The chat models the server on a port holds.

        Args:
            port: The server's port.
            setting: The module's context length, which a model whose
                Modelfile names none loads at.

        Returns:
            ``{name, setting_context_length, trained_context_length}`` each,
            by name, the last good read's while a read fails or still runs;
            None before the first.
        """
        seen = (port, self._manifests())
        with self._lock:
            thread = self._thread
            if thread is None and self._is_due(seen):
                thread = threading.Thread(
                    target=self._read,
                    args=seen,
                    name="ollama_model_list",
                    daemon=True,
                )
                self._thread = thread
                thread.start()
        if thread is not None:
            thread.join(self._wait_s)
        with self._lock:
            held = self._models
        if held is None:
            return None
        return [
            {
                "name": name,
                "setting_context_length": model["modelfile_context_length"] or setting,
                "trained_context_length": model["trained_context_length"],
            }
            for name, model in sorted(held.items())
            if model["is_chat"]
        ]

    def _is_due(self, seen: tuple) -> bool:
        """Whether the list is read again now, with the port and the manifests as they are. Call under the lock."""
        return (
            self._read_at is None
            or self._clock() - self._read_at >= OLLAMA_LIST_TTL_S
            or self._read_of != seen
        )

    def _manifests(self) -> tuple:
        """Each manifest's path, size and time of change."""
        found = []
        for directory, _, names in os.walk(self._manifests_dir):
            for name in names:
                path = os.path.join(directory, name)
                try:
                    held = os.lstat(path)
                except OSError:
                    continue
                found.append((path, held.st_size, held.st_mtime_ns))
        return tuple(sorted(found))

    def _read(self, port: int, manifests: tuple) -> None:
        """Read the list, and ``/api/show`` for each digest not read before; a failed read keeps the last list."""
        is_whole = False
        try:
            digests = tag_digests(self._call(port, OLLAMA_TAGS_PATH))
            models = {name: self._show(port, name, digests[name]) for name in digests}
            is_whole = all(model["is_read"] for model in models.values())
            with self._lock:
                self._models = models
                self._shown = {
                    digests[name]: model
                    for name, model in models.items()
                    if digests[name] and model["is_read"]
                }
        except (OSError, ValueError) as error:
            if not self._is_failing:
                self._log(f"ollama: the model list was not read: {error}")
        finally:
            with self._lock:
                self._is_failing = not is_whole
                self._read_at = self._clock() if is_whole else None
                self._read_of = (port, manifests)
                self._thread = None

    def _show(self, port: int, name: str, digest: str) -> dict:
        """One model as ``/api/show`` names it, a model it does not answer for taken as a chat model with no lengths."""
        held = self._shown.get(digest) if digest else None
        if held is not None:
            return held
        try:
            answer = self._call(port, OLLAMA_SHOW_PATH, {"model": name})
        except (OSError, ValueError) as error:
            if not self._is_failing:
                self._log(f"ollama: {name} was not read: {error}")
            return {**shown_model({}), "is_read": False}
        return {**shown_model(answer), "is_read": True}


def _count(value) -> int:
    """A token count, 0 for anything that is not a positive whole number."""
    if isinstance(value, bool):
        return 0
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return max(number, 0)
