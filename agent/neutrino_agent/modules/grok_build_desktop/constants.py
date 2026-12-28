"""Fixed values of the Grok Build desktop module."""

# The runner a recipe names, the module's name on the wire, and the
# AppImage's file name in the module's directory on Linux.
GROK_BUILD_DESKTOP_RUNNER = "grok_build_desktop"
GROK_BUILD_DESKTOP_NAME = "grok_build_desktop"
GROK_BUILD_DESKTOP_APPIMAGE = "GrokBuild.AppImage"
# The name a person's copy is reported by.
GROK_BUILD_DESKTOP_TITLE = "Grok Build"
# The app's id each Windows installer for the whole machine records its
# install under, by architecture: the ``win32x64AppId`` and
# ``win32arm64AppId`` of the app's ``product.json``, ``{{…}}``, as Inno
# Setup writes it, the doubled opening brace made one and the doubled
# closing brace kept.
GROK_BUILD_DESKTOP_APP_IDS = {
    "amd64": "{D7D7D7D7-7D7D-7D7D-7D7D-7D7D7D7D7D7D}}",
    "arm64": "{D8D8D8D8-8D8D-8D8D-8D8D-8D8D8D8D8D8D}}",
}
# How often, and how far apart, the module's directory is removed while the
# uninstaller's copy of itself still writes its log there.
GROK_BUILD_DESKTOP_REMOVE_TRIES = 30
GROK_BUILD_DESKTOP_REMOVE_RETRY_S = 1.0
# The installer's own arguments: no start of the app once it is installed.
GROK_BUILD_DESKTOP_INNO_ARGUMENTS = ("/MERGETASKS=!runcode",)
