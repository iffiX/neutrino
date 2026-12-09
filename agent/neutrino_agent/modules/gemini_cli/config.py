"""The Gemini CLI module's configuration: the accounts it makes Gemini CLI ready for.

Each account is one the person enabled on the machine page. On Windows an
account also carries its password, from the login the hub holds for it,
since a command run as an account there needs its password.

Pure: parsing and validation.
"""

from neutrino_agent.modules.shared.programs import ProgramConfig


class GeminiCliConfig(ProgramConfig):
    """Everything the Gemini CLI module's desired configuration holds."""
