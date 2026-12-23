"""Fixed values of the DDNS module."""

from neutrino_hub import HUB_VERSION

# The way in's key, its title and its file.
DDNS = "ddns"
DDNS_TITLE = "DDNS"
DDNS_CONFIG_NAME = "overlay/ddns.json"
DDNS_DEFAULT_PUBLIC_PORT = 8443
DDNS_PORT_MIN = 1
DDNS_PORT_MAX = 65535

# The DNS hosts, in the order the section lists them, and the name each
# refusal names.
DDNS_CLOUDFLARE = "cloudflare"
DDNS_ALIYUN = "aliyun"
DDNS_DNSPOD = "dnspod"
DDNS_HE = "he"
DDNS_PROVIDERS = (DDNS_CLOUDFLARE, DDNS_ALIYUN, DDNS_DNSPOD, DDNS_HE)
DDNS_PROVIDER_TITLES = {
    DDNS_CLOUDFLARE: "Cloudflare",
    DDNS_ALIYUN: "Alibaba Cloud DNS",
    DDNS_DNSPOD: "DNSPod",
    DDNS_HE: "Hurricane Electric",
}
# The providers whose credential holds a key ID beside the secret.
DDNS_KEY_ID_PROVIDERS = (DDNS_ALIYUN, DDNS_DNSPOD)
# The providers given the full hostname, whose key updates that one name
# and lists no domains.
DDNS_HOSTNAME_PROVIDERS = (DDNS_HE,)
DDNS_SECRET_AAD = b"ddns:secret"

# The subdomain that names the domain itself.
DDNS_SUBDOMAIN_APEX = "@"
DDNS_SUBDOMAIN_MAX = 200
DDNS_HOSTNAME_MAX = 253

# The two records, by the address family each holds.
DDNS_RECORD_A = "A"
DDNS_RECORD_AAAA = "AAAA"
# Record types at a name that stand in the way of an A or AAAA record there:
# a CNAME at every provider, and Aliyun's and DNSPod's URL forwards.
DDNS_CONFLICTING_TYPES = (
    "CNAME",
    "REDIRECT_URL",
    "FORWARD_URL",
    "显性URL",
    "隐性URL",
)

# The states, network.md "DDNS".
DDNS_STATE_DISABLED = "disabled"
DDNS_STATE_NOT_CONFIGURED = "not_configured"
DDNS_STATE_VAULT_LOCKED = "vault_locked"
DDNS_STATE_UPDATING = "updating"
DDNS_STATE_UPDATED = "updated"
DDNS_STATE_UPDATE_FAILED = "update_failed"

# The refusals a provider's answer becomes.
DDNS_CODE_CREDENTIAL_REFUSED = "ddns_credential_refused"
DDNS_CODE_PROVIDER_UNREACHABLE = "ddns_provider_unreachable"
DDNS_CODE_RECORD_REFUSED = "ddns_record_refused"
DDNS_CODE_UPDATE_THROTTLED = "ddns_update_throttled"

# The updater's pace: a full update every five minutes, and between two a
# read of the hub's own IPv6 address every half minute.
DDNS_UPDATE_INTERVAL_S = 300.0
DDNS_TICK_S = 30.0
DDNS_HTTP_TIMEOUT_S = 15.0
DDNS_USER_AGENT = f"Neutrino/{HUB_VERSION}"
# The most of an answer the hub reads.
DDNS_ANSWER_LIMIT_BYTES = 1 << 20
DDNS_LOOKUP_LIMIT_BYTES = 4096

# The services the public IPv4 address is read from, past the proxy, each
# answering the caller's address in its body. Tried in order; the edition's
# own set first.
DDNS_IPV4_LOOKUP_INTL = (
    "https://1.1.1.1/cdn-cgi/trace",
    "https://api.ipify.org",
    "https://ipv4.icanhazip.com",
)
DDNS_IPV4_LOOKUP_CN = (
    "https://myip.ipip.net",
    "https://ddns.oray.com/checkip",
    "https://ipv4.ddnspod.com",
)
# Cloudflare's trace names the caller on this line, after the address it
# was reached at.
DDNS_TRACE_ADDRESS_PREFIX = "ip="

# The TTL of the records DDNS writes at Cloudflare; the calls, their pages
# and their refusals are the Cloudflare client's, in ``modules/cloudflare``.
DDNS_CLOUDFLARE_TTL = 60

# Aliyun's Alidns, RPC style, signed with HMAC-SHA1.
DDNS_ALIYUN_ENDPOINT = "https://alidns.aliyuncs.com/"
DDNS_ALIYUN_VERSION = "2015-01-09"
DDNS_ALIYUN_TTL = 600
DDNS_ALIYUN_PAGE = 100
DDNS_ALIYUN_LINE = "default"
# The error codes of an AccessKey Aliyun refuses or a RAM user not allowed.
DDNS_ALIYUN_REFUSED_PREFIXES = (
    "Forbidden",
    "InvalidAccessKeyId",
    "SignatureDoesNotMatch",
    "IncompleteSignature",
)
# Where Aliyun's message for a bad signature starts quoting what it signed,
# the AccessKey ID among it; the error text ends before it.
DDNS_ALIYUN_SIGNED_TEXT_MARK = "server string to sign"

# Tencent Cloud API 3.0 for DNSPod, signed with TC3-HMAC-SHA256.
DDNS_DNSPOD_HOST = "dnspod.tencentcloudapi.com"
DDNS_DNSPOD_SERVICE = "dnspod"
DDNS_DNSPOD_VERSION = "2021-03-23"
DDNS_DNSPOD_TTL = 600
DDNS_DNSPOD_PAGE = 3000
# DNSPod's default record line.
DDNS_DNSPOD_LINE = "默认"
DDNS_DNSPOD_REFUSED_PREFIXES = ("AuthFailure", "UnauthorizedOperation")
# The codes of a list with nothing in it.
DDNS_DNSPOD_EMPTY_CODES = (
    "ResourceNotFound.NoDataOfDomain",
    "ResourceNotFound.NoDataOfRecord",
)

# Hurricane Electric's dynamic DNS: one form post per record, the name, the
# record's DDNS key and the address, answered with one word and the address.
DDNS_HE_ENDPOINT = "https://dyn.dns.he.net/nic/update"
DDNS_HE_FORM_CONTENT_TYPE = "application/x-www-form-urlencoded"
DDNS_HE_GOOD_ANSWERS = ("good", "nochg")
# The answers that stay the same until the key or the hostname changes.
DDNS_HE_REFUSED_ANSWERS = ("badauth",)
DDNS_HE_RECORD_ANSWERS = ("nohost", "notfqdn", "numhost")
DDNS_HE_ABUSE_ANSWER = "abuse"
# Seconds before a refused address is sent again, and the hub sends
# Hurricane Electric nothing after an ``abuse``.
DDNS_HE_QUIET_S = 3600.0
DDNS_HE_ERRORS = {
    "badauth": "badauth: Hurricane Electric refused the DDNS key of {name} ({type})",
    "nohost": "nohost: {name} holds no {type} record with dynamic DNS on",
    "notfqdn": "notfqdn: {name} is not a full domain name ({type})",
    "numhost": "numhost: Hurricane Electric refused more than one name ({type})",
    "abuse": "abuse: Hurricane Electric refuses updates of {name} for now ({type})",
}
DDNS_HE_ERROR_OTHER = "{answer}: Hurricane Electric did not update {name} ({type})"

# The reasons an update gives as ``last_error``.
DDNS_ERROR_NO_IPV4 = "no public IPv4 address: none of the lookup services answered"
DDNS_ERROR_NO_IPV6 = "no global IPv6 address on an enabled interface"
DDNS_ERROR_ANSWER = "the provider's answer lacks a field: {detail}"
DDNS_ERROR_VAULT_LOCKED = "the vault is locked"
DDNS_ERROR_ZONE_GONE = "the account lists no domain {zone}"
DDNS_ERROR_CONFLICT = "{name} holds a {type} record; the hub writes A and AAAA only"
DDNS_ERROR_SEVERAL = "{name} holds {count} {type} records; the hub updates one only"
