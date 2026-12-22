"""Fixed values of the channel: its number, its words, its limits and its codes."""

from neutrino_hub.utils.constants import UTILS_STATE_ROOT

# The protocol number this hub speaks, and the oldest it still accepts. One
# number has one name in every package, so neither carries a package prefix.
PROTOCOL = 5
PROTOCOL_MIN = 4

# An enrolment ticket: its size in bytes before encoding, and how long it
# lives, counted across hub restarts. The standard names both, so neither
# carries a package prefix.
ENROLLMENT_TOKEN_BYTES = 18
ENROLLMENT_TTL_S = 30 * 60
# How often the hub removes the client rows whose link expired unused.
ENROLLMENT_SWEEP_INTERVAL_S = 60
# The open tickets, each as its SHA-256, mode 0600.
CHANNEL_TICKET_PATH = UTILS_STATE_ROOT / "enrollment_tickets.json"
CHANNEL_TICKET_FILE_MODE = 0o600

# Who is on the other end of a socket, and what the hub answers as.
CHANNEL_ROLE_AGENT = "agent"
CHANNEL_ROLE_CLIENT = "client"
CHANNEL_ROLE_HUB = "hub"
CHANNEL_ROLE_GUEST = "guest"

# The local channel between the hub's Python and its transport: the first
# line's operations, the questions the transport asks, the commands the
# Python sends and the events the transport raises (transport.md, "The local
# channel").
CHANNEL_LOCAL_OP_CONTROL = "control"
CHANNEL_LOCAL_OP_ATTACH = "attach"
CHANNEL_LOCAL_OP_OPEN = "open"
CHANNEL_QUESTION_PEER = "peer"
CHANNEL_QUESTION_TICKET = "ticket"
CHANNEL_QUESTION_ENTRY = "entry"
CHANNEL_QUESTION_TOKEN = "token"
CHANNEL_QUESTION_GUEST = "guest"
CHANNEL_COMMAND_SESSION_CLOSE = "session_close"
CHANNEL_COMMAND_STREAMS_CLOSE = "streams_close"
CHANNEL_COMMAND_KEYS_RELOAD = "keys_reload"
CHANNEL_COMMAND_FORWARD_START = "forward_start"
CHANNEL_COMMAND_FORWARD_STOP = "forward_stop"
# Where a forward of the hub's own listens: the hub's loopback, at a port the
# system picks.
CHANNEL_FORWARD_LISTEN = "127.0.0.1:0"
CHANNEL_EVENT_SESSION_OPEN = "session_open"
CHANNEL_EVENT_SESSION_END = "session_end"
CHANNEL_EVENT_STREAM = "stream"
# The reason a session_end carries for a session its binding's newer one
# replaced.
CHANNEL_SESSION_END_REPLACED = "replaced"
# The listener a session arrived on: the agent port, or a frp vendor's.
CHANNEL_LISTENER_MAIN = "main"
# How long the Python waits for the transport's answer to a command, and for
# an agent's reply to a relayed persist or stop_session.
CHANNEL_CONTROL_COMMAND_TIMEOUT_S = 5.0
CHANNEL_REPLY_TIMEOUT_S = 15.0
# The pause before the Python dials its transport again, doubled up to the
# longest while the transport is not there.
CHANNEL_CONTROL_REDIAL_MIN_S = 0.5
CHANNEL_CONTROL_REDIAL_MAX_S = 10.0
# The largest local line, the transport's ControlFrameBytesMax.
CHANNEL_CONTROL_LINE_BYTES_MAX = 2 * 1024 * 1024
# A frame line from the Python that ends the session once written.
CHANNEL_FRAME_IS_LAST = "is_last"

# A stream's records, ``<u8 type><u32 length><payload>``.
CHANNEL_RECORD_HEADER_BYTES = 5
CHANNEL_RECORD_BYTES_MAX = 64 * 1024
CHANNEL_RECORD_OPEN = 1
CHANNEL_RECORD_ACCEPT = 2
CHANNEL_RECORD_DATA = 3
CHANNEL_RECORD_STDERR = 4
CHANNEL_RECORD_EOF = 5
CHANNEL_RECORD_RESIZE = 6
CHANNEL_RECORD_DATAGRAM = 7
CHANNEL_RECORD_CLOSE = 8
# What recv() names each record it hands on.
CHANNEL_ITEM_DATA = "data"
CHANNEL_ITEM_STDERR = "stderr"
CHANNEL_ITEM_EOF = "eof"
CHANNEL_ITEM_RESIZE = "resize"
CHANNEL_ITEM_DATAGRAM = "datagram"

# The frame words.
CHANNEL_FRAME_HELLO = "hello"
CHANNEL_FRAME_WELCOME = "welcome"
CHANNEL_FRAME_REFUSED = "refused"
CHANNEL_FRAME_STATE = "state"
CHANNEL_FRAME_REPORT = "report"
CHANNEL_FRAME_JOIN = "join"
CHANNEL_FRAME_JOINED = "joined"
CHANNEL_FRAME_LEAVE = "leave"
CHANNEL_FRAME_LEFT = "left"
CHANNEL_FRAME_SERVICE = "service"
CHANNEL_FRAME_PERSIST = "persist"
CHANNEL_FRAME_STOP_SESSION = "stop_session"
# A client asking for a key of its own to join one of the hub's overlays.
CHANNEL_FRAME_OVERLAY_KEY = "overlay_key"
# The refusal of an ``overlay_key`` for an overlay that makes no keys or
# that the hub does not run.
CHANNEL_CODE_OVERLAY_UNKNOWN = "overlay_unknown"
CHANNEL_FRAME_REPLY = "reply"
# A frame's ``request``, the asker's own string, holds this many characters.
CHANNEL_REQUEST_CHARS_MAX = 64

# The stream kinds.
CHANNEL_STREAM_SHELL = "shell"
CHANNEL_STREAM_EXEC = "exec"
CHANNEL_STREAM_FILE = "file"
CHANNEL_STREAM_COMMAND = "command"
CHANNEL_STREAM_PACKAGE = "package"
# A package asked for before the device's first report of the connection
# waits for that report this long, polling this often, before it is refused.
CHANNEL_PACKAGE_PLATFORM_WAIT_S = 15
CHANNEL_PACKAGE_PLATFORM_POLL_S = 0.25
CHANNEL_STREAM_LOG = "log"
CHANNEL_STREAM_SERVICE = "service"
CHANNEL_STREAM_CONNECT = "connect"
CHANNEL_STREAM_KINDS = (
    CHANNEL_STREAM_SHELL,
    CHANNEL_STREAM_EXEC,
    CHANNEL_STREAM_FILE,
    CHANNEL_STREAM_COMMAND,
    CHANNEL_STREAM_PACKAGE,
    CHANNEL_STREAM_LOG,
    CHANNEL_STREAM_SERVICE,
    CHANNEL_STREAM_CONNECT,
)

# A ``shell`` inside a container names the module that runs it.
CHANNEL_SHELL_CONTAINER_MODULE = "podman"

# The operations a ``file`` stream's ``op`` names.
CHANNEL_FILE_OP_LIST = "list"
CHANNEL_FILE_OP_DOWNLOAD = "download"
CHANNEL_FILE_OP_UPLOAD = "upload"
CHANNEL_FILE_OP_RENAME = "rename"
CHANNEL_FILE_OP_REMOVE = "remove"
CHANNEL_FILE_OP_DIRECTORY_CREATE = "directory_create"
CHANNEL_FILE_OP_DIRECTORY_DOWNLOAD = "directory_download"

# The ``module`` a ``command`` names for the agent's own verbs, and the two
# verbs the hub sends outside a module's router: a shell's later size, and
# the two every module answers, a configuration checked before it is stored
# and the tail of the module's units' journal.
CHANNEL_COMMAND_MODULE_AGENT = "agent"
CHANNEL_VERB_RESIZE = "resize"
CHANNEL_VERB_VALIDATE = "validate"
CHANNEL_VERB_JOURNAL = "journal"
# Containers' read of what a new machine starts from.
CHANNEL_VERB_MACHINE_READ = "machine_read"
# The agent's test of an account before it is added: one logon with its
# password on Windows, its login shell and its home on Linux and macOS.
CHANNEL_VERB_ACCOUNT_TEST = "account_test"
# The file share's read of whether a path is a real folder.
CHANNEL_VERB_FOLDER = "folder"
# The verbs that read and change nothing on the machine.
CHANNEL_READ_VERBS = (
    CHANNEL_VERB_VALIDATE,
    CHANNEL_VERB_JOURNAL,
    CHANNEL_VERB_MACHINE_READ,
    CHANNEL_VERB_FOLDER,
)
# The two verbs on a shell session: whether it outlives its streams and
# whether others see it, and ending it. Both name the session by the id its
# opener generated.
CHANNEL_VERB_PERSIST = "persist"
CHANNEL_VERB_STOP_SESSION = "stop_session"
# The agent's verb that installs it again from the hub's package: the
# Devices page's, and the one an agent older than the hub is sent when the
# report that names its platform follows a refusal of its own package.
CHANNEL_VERB_REINSTALL = "reinstall"
# A version built from a checkout ends in this; it orders before or after no other.
CHANNEL_DEV_VERSION_SUFFIX = "+dev"
# The owner the hub stamps on a kept shell's open: the panel's own, or a
# client's as the prefix followed by its id.
CHANNEL_SHELL_OWNER_HUB = "hub"
CHANNEL_SHELL_OWNER_CLIENT_PREFIX = "client:"

# A frame down an ``exec`` stream has one byte after the id: 1 for the
# process's stdout, 2 for its stderr.
CHANNEL_EXEC_FD_BYTES = 1
# The largest binary frame either side sends on one stream.
CHANNEL_CHUNK_BYTES = 64 * 1024
# How long a call from a thread waits on the loop before it is given up.
CHANNEL_CALL_TIMEOUT_S = 15.0
# How long the hub waits for the far end of a ``connect`` stream it dials.
CHANNEL_CONNECT_DIAL_TIMEOUT_S = 10.0
# How many ``connect`` streams one client socket may hold open at once.
CHANNEL_CONNECT_STREAMS_MAX = 256
# A UDP stream's far end: how long a source keeps its socket with no
# datagram either way, and how many sources one stream keeps a socket for.
CHANNEL_UDP_IDLE_TIMEOUT_S = 60.0
CHANNEL_UDP_SOURCES_MAX = 64
# Datagrams the hub holds for an agent's UDP stream before that stream's
# first credit; more are dropped. The clients hold as many before the
# hub's.
CHANNEL_UDP_HELD_DATAGRAMS_MAX = 16
# A UDP frame's source port in front of its datagram, big-endian.
CHANNEL_UDP_SOURCE_BYTES = 2
# The loopback address the hub dials its own gateway and panel on.
CHANNEL_CONNECT_LOOPBACK = "127.0.0.1"
# The failed admissions within the window that pause join, over the whole
# agent port and never per peer address (transport.md, "What an unadmitted
# peer can cost the hub").
CHANNEL_ADMISSION_FAILURES_MAX = 30
CHANNEL_ADMISSION_WINDOW_S = 60.0
# The largest control frame the agent port takes, admitted or not. Four
# times the largest message measured on a hub of 64 machines with every
# module and 32 shares, 256 entries and every terminal, rounded up to a power
# of two: a client's state 274 KB, a command's close 98 KB, an agent's report
# 74 KB, a data frame 64 KB, an agent's state 40 KB
# (tests/web/test_channel_message_size.py).
CHANNEL_MESSAGE_BYTES_MAX = 2 * 1024 * 1024

# The codes a refusal or a close carries.
CHANNEL_CODE_PROTOCOL_TOO_OLD = "protocol_too_old"
CHANNEL_CODE_PROTOCOL_TOO_NEW = "protocol_too_new"
CHANNEL_CODE_KIND_UNKNOWN = "kind_unknown"
CHANNEL_CODE_VERB_UNKNOWN = "verb_unknown"
# A session verb names a session no online machine reports, or a persist
# comes from a viewer that did not open the session.
CHANNEL_CODE_SESSION_UNKNOWN = "session_unknown"
CHANNEL_CODE_SESSION_NOT_OWNED = "session_not_owned"
CHANNEL_CODE_REPLACED = "replaced"
CHANNEL_CODE_BINDING_UNKNOWN = "binding_unknown"
# The hub's Python did not answer its transport in time, or is not there.
CHANNEL_CODE_CONTROL_UNAVAILABLE = "control_unavailable"

CHANNEL_CODE_TICKET_SPENT = "ticket_spent"
CHANNEL_CODE_ROLE_MISMATCH = "role_mismatch"
# A first frame that is late, not text, not a hello, or not one this hub reads.
CHANNEL_CODE_HELLO_INVALID = "hello_invalid"
# A hello past the cap on channel sockets, and a join while failed
# admissions are at their limit.
CHANNEL_CODE_CHANNEL_FULL = "channel_full"
CHANNEL_CODE_ADMISSION_PAUSED = "admission_paused"
# A device row that joined under 0.5: a token and no static key.
CHANNEL_CODE_HUB_KEY_MISSING = "hub_key_missing"
# What a request gets when the machine it went to never answered it: the
# stream ran out of time, or the loop did. It is a display code, worded by
# the panel as the word for a machine that has not reported.
CHANNEL_CODE_NEVER_REPORTED = "agent_never_reported"
# A ``connect`` past the socket's limit, and a dial that failed, with its
# reason.
CHANNEL_CODE_CONNECT_LIMIT = "connect_limit"
CHANNEL_CODE_CONNECT_FAILED = "connect_failed"
CHANNEL_CONNECT_REFUSED = "refused"
CHANNEL_CONNECT_TIMEOUT = "timeout"
CHANNEL_CONNECT_UNREACHABLE = "unreachable"

# The state an agent reports for a module. The first four are also the
# words ``want`` takes.
CHANNEL_MODULE_STATE_ABSENT = "absent"
CHANNEL_MODULE_STATE_INSTALLED = "installed"
CHANNEL_MODULE_STATE_STOPPED = "stopped"
CHANNEL_MODULE_STATE_RUNNING = "running"
CHANNEL_MODULE_STATE_INSTALLING = "installing"
CHANNEL_MODULE_STATE_UNINSTALLING = "uninstalling"
CHANNEL_MODULE_STATE_FAILED = "failed"
CHANNEL_MODULE_STATE_UNSUPPORTED = "unsupported"
CHANNEL_MODULE_STATE_INSTALL_FAILED = "install_failed"
CHANNEL_MODULE_WANTS = (
    CHANNEL_MODULE_STATE_ABSENT,
    CHANNEL_MODULE_STATE_INSTALLED,
    CHANNEL_MODULE_STATE_STOPPED,
    CHANNEL_MODULE_STATE_RUNNING,
)
# The wants under which the agent applies the hub's configuration.
CHANNEL_MODULE_CONFIGURED_WANTS = (
    CHANNEL_MODULE_STATE_STOPPED,
    CHANNEL_MODULE_STATE_RUNNING,
)
# The states in which the software is on the machine.
CHANNEL_MODULE_PRESENT_STATES = (
    CHANNEL_MODULE_STATE_INSTALLED,
    CHANNEL_MODULE_STATE_STOPPED,
    CHANNEL_MODULE_STATE_RUNNING,
)
CHANNEL_MODULE_STATES = CHANNEL_MODULE_WANTS + (
    CHANNEL_MODULE_STATE_INSTALL_FAILED,
    CHANNEL_MODULE_STATE_INSTALLING,
    CHANNEL_MODULE_STATE_UNINSTALLING,
    CHANNEL_MODULE_STATE_FAILED,
    CHANNEL_MODULE_STATE_UNSUPPORTED,
)
# The states whose module a press tries again, with a fresh retry mark.
CHANNEL_MODULE_RETRIED_STATES = (
    CHANNEL_MODULE_STATE_FAILED,
    CHANNEL_MODULE_STATE_INSTALL_FAILED,
)
