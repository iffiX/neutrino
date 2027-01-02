"""Fixed values of the ai module."""

from neutrino_hub.utils.constants import UTILS_DATA_DIR

AI_PROVIDERS_PATH = "ai/providers.json"

# The services Dev Setup knows how to point a machine's tools at. ``custom``
# covers relays and self-hosted endpoints speaking one of these APIs.
AI_PROVIDER_KINDS = (
    "anthropic",
    "openai",
    "gemini",
    "vertex",
    "xai",
    "meta",
    "custom",
)

# The context lengths a person set on the AI page, by served name.
AI_CONTEXT_LENGTHS_PATH = "ai/context_lengths.json"
# The table of known models, shipped in the package.
AI_KNOWN_MODELS_PATH = UTILS_DATA_DIR / "context_lengths.json"
# A source's window when neither the table nor the catalog names one.
AI_CONTEXT_LENGTH_FALLBACK = 200000
# The lengths a person may set.
AI_CONTEXT_LENGTH_MIN = 4096
AI_CONTEXT_LENGTH_MAX = 10000000
# Where a served name's source comes from, as the context view names it.
AI_CONTEXT_ORIGIN_ACCOUNT = "account"
AI_CONTEXT_ORIGIN_PROVIDER = "provider"
# The catalog channel of each provider kind; a ``custom`` provider has none.
AI_PROVIDER_KIND_CHANNELS = {
    "anthropic": "claude",
    "openai": "codex",
    "gemini": "gemini",
    "vertex": "vertex",
    "xai": "xai",
    "meta": "meta",
}
# The catalog channel of each account, by the login the gateway names as the
# account's provider.
AI_ACCOUNT_CHANNELS = {
    "claude": "claude",
    "anthropic": "claude",
    "codex": "codex",
    "antigravity": "antigravity",
    "kimi": "kimi",
    "kimi-ai": "kimi",
    "xai": "xai",
    "meta": "meta",
    "copilot": "copilot",
    "devin": "devin",
}
# The logins whose names the gateway serves behind the login's own, such as
# ``copilot/gpt-6.2-sol``, each on the channel of its own name. They serve
# other vendors' models, and the table of known models does not cover them.
AI_PREFIXED_CHANNELS = ("copilot", "devin")

# The channel of a signed-in Claude account, whose subscription keeps a
# prompt cache one hour.
AI_HOUR_CACHE_CHANNEL = "claude"

# The vendor presets of the provider form, shipped in the package.
AI_VENDORS_PATH = UTILS_DATA_DIR / "ai_vendors.json"
# The vendor of each kind's own endpoint: its base URL, and the models.dev
# provider its requests are priced at. These have no preset of their own.
AI_KIND_VENDORS = {
    "anthropic": ("https://api.anthropic.com", "anthropic"),
    "openai": ("https://api.openai.com/v1", "openai"),
    "gemini": ("https://generativelanguage.googleapis.com", "google"),
    "vertex": ("https://aiplatform.googleapis.com", "google-vertex"),
    "xai": ("https://api.x.ai/v1", "xai"),
    "meta": ("https://api.meta.ai/v1", "meta"),
}
# The endpoint id of a kind's own endpoint.
AI_KIND_ENDPOINT = "api"
# The models.dev provider an account's records are priced at, by the login
# the gateway names as the account's provider.
AI_LOGIN_PRICE_PROVIDERS = {
    "claude": "anthropic",
    "anthropic": "anthropic",
    "codex": "openai",
    "antigravity": "google",
    "kimi": "moonshotai",
    "kimi-ai": "moonshotai",
    "xai": "xai",
    "meta": "meta",
    "copilot": "github-copilot",
}

# The prices a person set on the AI page, by served name.
AI_PRICES_PATH = "ai/prices.json"
# The price list carried in the package, made from models.dev with each
# release.
AI_PRICES_SNAPSHOT_PATH = UTILS_DATA_DIR / "model_prices.json"
# How often the price list and the exchange rate are read, and how soon after
# a read that failed.
AI_DAILY_READ_INTERVAL_S = 24 * 3600
AI_DAILY_READ_RETRY_S = 3600
# Where the hub reads the price list.
AI_PRICES_URL = "https://models.dev/api.json"
AI_PRICES_READ_TIMEOUT_S = 60
# The checks a downloaded price list passes before it replaces the copy in
# force.
AI_PRICES_LIMIT_BYTES = 64 * 1024 * 1024
AI_PRICES_MIN_MODELS = 50
AI_PRICES_MIN_SNAPSHOT_RATIO = 0.5
# The four prices of a model, per million tokens.
AI_PRICE_FIELDS = ("input", "output", "cache_read", "cache_write")
# Where the hub reads the exchange rate, each asked in turn, and the checks a
# list passes.
AI_RATE_URLS = (
    "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.min.json",
    "https://latest.currency-api.pages.dev/v1/currencies/usd.min.json",
    "https://registry.npmmirror.com/@fawazahmed0/currency-api/latest/files/v1/currencies/usd.min.json",
)
AI_RATE_READ_TIMEOUT_S = 15
AI_RATE_LIMIT_BYTES = 256 * 1024
AI_RATE_CNY_MIN = 2
AI_RATE_CNY_MAX = 20
# What a person may set: a currency, and two numbers in a range with at most
# so many decimals.
AI_PRICE_CURRENCIES = ("USD", "CNY")
AI_PRICE_DEFAULT_CURRENCY = "USD"
AI_PRICE_MIN = 0
AI_PRICE_MAX = 10000
AI_PRICE_DECIMALS = 6
# The token breakdown quality a record's cost is computed from.
AI_PRICED_QUALITY = "complete"
# What a record adds to the counters: a cost, an API value, a count of the
# requests with no price, or nothing.
AI_CHARGE_COST = "cost"
AI_CHARGE_API_VALUE = "api_value"
AI_CHARGE_UNPRICED = "unpriced"
AI_CHARGE_NONE = "none"
