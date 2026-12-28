"""Fixed values of the Remote desktop module: the agent's copy of RustDesk,
where it is registered under RustDesk's own names, where a person's copy is
found, and the two user-tier products it detects."""

REMOTE_DESKTOP_NAME = "remote_desktop"
REMOTE_DESKTOP_RUNNER = "remote_desktop"

# Under the state root: what the module registered, and the settings files a
# share found and wrote over, kept until the switch is off.
REMOTE_DESKTOP_DIR_NAME = "remote_desktop"
REMOTE_DESKTOP_REGISTERED_NAME = "registered.json"
REMOTE_DESKTOP_KEPT_DIR_NAME = "kept"
REMOTE_DESKTOP_KEPT_SETTINGS_DIR_NAME = "settings"
# The name a person's copy is reported by.
REMOTE_DESKTOP_TITLE = "RustDesk"
# The lock every process takes before it changes RustDesk's registration.
REMOTE_DESKTOP_LOCK_NAME = ".lock"

# The port a direct connection lands on.
REMOTE_DESKTOP_DIRECT_PORT = 21118
# What a peer is never sent through: the rendezvous and relay servers are
# the machine's own loopback, where nothing answers, since an empty value
# means upstream's public servers.
REMOTE_DESKTOP_NO_SERVER = "127.0.0.1"

# RustDesk's two settings files.
REMOTE_DESKTOP_OPTIONS_FILE = "RustDesk2.toml"
REMOTE_DESKTOP_PASSWORD_FILE = "RustDesk.toml"  # scan: allow

# The addresses a direct connection is taken from: the agent's forward
# dials the port on the loopback.
REMOTE_DESKTOP_DIRECT_ALLOWED = "127.0.0.1,::1"

# What a share writes into RustDesk2.toml: direct connection on the port
# above from the loopback alone with a permanent password, no rendezvous and
# no relay, file transfer and the clipboard on, the channels the hub does not
# publish off, and on Linux the screen read from the kernel's display, the
# login screen's too.
REMOTE_DESKTOP_SERVER_OPTIONS = (
    ("custom-rendezvous-server", REMOTE_DESKTOP_NO_SERVER),
    ("relay-server", REMOTE_DESKTOP_NO_SERVER),
)
REMOTE_DESKTOP_OPTIONS = REMOTE_DESKTOP_SERVER_OPTIONS + (
    ("direct-server", "Y"),
    ("direct-access-port", str(REMOTE_DESKTOP_DIRECT_PORT)),
    ("whitelist", REMOTE_DESKTOP_DIRECT_ALLOWED),
    ("allow-auto-update", "N"),
    ("verification-method", "use-permanent-password"),
    ("approve-mode", "password"),
    ("enable-file-transfer", "Y"),
    ("enable-tunnel", "N"),
    ("enable-audio", "N"),
    ("enable-terminal", "N"),
    ("enable-remote-restart", "N"),
    ("allow-drm-capture", "Y"),
)

# The flags a RustDesk process runs as a viewer with: one a person may be
# using, which a takeover leaves running.
REMOTE_DESKTOP_VIEWER_FLAGS = (
    "--connect",
    "--play",
    "--file-transfer",
    "--port-forward",
    "--rdp",
    "--view-camera",
    "--terminal",
)

# How long a stopped service or job is waited for, and how often it is
# asked.
REMOTE_DESKTOP_STOP_TIMEOUT_S = 30
REMOTE_DESKTOP_POLL_S = 0.5
REMOTE_DESKTOP_COMMAND_TIMEOUT_S = 60
# The systems whose session host writes its own settings over the root
# service's until root's RustDesk.toml holds an id and a key pair: there the
# service's file is given both.
REMOTE_DESKTOP_SYNCED_OS_NAMES = ("linux", "darwin")
# How long the socket table is believed: the report reads it every few
# seconds.
REMOTE_DESKTOP_LISTEN_TTL_S = 3.0

# Linux: the agent's copy, the unit it writes under RustDesk's own name,
# which overrides a packaged one, and the settings of root and the seat.
REMOTE_DESKTOP_LINUX_PROGRAM = "/usr/lib/neutrino/agent/rustdesk/rustdesk"
REMOTE_DESKTOP_LINUX_UNIT = "rustdesk.service"
REMOTE_DESKTOP_LINUX_UNIT_PATH = "/etc/systemd/system/rustdesk.service"
REMOTE_DESKTOP_LINUX_ROOT_SETTINGS = "/root/.config/rustdesk"
REMOTE_DESKTOP_LINUX_SEAT_SETTINGS = ".config/rustdesk"
# The library RustDesk reads the kernel's display with, in the agent's copy,
# and the one path RustDesk's root service loads it from.
REMOTE_DESKTOP_LINUX_DRM_LIBRARY = "/usr/lib/neutrino/agent/rustdesk/lib/libdrmtap.so.0"
REMOTE_DESKTOP_LINUX_DRM_LINK = "/usr/lib/rustdesk/libdrmtap.so.0"
# Where a packaged RustDesk's program stands.
REMOTE_DESKTOP_LINUX_PERSON_PROGRAMS = (
    "/usr/bin/rustdesk",
    "/usr/lib/rustdesk/rustdesk",
    "/usr/share/rustdesk/rustdesk",
)
REMOTE_DESKTOP_LINUX_UNIT_TEXT = """# Written by the Neutrino agent while this machine's desktop is shared.
[Unit]
Description=RustDesk, the Neutrino agent's copy
Requires=network.target
After=systemd-user-sessions.service

[Service]
Type=simple
ExecStart={program} --service
Restart=on-failure
RestartSec=10
TimeoutStopSec=30
User=root
LimitNOFILE=100000
Environment="PULSE_LATENCY_MSEC=60" "PIPEWIRE_LATENCY=1024/48000"

[Install]
WantedBy=multi-user.target
"""

# macOS: the agent's copy, the two jobs under upstream's
# labels and file names, and the settings of root and the seat.
REMOTE_DESKTOP_DARWIN_APP = (
    "/Library/Application Support/Neutrino/agent/app/rustdesk/RustDesk.app"
)
REMOTE_DESKTOP_DARWIN_SERVICE_LABEL = "com.carriez.RustDesk_service"
REMOTE_DESKTOP_DARWIN_SERVICE_PLIST = (
    "/Library/LaunchDaemons/com.carriez.RustDesk_service.plist"
)
REMOTE_DESKTOP_DARWIN_SESSION_LABEL = "com.carriez.RustDesk_server"
REMOTE_DESKTOP_DARWIN_SESSION_PLIST = (
    "/Library/LaunchAgents/com.carriez.RustDesk_server.plist"
)
REMOTE_DESKTOP_DARWIN_ROOT_SETTINGS = (
    "/var/root/Library/Preferences/com.carriez.RustDesk"
)
REMOTE_DESKTOP_DARWIN_SEAT_SETTINGS = "Library/Preferences/com.carriez.RustDesk"
# What a RustDesk program's path holds on a Mac, whoever's bundle it is.
REMOTE_DESKTOP_DARWIN_PROGRAM_MARK = ".app/Contents/MacOS/"
# Where a person's copy of the publisher's app stands.
REMOTE_DESKTOP_DARWIN_PERSON_APP = "/Applications/RustDesk.app"

# Windows: the agent's copy under its own program folder, the service
# under RustDesk's own name, and LocalService's settings.
REMOTE_DESKTOP_WINDOWS_PROGRAM_PARTS = ("Neutrino", "agent", "rustdesk", "rustdesk.exe")
REMOTE_DESKTOP_WINDOWS_PROGRAM_FILES_DEFAULT = "C:\\Program Files"
REMOTE_DESKTOP_WINDOWS_SERVICE = "RustDesk"
REMOTE_DESKTOP_WINDOWS_DISPLAY_NAME = "RustDesk Service"
REMOTE_DESKTOP_WINDOWS_SYSTEM_ROOT_DEFAULT = "C:\\Windows"
REMOTE_DESKTOP_WINDOWS_SETTINGS_PARTS = (
    "ServiceProfiles",
    "LocalService",
    "AppData",
    "Roaming",
    "RustDesk",
    "config",
)
REMOTE_DESKTOP_WINDOWS_PROGRAM_NAME = "rustdesk.exe"
# A person's copy of the publisher's app: its folder under Program Files, what
# its own uninstaller runs with no window with, how long the uninstall is
# waited for, and the shortcuts its install leaves for everyone.
REMOTE_DESKTOP_WINDOWS_PERSON_DIR_NAME = "RustDesk"
REMOTE_DESKTOP_WINDOWS_UNINSTALL_ARGUMENTS = ("--uninstall",)
REMOTE_DESKTOP_WINDOWS_UNINSTALL_WAIT_S = 120
REMOTE_DESKTOP_WINDOWS_PERSON_SHORTCUTS = (
    ("ProgramData", "Microsoft", "Windows", "Start Menu", "Programs", "RustDesk"),
    ("PUBLIC", "Desktop", "RustDesk.lnk"),
)
# What sc.exe exits with for a service that does not exist.
REMOTE_DESKTOP_WINDOWS_NO_SERVICE = 1060
# A service's start type and state as the service control manager numbers
# them, by the words Win32_Service gives them.
REMOTE_DESKTOP_WINDOWS_START_MODES = {
    0: "Boot",
    1: "System",
    2: "Auto",
    3: "Manual",
    4: "Disabled",
}
REMOTE_DESKTOP_WINDOWS_SERVICE_STATES = {
    1: "Stopped",
    2: "Start Pending",
    3: "Stop Pending",
    4: "Running",
    5: "Continue Pending",
    6: "Pause Pending",
    7: "Paused",
}
# How a RustDesk process's image name starts, compared without case.
REMOTE_DESKTOP_WINDOWS_PROCESS_PREFIX = "rustdesk"

# The user-tier remote desktops the module detects.
REMOTE_DESKTOP_SUPPORTED_PRODUCTS = ("anydesk", "teamviewer")

# How each product identifies itself, and what it answers to.
REMOTE_DESKTOP_PRODUCTS = {
    "anydesk": {
        "binary": "anydesk",
        "service": "anydesk",
        "package": "anydesk",
        "paths": ("/usr/bin/anydesk",),
        "id_argv": ("anydesk", "--get-id"),
        "is_seated": True,
    },
    "teamviewer": {
        "binary": "teamviewer",
        "service": "teamviewerd",
        "package": "teamviewer",
        "paths": ("/usr/bin/teamviewer",),
        "id_argv": ("teamviewer", "info"),
        "is_seated": False,
    },
}
