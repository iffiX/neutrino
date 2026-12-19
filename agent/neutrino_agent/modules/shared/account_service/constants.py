"""Fixed values of the account service layer: the names a module's services
take on each system, and where their definitions and their logs are written."""

# Linux: one template unit per module, systemd's ``%i`` standing for the
# instance's account, and one environment file per instance.
ACCOUNT_SERVICE_SYSTEMD_DIR = "/etc/systemd/system"
ACCOUNT_SERVICE_UNIT_PREFIX = "neutrino_"
ACCOUNT_SERVICE_UNIT_SUFFIX = ".service"
ACCOUNT_SERVICE_TEMPLATE_ACCOUNT = "%i"
ACCOUNT_SERVICE_ENVIRONMENT_SUFFIX = ".env"
# Linux, a program run in the account's desktop session: one template unit
# of the user manager per module, which starts with the session's
# graphical-session.target for the account it names alone; each account's
# environment is a file root keeps that the account reads, under
# ``session/<account>/`` in the module's directory, and the output goes to a
# file of the account's under the agent's log directory.
ACCOUNT_SERVICE_SYSTEMD_USER_DIR = "/etc/systemd/user"
ACCOUNT_SERVICE_SESSION_TARGET = "graphical-session.target"
ACCOUNT_SERVICE_SESSION_DIR_NAME = "session"
ACCOUNT_SERVICE_SESSION_ENVIRONMENT_NAME = "environment"
ACCOUNT_SERVICE_LINUX_LOG_DIR = "/var/log/neutrino/agent"

# macOS: one LaunchDaemon per instance, its output in its own log file.
ACCOUNT_SERVICE_LAUNCHD_DIR = "/Library/LaunchDaemons"
ACCOUNT_SERVICE_LAUNCHD_PREFIX = "com.neutrino."
ACCOUNT_SERVICE_PLIST_SUFFIX = ".plist"
ACCOUNT_SERVICE_DARWIN_LOG_DIR = "/Library/Logs/Neutrino/agent"
# macOS, a program run in the account's desktop session: one LaunchAgent per
# instance, which launchd loads into every account's GUI session at its
# login, and which runs the program for its own account alone.
ACCOUNT_SERVICE_LAUNCH_AGENTS_DIR = "/Library/LaunchAgents"
ACCOUNT_SERVICE_DARWIN_SESSION_TYPE = "Aqua"
# The process every account signed in at a Mac's desktop runs as itself.
ACCOUNT_SERVICE_DARWIN_SESSION_PROCESS = "loginwindow"

# Windows: one scheduled task per instance under the account's login, run
# through the command interpreter so its output lands in its log beside the
# program; a service with an environment runs a script under ``run``.
ACCOUNT_SERVICE_TASK_PREFIX = "neutrino_"
ACCOUNT_SERVICE_TASK_MARKER = "neutrino:"
ACCOUNT_SERVICE_WINDOWS_SHELL = "cmd.exe"
ACCOUNT_SERVICE_WINDOWS_SCRIPT_DIR_NAME = "run"
ACCOUNT_SERVICE_WINDOWS_SCRIPT_SUFFIX = ".cmd"
# Where a task's output goes when the service discards it.
ACCOUNT_SERVICE_WINDOWS_NULL_DEVICE = "NUL"
# The name an older build gave the inbound firewall rule of an instance's
# port, between the module's name and the port; every rule under it goes.
ACCOUNT_SERVICE_WINDOWS_RULE_INFIX = "_port_"
# What a task's last result is when Windows could not sign its account in.
ACCOUNT_SERVICE_LOGON_FAILURES = (0x8007052E,)
# The state of a task whose program runs.
ACCOUNT_SERVICE_WINDOWS_TASK_RUNNING = "Running"
# The state of an enabled task whose program does not run.
ACCOUNT_SERVICE_WINDOWS_TASK_READY = "Ready"

# Windows, a program run in the account's desktop session: the task starts
# at the account's logon with its interactive token, and its command line runs
# under a console host that shows no window.
ACCOUNT_SERVICE_WINDOWS_CONSOLE_HOST = "conhost.exe"
ACCOUNT_SERVICE_WINDOWS_HEADLESS_FLAG = "--headless"

# The code of an instance run in its account's desktop session while the
# account is not signed in at the machine's desktop.
ACCOUNT_SERVICE_SIGNED_OUT_CODE = "account_not_signed_in"

# The end of every instance's log file.
ACCOUNT_SERVICE_LOG_SUFFIX = ".log"

# A folder root owns that an instance's account reads, and the files the
# agent writes in it: root's alone with an access entry for the account.
ACCOUNT_SERVICE_READ_DIR_MODE = {"linux": 0o700, "darwin": 0o700}
ACCOUNT_SERVICE_READ_FILE_MODE = {"linux": 0o600, "darwin": 0o600}
# The whole access list ``setfacl --set`` gives such a folder and such a
# file on Linux: root's own rights, read for the one account, nothing for
# the group and the others.
ACCOUNT_SERVICE_READ_DIR_ACL = (
    "user::rwx,user:{uid}:r-x,group::---,mask::r-x,other::---"
)
ACCOUNT_SERVICE_READ_FILE_ACL = (
    "user::rw-,user:{uid}:r--,group::---,mask::r--,other::---"
)
ACCOUNT_SERVICE_DARWIN_READ_DIR_RIGHTS = "list,search,readattr,readextattr,readsecurity"
ACCOUNT_SERVICE_DARWIN_READ_FILE_RIGHTS = "read,readattr,readextattr,readsecurity"
# What a file is written as beside its place before it is renamed in.
ACCOUNT_SERVICE_STAGED_SUFFIX = ".new"
# How many bytes of a file in such a folder are read at most to compare it.
ACCOUNT_SERVICE_READ_LIMIT = 1024 * 1024
