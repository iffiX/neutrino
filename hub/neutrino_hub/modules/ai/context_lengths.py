"""Each served model's context length, for the AI tools and the apps that use the gateway.

A cloud name's length is the one a person set, else its default: for each of
the three numbers the smallest its sources give, a source's numbers coming
from the table of known models, else the gateway's catalog, else 200000. An
engine name's window is the smallest over its pool, each machine giving the
smaller of the model's setting and its trained length, and the smaller of
that and the cloud default where an account or a stored provider serves the
name too (hub_components/ai.md, "Each model's context length").

The resolver is pure. The table and the set lengths are read by the
functions here.
"""

import json
import operator
from dataclasses import dataclass, field

from neutrino_hub.modules.ai.constants import (
    AI_ACCOUNT_CHANNELS,
    AI_CONTEXT_LENGTH_FALLBACK,
    AI_CONTEXT_LENGTHS_PATH,
    AI_CONTEXT_ORIGIN_ACCOUNT,
    AI_CONTEXT_ORIGIN_PROVIDER,
    AI_HOUR_CACHE_CHANNEL,
    AI_KNOWN_MODELS_PATH,
    AI_PREFIXED_CHANNELS,
    AI_PROVIDER_KIND_CHANNELS,
    AI_PROVIDERS_PATH,
)
from neutrino_hub.modules.ai.vendors import login_upstream_name
from neutrino_hub.modules.devices.constants import (
    DEVICE_CONFIG_DIR_NAME,
    DEVICE_MODULES_FILE,
)
from neutrino_hub.utils.json_file import read_config, write_config

LENGTH_KEYS = ("context_length", "input_limit", "output_limit")

# The table as read at its first use, by path.
_KNOWN_MODELS: dict = {}


def load_known_models(path=AI_KNOWN_MODELS_PATH) -> list:
    """The table of known models, read once per path.

    Args:
        path: The table's file.

    Returns:
        ``{names, context_length, input_limit, output_limit}`` per row,
        with ``account`` beside them on a row whose numbers through a login
        differ.

    Raises:
        OSError: If the file cannot be read.
        ValueError: If it is not the table's JSON.
    """
    key = str(path)
    if key not in _KNOWN_MODELS:
        with open(path, encoding="utf-8") as stream:
            held = json.load(stream)
        rows = held.get("models") if isinstance(held, dict) else None
        if not isinstance(rows, list):
            raise ValueError(f"{path} holds no models")
        _KNOWN_MODELS[key] = [row for row in rows if isinstance(row, dict)]
    return _KNOWN_MODELS[key]


def read_set_lengths() -> dict:
    """The lengths a person set, by served name.

    Returns:
        Name to tokens; empty while the file is absent, does not read, or
        holds none.
    """
    try:
        held = read_config(AI_CONTEXT_LENGTHS_PATH)
    except (FileNotFoundError, ValueError):
        return {}
    lengths = held.get("lengths") if isinstance(held, dict) else None
    if not isinstance(lengths, dict):
        return {}
    return {
        str(name): value
        for name, value in lengths.items()
        if isinstance(value, int) and not isinstance(value, bool) and value > 0
    }


def write_set_lengths(lengths: dict) -> None:
    """Store the lengths a person set.

    Args:
        lengths: Name to tokens.
    """
    write_config(AI_CONTEXT_LENGTHS_PATH, {"lengths": dict(sorted(lengths.items()))})


def is_context_length_input(relative_path: str) -> bool:
    """Whether a file under ``config/`` is one the context lengths come from.

    Args:
        relative_path: The file, below ``config/``.

    Returns:
        True for the stored providers, the set lengths, and a machine's
        module wants.
    """
    path = relative_path.replace("\\", "/")
    if path in (AI_PROVIDERS_PATH, AI_CONTEXT_LENGTHS_PATH):
        return True
    parts = path.split("/")
    return (
        len(parts) == 3
        and parts[0] == DEVICE_CONFIG_DIR_NAME
        and parts[2] == DEVICE_MODULES_FILE
    )


def one_number(length: dict) -> int:
    """A model's one number: its window, or its longest prompt where that is smaller.

    Args:
        length: ``{context_length, input_limit, output_limit}``.

    Returns:
        ``context_length``, or ``input_limit`` when it is smaller and not 0.
    """
    window = int(length.get("context_length", 0) or 0)
    prompt = int(length.get("input_limit", 0) or 0)
    if prompt and (not window or prompt < window):
        return prompt
    return window


def one_numbers(models, lengths: "dict | None") -> dict:
    """Each name's one number, for an app that takes one number per model.

    Args:
        models: The names.
        lengths: Name to ``{context_length, input_limit, output_limit}``;
            None names none.

    Returns:
        Each name that has a length to its :func:`one_number`.
    """
    held = lengths or {}
    found = {}
    for name in models:
        number = one_number(held[name]) if name in held else 0
        if number:
            found[str(name)] = number
    return found


def _length(context_length=0, input_limit=0, output_limit=0) -> dict:
    """One length's three numbers."""
    return {
        "context_length": int(context_length or 0),
        "input_limit": int(input_limit or 0),
        "output_limit": int(output_limit or 0),
    }


def _smallest(lengths: list) -> dict:
    """For each of the three numbers the smallest the lengths give, 0 counting as none."""
    found = {}
    for key in LENGTH_KEYS:
        numbers = [length[key] for length in lengths if length.get(key)]
        found[key] = min(numbers) if numbers else 0
    return found


@dataclass
class AiEnginePoolMachine:
    """A machine with one of the gateway's engines installed, as the context lengths count it.

    Attributes:
        module: The engine.
        device_id: The machine.
        name: What the hub calls it.
        models: Each model the engine holds, to ``{setting_context_length,
            trained_context_length}``, each 0 where the machine names none.
    """

    module: str
    device_id: str
    name: str
    models: dict = field(default_factory=dict)

    def model_setting(self, model: str) -> int:
        """The setting one model loads at here, 0 where the machine named none."""
        return int((self.models.get(model) or {}).get("setting_context_length", 0) or 0)

    def model_trained(self, model: str) -> int:
        """One model's trained length, 0 where the machine named none."""
        return int((self.models.get(model) or {}).get("trained_context_length", 0) or 0)

    def model_window(self, model: str) -> int:
        """The smaller of one model's setting and its trained length."""
        named = [self.model_setting(model), self.model_trained(model)]
        return min([length for length in named if length] or [0])


class AiContextLengthResolver:
    """Resolves the context length of each name the gateway serves."""

    def __init__(
        self,
        *,
        known_models: list,
        catalog: "dict | None",
        providers: list,
        set_lengths: dict,
        engine_machines: list,
        engine_names,
    ):
        """
        Args:
            known_models: The table's rows, as :func:`load_known_models`
                gives them.
            catalog: The stored catalog read, ``{channels: {<channel>:
                [{id, context_length, input_limit, output_limit}]},
                accounts: [{name, provider, account_label, models}]}``, the
                accounts in serving order; None while none is stored.
            providers: The stored providers turned on with a key,
                :class:`AiProviderRecord` each.
            set_lengths: The lengths a person set, by served name.
            engine_machines: Every engine installed on a machine,
                :class:`AiEnginePoolMachine` each.
            engine_names: The names the machines' engines serve.
        """
        self._known = {}
        for row in known_models:
            for name in row.get("names") or []:
                self._known[str(name).lower()] = row
        self._catalog = catalog
        self._channels = {}
        for channel, entries in ((catalog or {}).get("channels") or {}).items():
            self._channels[channel] = {
                str(entry.get("id", "")).lower(): entry
                for entry in entries or []
                if isinstance(entry, dict)
            }
        self._accounts = [
            account
            for account in (catalog or {}).get("accounts") or []
            if isinstance(account, dict)
        ]
        self._serving_providers = list(providers)
        self._providers = sorted(providers, key=operator.attrgetter("name", "id"))
        self._set_lengths = dict(set_lengths)
        self._machines = sorted(
            engine_machines, key=operator.attrgetter("name", "device_id", "module")
        )
        self._engine_names = {str(name) for name in engine_names}

    def lengths(self, served) -> dict:
        """Every served name's length.

        Args:
            served: The served list.

        Returns:
            Name to ``{context_length, input_limit, output_limit}``; a name
            with no window is left out.
        """
        found = {}
        for name in served:
            if name in self._engine_names:
                length = self._engine_length(name)
            else:
                length = self._cloud_length(name)
            if length["context_length"]:
                found[name] = length
        return found

    def view(self, served) -> dict:
        """Every served name's length with where it comes from.

        Args:
            served: The served list.

        Returns:
            ``{cloud, engine}`` as ``GET /api/hub/ai/model`` answers, each
            by name, without the prices.
        """
        cloud = []
        engine = []
        for name in sorted(served):
            sources = self._sources(name)
            if name in self._engine_names:
                default = self._cloud_default(name, sources) if sources else None
                engine.append(
                    {
                        "model": name,
                        "machines": [
                            {
                                "module": machine.module,
                                "device_id": machine.device_id,
                                "name": machine.name,
                                "setting_context_length": machine.model_setting(name),
                                "trained_context_length": machine.model_trained(name),
                            }
                            for machine in self._pool(name)
                        ],
                        "sources": [source.view() for source in sources],
                        "cloud_context_length": (
                            default["context_length"] if default else 0
                        ),
                        "context_length": self._engine_length(name)["context_length"],
                    }
                )
                continue
            cloud.append(
                {
                    "model": name,
                    "sources": [source.view() for source in sources],
                    "context_length": self._set_lengths.get(name),
                    "default_context_length": self._cloud_default(name, sources)[
                        "context_length"
                    ],
                }
            )
        return {"cloud": cloud, "engine": engine}

    def providers(self) -> list:
        """The stored providers the lengths come from, in serving order.

        Returns:
            :class:`AiProviderRecord` each.
        """
        return list(self._serving_providers)

    def serving_sources(self, name: str) -> list:
        """The accounts and then the stored providers that serve a name, in serving order.

        Args:
            name: The served name.

        Returns:
            :class:`AiContextSource` each: the accounts, then the stored
            providers.
        """
        sources = self._sources(name)
        accounts = [s for s in sources if s.origin == AI_CONTEXT_ORIGIN_ACCOUNT]
        providers = [
            source
            for provider in self._serving_providers
            for source in sources
            if source.origin == AI_CONTEXT_ORIGIN_PROVIDER and source.id == provider.id
        ]
        return accounts + providers

    def hour_cache_models(self, served) -> list:
        """The names whose prompt cache a subscription keeps one hour.

        Args:
            served: The served list.

        Returns:
            Each name that signed-in Claude accounts serve, and no other
            account; a stored provider or a machine's engine may serve it
            too.
        """
        found = []
        for name in served:
            channels = {
                source.channel
                for source in self._sources(name)
                if source.origin == AI_CONTEXT_ORIGIN_ACCOUNT
            }
            if channels == {AI_HOUR_CACHE_CHANNEL}:
                found.append(name)
        return found

    def _cloud_length(self, name: str) -> dict:
        """A cloud name's length: its default, the window replaced by a set length."""
        length = self._cloud_default(name, self._sources(name))
        if name in self._set_lengths:
            length = dict(length, context_length=self._set_lengths[name])
        return length

    def _engine_length(self, name: str) -> dict:
        """An engine name's length: its pool's window, made smaller by a cloud source's numbers."""
        windows = [machine.model_window(name) for machine in self._pool(name)]
        pooled = [_length(min(windows))] if windows else []
        sources = self._sources(name)
        if sources:
            pooled.append(self._cloud_default(name, sources))
        return _smallest(pooled)

    def _pool(self, name: str) -> list:
        """Every machine whose engine holds a model, by name."""
        return [machine for machine in self._machines if name in machine.models]

    def _cloud_default(self, name: str, sources: list) -> dict:
        """The default of a name: the smallest its sources give, or its table row's smallest without them."""
        if self._catalog is None or not sources:
            row = self._known.get(name.lower())
            if row is None:
                return _length(AI_CONTEXT_LENGTH_FALLBACK)
            return _smallest([_row_length(row), _row_length(row, is_account=True)])
        return _smallest([self._source_length(source) for source in sources])

    def _source_length(self, source: "AiContextSource") -> dict:
        """One source's numbers: the table's, else the catalog's, else the fallback."""
        row = self._known.get(source.upstream.lower())
        if row is not None and source.channel not in AI_PREFIXED_CHANNELS:
            return _row_length(
                row, is_account=source.origin == AI_CONTEXT_ORIGIN_ACCOUNT
            )
        entry = self._channels.get(source.channel, {}).get(source.upstream.lower())
        if entry and int(entry.get("context_length", 0) or 0) > 0:
            return _length(
                entry["context_length"],
                entry.get("input_limit", 0),
                entry.get("output_limit", 0),
            )
        return _length(AI_CONTEXT_LENGTH_FALLBACK)

    def _sources(self, name: str) -> list:
        """The accounts and then the stored providers that serve a name."""
        lowered = name.lower()
        sources = []
        for account in self._accounts:
            models = {str(model).lower() for model in account.get("models") or []}
            if lowered not in models:
                continue
            provider = str(account.get("provider", "") or "")
            sources.append(
                AiContextSource(
                    origin=AI_CONTEXT_ORIGIN_ACCOUNT,
                    id=str(account.get("name", "")),
                    name=provider,
                    account_label=str(account.get("account_label", "")),
                    upstream=login_upstream_name(provider, name),
                    channel=AI_ACCOUNT_CHANNELS.get(provider.lower(), ""),
                )
            )
        for provider in self._providers:
            upstream = self._provider_upstream(provider, lowered)
            if upstream:
                sources.append(
                    AiContextSource(
                        origin=AI_CONTEXT_ORIGIN_PROVIDER,
                        id=provider.id,
                        name=provider.name,
                        account_label="",
                        upstream=upstream,
                        channel=AI_PROVIDER_KIND_CHANNELS.get(provider.kind, ""),
                    )
                )
        return sources

    def _provider_upstream(self, provider, lowered: str) -> str:
        """The upstream name a provider serves a name as, empty when it serves none."""
        entries = [
            entry
            for entry in provider.models or []
            if isinstance(entry, dict) and str(entry.get("name", "")).strip()
        ]
        if entries:
            for entry in entries:
                upstream = str(entry["name"]).strip()
                alias = str(entry.get("alias", "") or "").strip() or upstream
                if alias.lower() == lowered:
                    return upstream
            return ""
        channel = AI_PROVIDER_KIND_CHANNELS.get(provider.kind, "")
        entry = self._channels.get(channel, {}).get(lowered) if channel else None
        return str(entry.get("id", "")) if entry else ""


@dataclass(frozen=True)
class AiContextSource:
    """An account or a stored provider that serves a name.

    Attributes:
        origin: ``account`` or ``provider``.
        id: The account's token file, or the provider's id.
        name: The account's login, as the gateway names its provider, or
            the provider's name.
        account_label: What the panel calls the account, empty for a
            provider.
        upstream: The name the source serves it as upstream.
        channel: The catalog channel the source reads, empty for none.
    """

    origin: str
    id: str
    name: str
    account_label: str
    upstream: str
    channel: str

    def view(self) -> dict:
        """The source as the context view names it."""
        return {
            "origin": self.origin,
            "id": self.id,
            "name": self.name,
            "account_label": self.account_label,
        }


def _row_length(row: dict, *, is_account: bool = False) -> dict:
    """A table row's numbers, through a login where the row names them."""
    held = row.get("account") if is_account else None
    source = held if isinstance(held, dict) else row
    return _length(
        source.get("context_length", 0),
        source.get("input_limit", 0),
        source.get("output_limit", 0),
    )
