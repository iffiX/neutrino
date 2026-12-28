# Install one Neutrino package on Windows: the hub, the agent or the client.
# With -Uninstall, remove the Neutrino programs Windows holds.
#
#   irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
#   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) agent
#   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) -Uninstall
#   irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
#
# Run in any PowerShell. Started without administrator rights, the script
# asks Windows for them once and goes on in the window Windows opens, which
# stays open for the next command. $NeutrinoEdition is the edition whose
# hub or agent this script installs, and $NeutrinoReleaseSites that
# edition's release sites its build stamped. The client names no edition and
# comes from $NeutrinoClientReleaseSites, every site of both editions. A
# checkout names no site. The output is numbered steps. The latest release's
# tag is read from latest.json on the sites and, for the site on GitHub,
# from GitHub's API. Every site is tested for $NeutrinoTestSeconds in all,
# and the package comes from the fastest, over $NeutrinoConnections
# connections when its fastest test connection measured under
# $NeutrinoParallelBelow bytes a second; a site that fails or serves other bytes hands the download to the
# next one. For the site on GitHub the script first reads GitHub's addresses
# from $NeutrinoHostsUrl, and DNS is used when that file is not reached.
# Every download runs curl.exe. $env:NEUTRINO_VERSION names the release,
# such as v0.5.0; the latest when unset. $env:NEUTRINO_ASSET_DIR names a
# directory holding SHA256SUMS and the packages, which are installed from
# there with nothing downloaded.
#
# -Uninstall lists the Neutrino programs it finds, asks once, and removes
# them in the order client, agent, hub, each keeping its configuration; a
# component named limits it to that one, and -Yes asks nothing.

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# The edition this script installs; the mainland source tree stamps it cn.
$script:NeutrinoEdition = 'intl'
# The release sites, each the address of a tag's files, {tag} in it, and the
# address of latest.json: the edition's, and the client's.
$script:NeutrinoReleaseSites = @()
$script:NeutrinoClientReleaseSites = @()
# The host of the GitHub release site, GitHub's API of repositories, the
# names GitHub's file servers answer to, and the site the hosts file is read
# from, with the one file-server name it lists.
$script:NeutrinoGitHubHost = 'github.com'
$script:NeutrinoGitHubApi = 'https://api.github.com/repos'
$script:NeutrinoGitHubFileHosts = @('release-assets.githubusercontent.com', 'objects.githubusercontent.com')
$script:NeutrinoHostsUrl = 'https://raw.hellogithub.com/hosts'
$script:NeutrinoHostsFileName = 'objects.githubusercontent.com'
# Addresses of GitHub's file servers that served a release file on
# 2026-12-27, tried after DNS and the hosts file's.
$script:NeutrinoGitHubFileAddresses = @(
    '185.199.108.133', '185.199.109.133', '185.199.110.133', '185.199.111.133',  # scan: allow
    '185.199.108.154', '185.199.109.154', '185.199.110.154', '185.199.111.154',  # scan: allow
    '151.101.0.133', '151.101.64.133', '151.101.128.133', '151.101.192.133'  # scan: allow
)
# The short name of the mainland release site's host.
$script:NeutrinoCnbHost = 'cnb.cool'
# How long, in seconds: the hosts file is waited for, latest.json and the
# API's listing are, the test of the sites takes in all, one ask for a
# signed address may take, GitHub is asked again when its turn comes with no
# signed address, a connection may take to open, and a download may receive
# nothing before its site counts as stalled.
$script:NeutrinoHostsWaitSeconds = 1.5
$script:NeutrinoLatestWaitSeconds = 5
$script:NeutrinoTestSeconds = 3
$script:NeutrinoLinkTrySeconds = 4
$script:NeutrinoLinkWaitSeconds = 60
$script:NeutrinoConnectSeconds = 4
$script:NeutrinoStallSeconds = 20
# The bytes one test connection asks for, and the speed in bytes a second
# of a site's fastest test connection under which the download uses
# $NeutrinoConnections connections.
$script:NeutrinoSampleBytes = 4194304
$script:NeutrinoParallelBelow = 2000000
$script:NeutrinoConnections = 16
# A range is one part in $NeutrinoRangesPerConnection of one connection's
# share of the file, within $NeutrinoRangeMinBytes and $NeutrinoRangeMaxBytes.
# Every $NeutrinoLookSeconds a connection that received less than
# $NeutrinoSlowPercent of the average connection's speed is closed, and one
# under $NeutrinoSlowFloorBytes a second for that long ends; its range goes
# on from where it stopped. A range that receives nothing
# $NeutrinoRangeTries times in a row stops the site.
$script:NeutrinoRangesPerConnection = 8
$script:NeutrinoRangeMinBytes = 262144
$script:NeutrinoRangeMaxBytes = 1048576
$script:NeutrinoLookSeconds = 8
$script:NeutrinoSlowPercent = 50
$script:NeutrinoSlowFloorBytes = 1024
$script:NeutrinoRangeTries = 30
$script:NeutrinoSmallTries = 8
$script:NeutrinoBarWidth = 24
# The column the dots of a step's result line reach.
$script:NeutrinoResultColumn = 44
# What msiexec answers for a finished install or removal, with and without
# a reboot owed.
$NeutrinoInstalledCodes = @(0, 3010)
# How long an install waits for another Windows Installer install, in
# seconds, as the agent's own installs wait; the mutex the Windows Installer
# holds while it installs, and what msiexec answers while another install
# holds it.
$script:NeutrinoLockWaitSeconds = 300
$NeutrinoInstallerMutex = 'Global\_MSIExecute'
$NeutrinoInstallerBusyCode = 1618
# What the script carries into the window opened as administrator: the
# person's settings, and the roaming folder of the account that ran it, where
# that person's client bindings are.
$NeutrinoCarriedVariables = @('NEUTRINO_VERSION', 'NEUTRINO_ASSET_DIR', 'NEUTRINO_PERSON_APPDATA')
# Each component's name in Windows' list of installed programs, in the order
# -Uninstall removes them, and what its removal keeps.
$NeutrinoProducts = @(
    @{ Component = 'client'; Name = 'Neutrino Client'; Text = 'the program goes; the hubs each account joined stay' },
    @{ Component = 'agent'; Name = 'Neutrino Agent'; Text = "the program and its service go; its configuration, shares, accounts and the apps' data stay" },
    @{ Component = 'hub'; Name = 'Neutrino Hub'; Text = 'the network is handed back and the program goes; its configuration and state stay' }
)
$NeutrinoUninstallKeys = @(
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*'
)
# The client installer's property that keeps each account's client
# configuration, the box "Keep my configuration" of its removal dialog.
$NeutrinoClientKeptProperty = 'ISCONFIGKEPT=1'

$script:NeutrinoInvariant = [Globalization.CultureInfo]::InvariantCulture

function Test-NeutrinoAdministrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Whether this machine's agent holds a binding to a hub: a machine that has
# joined is not told to join again. A binding of 0.5 holds no hub key and
# counts as none.
function Test-NeutrinoAgentBound {
    $programData = if ($env:ProgramData) { $env:ProgramData } else { 'C:\ProgramData' }
    $binding = Join-Path $programData 'Neutrino\agent\config\agent.json'
    if (-not (Test-Path -LiteralPath $binding)) { return $false }
    $text = Get-Content -Raw -LiteralPath $binding -ErrorAction SilentlyContinue
    return [bool](($text -match '"token"\s*:\s*"[^"]') -and ($text -match '"hub_key"\s*:\s*"[^"]'))
}

# Whether this machine's hub has been set up: its panel settings hold a
# password hash, which is any value but the example's placeholder.
function Test-NeutrinoHubSetUp {
    $programData = if ($env:ProgramData) { $env:ProgramData } else { 'C:\ProgramData' }
    $settings = Join-Path $programData 'Neutrino\hub\config\web\settings.json'
    if (-not (Test-Path -LiteralPath $settings)) { return $false }
    $text = Get-Content -Raw -LiteralPath $settings -ErrorAction SilentlyContinue
    return [bool]($text -match '"admin_password_hash"\s*:\s*"(?!PLACEHOLDER)[^"]')
}

# Whether the account that ran the script holds a client binding: a person
# who has joined is not told to join again. A binding of 0.5 holds no hub key
# and counts as none.
function Test-NeutrinoClientBound {
    $roaming = if ($env:NEUTRINO_PERSON_APPDATA) { $env:NEUTRINO_PERSON_APPDATA } else { $env:APPDATA }
    if (-not $roaming) { return $false }
    $bindings = Join-Path $roaming 'Neutrino\client\client.json'
    if (-not (Test-Path -LiteralPath $bindings)) { return $false }
    $text = Get-Content -Raw -LiteralPath $bindings -ErrorAction SilentlyContinue
    return [bool](($text -match '"token"\s*:\s*"[^"]') -and ($text -match '"hub_key"\s*:\s*"[^"]'))
}

# Whether another install holds the Windows Installer now.
function Test-NeutrinoInstallerBusy {
    $held = $null
    try {
        if (-not [Threading.Mutex]::TryOpenExisting($NeutrinoInstallerMutex, [ref]$held)) { return $false }
        $held.Dispose()
    } catch [UnauthorizedAccessException] {
        # The mutex exists and another account's install holds it.
        return $true
    }
    return $true
}

# Wait while another install holds the Windows Installer, saying so once, and
# stop with one sentence after the wait.
function Wait-NeutrinoInstaller {
    $waited = 0
    while (Test-NeutrinoInstallerBusy) {
        if ($waited -ge $script:NeutrinoLockWaitSeconds) {
            throw "Another Windows Installer install still runs after $($script:NeutrinoLockWaitSeconds) seconds; nothing was installed. Run this script again once it has finished."
        }
        if ($waited -eq 0) {
            Write-NeutrinoLine "Waiting up to $($script:NeutrinoLockWaitSeconds) seconds for another Windows Installer install to finish"
        }
        Start-Sleep -Seconds 1
        $waited += 1
    }
}

# Run msiexec once the Windows Installer is free, once more when it answers
# that another install holds it. Returns its exit code.
function Invoke-NeutrinoMsiexec {
    param([string[]]$Arguments)
    Wait-NeutrinoInstaller
    $msiexec = Start-Process -FilePath msiexec.exe -Wait -PassThru -ArgumentList $Arguments
    if ($msiexec.ExitCode -eq $NeutrinoInstallerBusyCode) {
        Wait-NeutrinoInstaller
        $msiexec = Start-Process -FilePath msiexec.exe -Wait -PassThru -ArgumentList $Arguments
    }
    return $msiexec.ExitCode
}

function Get-NeutrinoMachine {
    param([string]$Architecture)
    switch ($Architecture.ToUpperInvariant()) {
        'AMD64' { return 'amd64' }
        'X86_64' { return 'amd64' }
        default { return $null }
    }
}

function Find-NeutrinoAsset {
    param([string]$Sums, [string]$Component, [string]$Machine)
    $suffix = if ($script:NeutrinoEdition -eq 'cn' -and $Component -ne 'client') { '-cn' } else { '' }
    $pattern = "^([0-9a-f]{64}) [ *]?(neutrino-$Component-[0-9][^ ]*-windows-$Machine$suffix\.msi)$"
    foreach ($line in Get-Content -LiteralPath $Sums) {
        if ($line -match $pattern) {
            return [pscustomobject]@{ Sha256 = $Matches[1]; Name = $Matches[2] }
        }
    }
    return $null
}

function Get-NeutrinoSha256 {
    param([string]$Path)
    return (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
}

# ---- output ----------------------------------------------------------------

# One line for the person running the script, on the console and in the
# information stream.
function Write-NeutrinoLine {
    param([string]$Text)
    Write-Information -MessageData $Text -InformationAction Continue
}

# "[2/6] text ........ value", the dots reaching the result column.
function Write-NeutrinoResult {
    param([string]$Label, [string]$Value)
    $dots = [math]::Max(3, $script:NeutrinoResultColumn - $Label.Length)
    Write-NeutrinoLine ('{0} {1} {2}' -f $Label, ('.' * $dots), $Value)
}

function Format-NeutrinoNumber {
    param([double]$Value)
    return $Value.ToString('0.0', $script:NeutrinoInvariant)
}

function Format-NeutrinoSpeed {
    param([double]$Rate)
    if ($Rate -ge 1000000) { return (Format-NeutrinoNumber ($Rate / 1000000)) + ' MB/s' }
    return ([math]::Floor($Rate / 1000)).ToString($script:NeutrinoInvariant) + ' KB/s'
}

# One line of the download's bar: the share done, the megabytes, the speed,
# and the time left or the tail given.
function Get-NeutrinoBarLine {
    param([double]$Done, [double]$Total, [double]$Rate, [string]$Tail)
    if ($Total -le 0) { $Total = 1 }
    $width = $script:NeutrinoBarWidth
    $filled = [int][math]::Min($width, [math]::Floor($Done / $Total * $width))
    $bar = ('#' * $filled) + ('.' * ($width - $filled))
    if (-not $Tail -and $Rate -gt 0) {
        $left = ($Total - $Done) / $Rate
        if ($left -ge 90) { $Tail = '{0} min left' -f [int][math]::Round($left / 60) } else { $Tail = '{0} s left' -f [int][math]::Floor($left) }
    }
    return '      [{0}] {1,3}%  {2}/{3} MB  {4}  {5}' -f $bar, [int][math]::Floor($Done / $Total * 100),
        (Format-NeutrinoNumber ($Done / 1000000)), (Format-NeutrinoNumber ($Total / 1000000)), (Format-NeutrinoSpeed $Rate), $Tail
}

# Draw the bar: in place on a console, one line for each tenth otherwise.
function Show-NeutrinoBar {
    param([double]$Done, [double]$Total, [double]$Rate)
    if ($script:IsConsole) {
        $Host.UI.Write("`r" + (Get-NeutrinoBarLine -Done $Done -Total $Total -Rate $Rate -Tail '') + '   ')
    } elseif ($Total -gt 0 -and [math]::Floor($Done * 10 / $Total) -gt $script:Tenth -and $Done -lt $Total) {
        $script:Tenth = [math]::Floor($Done * 10 / $Total)
        Write-NeutrinoLine (Get-NeutrinoBarLine -Done $Done -Total $Total -Rate $Rate -Tail '')
    }
}

function Clear-NeutrinoBar {
    if ($script:IsConsole) { $Host.UI.Write("`r" + (' ' * 78) + "`r") }
}

# ---- curl ------------------------------------------------------------------

# The curl the script runs, the arguments it always takes, and the file
# that keeps nothing: Windows' own curl.exe, which checks no certificate
# revocation.
function Get-NeutrinoCurl {
    if ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) {
        return @{ Path = (Join-Path $env:SystemRoot 'System32\curl.exe'); Always = @('--ssl-no-revoke'); Nothing = 'NUL' }
    }
    return @{ Path = 'curl'; Always = @(); Nothing = '/dev/null' }
}

# Start curl with these arguments; its -w text comes back on standard
# output.
function Open-NeutrinoCurl {
    param([string[]]$Arguments)
    $quoted = foreach ($argument in (@($script:NeutrinoCurl.Always) + $Arguments)) {
        if ($argument -eq '' -or $argument -match '[\s"]') { '"' + $argument.Replace('"', '\"') + '"' } else { $argument }
    }
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $script:NeutrinoCurl.Path
    $info.Arguments = $quoted -join ' '
    $info.UseShellExecute = $false
    $info.RedirectStandardOutput = $true
    $info.CreateNoWindow = $true
    $process = [System.Diagnostics.Process]::Start($info)
    [void]$script:NeutrinoProcesses.Add($process)
    return $process
}

# Run curl to its end. Returns its exit code and its -w text.
function Invoke-NeutrinoCurl {
    param([string[]]$Arguments)
    $process = Open-NeutrinoCurl $Arguments
    $out = $process.StandardOutput.ReadToEnd()
    $process.WaitForExit()
    return @{ Code = $process.ExitCode; Out = $out.Trim() }
}

function Read-NeutrinoCurlOut {
    param($Process)
    $out = $Process.StandardOutput.ReadToEnd()
    $Process.WaitForExit()
    return $out.Trim()
}

function Close-NeutrinoCurl {
    param($Process)
    if ($Process -and -not $Process.HasExited) {
        try { $Process.Kill() } catch { return }
    }
}

# Why curl failed, as every download names it: its exit code, then the HTTP
# status.
function Get-NeutrinoFailureReason {
    param([int]$Code, [string]$Status, [string]$Late)
    switch ($Code) {
        6 { return 'unreachable' }
        7 { return 'unreachable' }
        22 { return "http_$Status" }
        28 { return $Late }
        33 { return 'http_200' }
        default { return 'unreachable' }
    }
}

# The size a file's answer headers give: a range's total, else the length
# of a whole answer.
function Get-NeutrinoHeadSize {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return [long]0 }
    $code = ''
    $range = ''
    $length = ''
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^HTTP\S*\s+(\d+)') { $code = $Matches[1]; $range = ''; $length = '' }
        if ($line -match '^content-range:\s*bytes\s+[\d*-]+/(\d+)') { $range = $Matches[1] }
        if ($line -match '^content-length:\s*(\d+)') { $length = $Matches[1] }
    }
    if ($range) { return [long]$range }
    if ($code -eq '200' -and $length) { return [long]$length }
    return [long]0
}

# ---- addresses and sites ---------------------------------------------------

function Get-NeutrinoFilesAddress {
    param([int]$Index)
    return ([string]$script:NeutrinoReleaseSites[$Index].Files).Replace('{tag}', $script:Tag)
}

function Get-NeutrinoHostOf {
    param([string]$Address)
    return ([Uri]$Address).Authority
}

# curl's arguments that send an address's host to another IP address.
function Get-NeutrinoResolve {
    param([string]$Address, [string]$Ip)
    $uri = [Uri]$Address
    return @('--resolve', "$($uri.Host):$($uri.Port):$Ip")
}

# curl's arguments that send GitHub's file-server names to one IP address,
# on the port of an address of theirs; none for "dns".
function Get-NeutrinoFileResolve {
    param([string]$Ip, [string]$Address)
    if (-not $Ip -or $Ip -eq 'dns') { return @() }
    $port = ([Uri]$Address).Port
    $arguments = @()
    foreach ($name in $script:NeutrinoGitHubFileHosts) { $arguments += @('--resolve', "${name}:${port}:$Ip") }
    return $arguments
}

# The first site whose files are on the GitHub host, and its repository as
# owner/name.
function Find-NeutrinoGitHubSite {
    $script:GitHubSite = -1
    $script:GitHubRepository = ''
    $pattern = '^https?://' + [regex]::Escape($script:NeutrinoGitHubHost) + '/(.+)/releases/download/'
    for ($index = 0; $index -lt @($script:NeutrinoReleaseSites).Count; $index++) {
        if ([string]$script:NeutrinoReleaseSites[$index].Files -match $pattern) {
            $script:GitHubSite = $index
            $script:GitHubRepository = $Matches[1]
            return
        }
    }
}

# The name a person reads for a site.
function Get-NeutrinoSiteName {
    param([int]$Index)
    if ($Index -eq $script:GitHubSite) { return 'GitHub' }
    $address = Get-NeutrinoHostOf ([string]$script:NeutrinoReleaseSites[$Index].Files)
    if ($address -eq $script:NeutrinoCnbHost) { return 'CNB' }
    return $address
}

# ---- the hosts file --------------------------------------------------------

# The address the hosts file gives a name; nothing unless it is an IPv4
# address.
function Get-NeutrinoHostsAddress {
    param([string]$Name)
    foreach ($line in $script:HostsLines) {
        if ($line -match '^\s*(\d+\.\d+\.\d+\.\d+)\s+(\S+)\s*$' -and $Matches[2] -eq $Name) { return $Matches[1] }
    }
    return ''
}

# Read the hosts file, and keep curl's arguments to GitHub and to the API by
# its addresses, and the file servers' addresses: DNS, the hosts file's,
# then the list.
function Read-NeutrinoHostsFile {
    $path = Join-Path $script:Work 'hosts'
    $result = Invoke-NeutrinoCurl @('-s', '--max-time', (Format-NeutrinoNumber $script:NeutrinoHostsWaitSeconds),
        '-o', $path, '-w', '%{http_code} %{time_total}', $script:NeutrinoHostsUrl)
    $fields = @($result.Out -split ' ')
    $script:HostsLines = @()
    $script:HostsSeconds = 0.0
    if ($fields[0] -eq '200' -and (Test-Path -LiteralPath $path)) {
        $script:HostsLines = @(Get-Content -LiteralPath $path)
        $script:HostsSeconds = [double]::Parse($fields[1], $script:NeutrinoInvariant)
    }
    $files = [string]$script:NeutrinoReleaseSites[$script:GitHubSite].Files
    $script:PageResolve = @()
    $address = Get-NeutrinoHostsAddress ([Uri]$files).Host
    if ($address) { $script:PageResolve = Get-NeutrinoResolve $files $address }
    $script:ApiResolve = @()
    $address = Get-NeutrinoHostsAddress ([Uri]$script:NeutrinoGitHubApi).Host
    if ($address) { $script:ApiResolve = Get-NeutrinoResolve $script:NeutrinoGitHubApi $address }
    $script:HostsFileAddress = Get-NeutrinoHostsAddress $script:NeutrinoHostsFileName
    $script:FileAddresses = @('dns')
    foreach ($address in @($script:HostsFileAddress) + $script:NeutrinoGitHubFileAddresses) {
        if ($address -and $script:FileAddresses -notcontains $address) { $script:FileAddresses += $address }
    }
}

# ---- the latest release ----------------------------------------------------

function Open-NeutrinoReader {
    param([string]$Way, [string]$Kind, [string]$Address, [string[]]$Extra = @())
    $path = Join-Path $script:Work "latest.$Way.json"
    $process = Open-NeutrinoCurl (@('-fsL', '--max-time', "$($script:NeutrinoLatestWaitSeconds)") + $Extra +
        @('-o', $path, '-w', '%{http_code} %{time_total}', $Address))
    return @{ Way = $Way; Kind = $Kind; Path = $path; Process = $process; Done = $false; Out = ''; Address = $Address }
}

# GitHub's API listing of the release, read through DNS and through the
# hosts file's address.
function Open-NeutrinoListing {
    param([string]$Path)
    $address = "$($script:NeutrinoGitHubApi)/$($script:GitHubRepository)/releases/$Path"
    $script:ListingReaders = @(Open-NeutrinoReader -Way 'api' -Kind 'listing' -Address $address)
    if ($script:ApiResolve) {
        $script:ListingReaders += Open-NeutrinoReader -Way 'api-hosts' -Kind 'listing' -Address $address -Extra $script:ApiResolve
    }
    return $script:ListingReaders
}

function Get-NeutrinoReaderTag {
    param($Reader)
    try {
        $json = Get-Content -Raw -LiteralPath $Reader.Path | ConvertFrom-Json
    } catch {
        return ''
    }
    if ($Reader.Kind -eq 'listing') { return [string]$json.tag_name }
    return [string]$json.tag
}

# The latest release's tag: every site's latest.json and GitHub's listing
# read at once, and the fastest answer naming a tag taken. Returns the tag,
# the way it came by and its seconds.
function Get-NeutrinoLatestTag {
    $readers = @()
    for ($index = 0; $index -lt @($script:NeutrinoReleaseSites).Count; $index++) {
        $readers += Open-NeutrinoReader -Way "site$index" -Kind 'latest' -Address ([string]$script:NeutrinoReleaseSites[$index].Latest)
    }
    if ($script:GitHubSite -ge 0) {
        $latest = [string]$script:NeutrinoReleaseSites[$script:GitHubSite].Latest
        if ($script:PageResolve) {
            $readers += Open-NeutrinoReader -Way 'page-hosts' -Kind 'latest' -Address $latest `
                -Extra ($script:PageResolve + (Get-NeutrinoFileResolve $script:HostsFileAddress $latest))
        }
        $readers += Open-NeutrinoListing 'latest'
    }
    $clock = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        $found = $null
        $pending = 0
        foreach ($reader in $readers) {
            if (-not $reader.Done) {
                if (-not $reader.Process.HasExited) { $pending += 1; continue }
                $reader.Out = Read-NeutrinoCurlOut $reader.Process
                $reader.Done = $true
            }
            if ($reader.Process.ExitCode -ne 0) { continue }
            $tag = Get-NeutrinoReaderTag $reader
            if (-not $tag) { continue }
            $seconds = [double]::Parse((@($reader.Out -split ' '))[1], $script:NeutrinoInvariant)
            if (-not $found -or $seconds -lt $found.Seconds) {
                $found = @{ Tag = $tag; Way = $reader.Way; Seconds = $seconds }
            }
        }
        if ($found) { return $found }
        if ($pending -eq 0 -or $clock.Elapsed.TotalSeconds -gt $script:NeutrinoLatestWaitSeconds + 2) { break }
        Start-Sleep -Milliseconds 100
    }
    $reasons = @()
    foreach ($reader in $readers) {
        if ($reader.Way -notlike 'site*') { continue }
        $reason = 'timeout'
        if ($reader.Done) {
            if ($reader.Process.ExitCode -eq 0) {
                $reason = 'no_tag'
            } else {
                $reason = Get-NeutrinoFailureReason -Code $reader.Process.ExitCode -Status (@($reader.Out -split ' '))[0] -Late 'timeout'
            }
        }
        $reasons += "$(Get-NeutrinoHostOf $reader.Address) ($reason)"
    }
    throw "No release site named the latest release: $($reasons -join ', ')."
}

# The site an answer of the latest release came from, as a person reads it.
function Get-NeutrinoWayText {
    param([string]$Way)
    if ($Way -like 'api*') { return ([Uri]$script:NeutrinoGitHubApi).Host }
    if ($Way -eq 'page-hosts') { return ([Uri](Get-NeutrinoFilesAddress $script:GitHubSite)).Host }
    return Get-NeutrinoSiteName ([int]$Way.Substring(4))
}

# ---- GitHub's signed addresses ---------------------------------------------

# The API's id of one file of the release, from a listing that names the
# tag; nothing without one.
function Get-NeutrinoAssetId {
    param([string]$Name)
    foreach ($reader in $script:ListingReaders) {
        if (-not $reader.Process.HasExited -or $reader.Process.ExitCode -ne 0) { continue }
        try {
            $listing = Get-Content -Raw -LiteralPath $reader.Path | ConvertFrom-Json
        } catch { continue }
        if ([string]$listing.tag_name -ne $script:Tag) { continue }
        foreach ($asset in $listing.assets) {
            if ($asset.name -eq $Name) { return [string]$asset.id }
        }
        return ''
    }
    return ''
}

# The signed address GitHub sends a release file to: asked of the site and,
# once the listing names the file, of the API, each through DNS and through
# the hosts file's address, all at once, again every try until the wait is
# over; the first answer is taken. Returns @{ Url; Way; Seconds }, or nothing
# with the reason in $script:LinkReason: http_404 when every way of a round
# answered 404, else timeout.
function Get-NeutrinoGitHubLink {
    param([string]$Name, [double]$WaitSeconds)
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $script:LinkReason = 'timeout'
    $sink = $script:NeutrinoCurl.Nothing
    while ($clock.Elapsed.TotalSeconds -lt $WaitSeconds) {
        $id = Get-NeutrinoAssetId $Name
        $asked = @()
        foreach ($way in @('page', 'page-hosts', 'api', 'api-hosts')) {
            $address = (Get-NeutrinoFilesAddress $script:GitHubSite) + $Name
            $extra = @()
            if ($way -eq 'page-hosts') {
                if (-not $script:PageResolve) { continue }
                $extra = $script:PageResolve
            } elseif ($way -like 'api*') {
                if (-not $id) { continue }
                $address = "$($script:NeutrinoGitHubApi)/$($script:GitHubRepository)/releases/assets/$id"
                $extra = @('-H', 'Accept: application/octet-stream')
                if ($way -eq 'api-hosts') {
                    if (-not $script:ApiResolve) { continue }
                    $extra += $script:ApiResolve
                }
            }
            $process = Open-NeutrinoCurl (@('-s', '-o', $sink, '--connect-timeout', "$($script:NeutrinoConnectSeconds)",
                    '--max-time', "$($script:NeutrinoLinkTrySeconds)") + $extra + @('-w', '%{http_code} %{redirect_url}', $address))
            $asked += @{ Way = $way; Process = $process; Answer = $null }
        }
        $round = [Diagnostics.Stopwatch]::StartNew()
        while ($round.Elapsed.TotalSeconds -lt $script:NeutrinoLinkTrySeconds -and $clock.Elapsed.TotalSeconds -lt $WaitSeconds) {
            $done = 0
            $missing = 0
            foreach ($ask in $asked) {
                if (-not $ask.Process.HasExited) { continue }
                if ($null -eq $ask.Answer) { $ask.Answer = Read-NeutrinoCurlOut $ask.Process }
                $done += 1
                $fields = @($ask.Answer -split ' ', 2)
                if ($fields.Count -eq 2 -and $fields[1]) {
                    foreach ($other in $asked) { Close-NeutrinoCurl $other.Process }
                    return @{ Url = $fields[1]; Way = $ask.Way; Seconds = $clock.Elapsed.TotalSeconds }
                }
                if ($fields[0] -eq '404') { $missing += 1 }
            }
            if ($done -eq $asked.Count -and $missing -gt 0) {
                $script:LinkReason = 'http_404'
                return $null
            }
            if ($done -eq $asked.Count) { break }
            Start-Sleep -Milliseconds 100
        }
        foreach ($ask in $asked) { Close-NeutrinoCurl $ask.Process }
    }
    return $null
}

function Get-NeutrinoLinkText {
    param([string]$Way)
    if ($Way -like 'api*') { return ([Uri]$script:NeutrinoGitHubApi).Host }
    return ([Uri](Get-NeutrinoFilesAddress $script:GitHubSite)).Host
}

# ---- small files -----------------------------------------------------------

# Download one small file from one site into a path. Returns nothing when it
# came, else why it failed.
function Save-NeutrinoSmall {
    param([int]$Index, [string]$Name, [string]$Target, [double]$WaitSeconds)
    if ($Index -eq $script:GitHubSite) {
        $link = Get-NeutrinoGitHubLink $Name $WaitSeconds
        if (-not $link) { return $script:LinkReason }
        $result = $null
        for ($try = 0; $try -lt $script:NeutrinoSmallTries; $try++) {
            $address = $script:FileAddresses[$try % $script:FileAddresses.Count]
            $result = Invoke-NeutrinoCurl (@('-fsL', '--connect-timeout', "$($script:NeutrinoConnectSeconds)", '--max-time', '30') +
                (Get-NeutrinoFileResolve $address $link.Url) + @('-o', $Target, '-w', '%{http_code}', $link.Url))
            if ($result.Code -eq 0) { return '' }
        }
        return Get-NeutrinoFailureReason -Code $result.Code -Status $result.Out -Late 'stalled'
    }
    $result = Invoke-NeutrinoCurl @('-fsL', '--connect-timeout', "$($script:NeutrinoConnectSeconds)", '--speed-limit', '1',
        '--speed-time', "$($script:NeutrinoStallSeconds)", '-o', $Target, '-w', '%{http_code}', ((Get-NeutrinoFilesAddress $Index) + $Name))
    if ($result.Code -eq 0) { return '' }
    return Get-NeutrinoFailureReason -Code $result.Code -Status $result.Out -Late 'stalled'
}

# SHA256SUMS from the site whose answer named the tag, then from the others
# in order. Returns the site's index.
function Save-NeutrinoSumsFile {
    param([string]$Way, [string]$Target)
    $order = @()
    if ($Way -like 'api*' -or $Way -eq 'page-hosts') { $order += $script:GitHubSite }
    elseif ($Way -like 'site*') { $order += [int]$Way.Substring(4) }
    for ($index = 0; $index -lt @($script:NeutrinoReleaseSites).Count; $index++) {
        if ($order -notcontains $index) { $order += $index }
    }
    $reasons = @()
    for ($at = 0; $at -lt $order.Count; $at++) {
        $wait = $script:NeutrinoLinkTrySeconds * 2
        if ($at -eq $order.Count - 1) { $wait = $script:NeutrinoLinkWaitSeconds }
        $failure = Save-NeutrinoSmall -Index $order[$at] -Name 'SHA256SUMS' -Target $Target -WaitSeconds $wait
        if (-not $failure) { return $order[$at] }
        $reasons += "$(Get-NeutrinoHostOf (Get-NeutrinoFilesAddress $order[$at])) ($failure)"
    }
    throw "No release site served SHA256SUMS: $($reasons -join ', ')."
}

# ---- the test --------------------------------------------------------------

function Read-NeutrinoSample {
    param($Process)
    $fields = @((Read-NeutrinoCurlOut $Process) -split ' ')
    $sample = @{ Status = $fields[0]; Bytes = 0.0; Speed = 0.0; Code = $Process.ExitCode }
    if (-not $sample.Status) { $sample.Status = '000' }
    if ($fields.Count -ge 3 -and ($fields[0] -eq '206' -or $fields[0] -eq '200')) {
        $bytes = [double]::Parse($fields[1], $script:NeutrinoInvariant)
        $seconds = [double]::Parse($fields[2], $script:NeutrinoInvariant)
        if ($bytes -gt 0 -and $seconds -gt 0) {
            $sample.Bytes = $bytes
            $sample.Speed = $bytes / $seconds
        }
    }
    return $sample
}

# What a site's test connections say: answered with its speed, late, or
# failed with a reason.
function Get-NeutrinoVerdict {
    param($Samples)
    $speed = 0.0
    $best = 0.0
    $isLate = (@($Samples).Count -eq 0)
    foreach ($sample in $Samples) {
        $speed += $sample.Speed
        if ($sample.Speed -gt $best) { $best = $sample.Speed }
        if ($sample.Status -eq '000' -and $sample.Code -eq 28) { $isLate = $true }
    }
    if ($speed -gt 0) { return @{ State = 'answered'; Speed = $speed; Best = $best; Reason = '' } }
    if ($isLate) { return @{ State = 'late'; Speed = 0.0; Best = 0.0; Reason = '' } }
    $first = @($Samples)[0]
    if ($first.Status -ne '000') { return @{ State = 'failed'; Speed = 0.0; Best = 0.0; Reason = "http_$($first.Status)" } }
    return @{ State = 'failed'; Speed = 0.0; Best = 0.0; Reason = (Get-NeutrinoFailureReason -Code $first.Code -Status '000' -Late 'timeout') }
}

# Test every site with the file for the test's seconds in all: two ranged
# connections to a site, and for the GitHub site its signed address, then
# one ranged connection to each file-server address. Returns one result per
# site, in the sites' order.
function Test-NeutrinoEverySite {
    param([string]$Name)
    $sampleBytes = $script:NeutrinoSampleBytes
    $plain = @{}
    for ($index = 0; $index -lt @($script:NeutrinoReleaseSites).Count; $index++) {
        if ($index -eq $script:GitHubSite) { continue }
        $plain[$index] = @()
        foreach ($connection in 0, 1) {
            $first = $connection * $sampleBytes
            $head = Join-Path $script:Work "test.$index.$connection.head"
            $plain[$index] += @{ Head = $head; Process = (Open-NeutrinoCurl @('-s', '-L', '-o', $script:NeutrinoCurl.Nothing,
                        '-D', $head, '-r', "$first-$($first + $sampleBytes - 1)", '--max-time', "$($script:NeutrinoTestSeconds)",
                        '-w', '%{http_code} %{size_download} %{time_total}', ((Get-NeutrinoFilesAddress $index) + $Name))) }
        }
    }
    $script:GitHubLink = $null
    $githubSamples = @()
    if ($script:GitHubSite -ge 0) {
        $script:GitHubLink = Get-NeutrinoGitHubLink $Name $script:NeutrinoTestSeconds
        if ($script:GitHubLink) {
            $left = Format-NeutrinoNumber ([math]::Max(1, $script:NeutrinoTestSeconds - $script:GitHubLink.Seconds))
            $number = 0
            foreach ($address in $script:FileAddresses) {
                $number++
                $head = Join-Path $script:Work "test.github.$number.head"
                $githubSamples += @{ Address = $address; Head = $head; Process = (Open-NeutrinoCurl (@('-s', '-o', $script:NeutrinoCurl.Nothing,
                            '-D', $head, '-r', "0-$($sampleBytes - 1)", '--max-time', $left) +
                        (Get-NeutrinoFileResolve $address $script:GitHubLink.Url) +
                        @('-w', '%{http_code} %{size_download} %{time_total}', $script:GitHubLink.Url))) }
            }
        }
    }
    $results = @()
    for ($index = 0; $index -lt @($script:NeutrinoReleaseSites).Count; $index++) {
        $size = [long]0
        if ($index -eq $script:GitHubSite) {
            $samples = @()
            $answered = @()
            foreach ($sample in $githubSamples) {
                $read = Read-NeutrinoSample $sample.Process
                $samples += $read
                if ($read.Status -eq '206' -and $read.Bytes -gt 0) { $answered += @{ Address = $sample.Address; Bytes = $read.Bytes } }
                if ($size -le 0) { $size = Get-NeutrinoHeadSize $sample.Head }
            }
            $script:GitHubAnswered = @($answered | Sort-Object { $_.Bytes } -Descending | ForEach-Object { $_.Address })
            $verdict = Get-NeutrinoVerdict $samples
            if (-not $script:GitHubLink) {
                if ($script:LinkReason -eq 'http_404') {
                    $verdict = @{ State = 'failed'; Speed = 0.0; Best = 0.0; Reason = 'http_404' }
                } else {
                    $verdict = @{ State = 'late'; Speed = 0.0; Best = 0.0; Reason = '' }
                }
            }
        } else {
            $samples = @()
            foreach ($sample in $plain[$index]) { $samples += Read-NeutrinoSample $sample.Process }
            $verdict = Get-NeutrinoVerdict $samples
            $size = Get-NeutrinoHeadSize $plain[$index][0].Head
        }
        $results += [pscustomobject]@{ Index = $index; State = $verdict.State; Speed = $verdict.Speed; Best = $verdict.Best
            Size = $size; Reason = $verdict.Reason }
    }
    return $results
}

# What the test measured, one line per site.
function Show-NeutrinoTest {
    param($Results)
    foreach ($result in $Results) {
        $text = $result.Reason
        if ($result.State -eq 'answered') { $text = Format-NeutrinoSpeed $result.Speed }
        if ($result.State -eq 'late') { $text = 'no answer' }
        if ($result.Index -eq $script:GitHubSite -and $script:GitHubLink) {
            $from = Get-NeutrinoLinkText $script:GitHubLink.Way
            if ($result.State -eq 'answered') {
                $text = "$text  (link from $from, $(@($script:GitHubAnswered).Count) of $(@($script:FileAddresses).Count) addresses answered)"
            } else {
                $text = "no data yet  (link from $from)"
            }
        }
        Write-NeutrinoLine ('      {0,-8} {1}' -f (Get-NeutrinoSiteName $result.Index), $text)
    }
}

# ---- the download ----------------------------------------------------------

function Get-NeutrinoFileLength {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return (Get-Item -LiteralPath $Path).Length }
    return [long]0
}

# Download over one connection, from where an earlier site stopped. Returns
# nothing when the file is whole, else why it stopped.
function Receive-NeutrinoWhole {
    param([string]$Address, [string[]]$Extra, [string]$Target, [long]$Size)
    $process = Open-NeutrinoCurl (@('-fsL', '-C', '-', '--connect-timeout', "$($script:NeutrinoConnectSeconds)", '--speed-limit', '1',
            '--speed-time', "$($script:NeutrinoStallSeconds)") + $Extra + @('-o', $Target, '-w', '%{http_code}', $Address))
    $history = New-Object System.Collections.Generic.Queue[double]
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $lastDraw = 0.0
    while (-not $process.HasExited) {
        Start-Sleep -Milliseconds 200
        if ($clock.Elapsed.TotalSeconds - $lastDraw -lt 1) { continue }
        $lastDraw = $clock.Elapsed.TotalSeconds
        $received = Get-NeutrinoFileLength $Target
        $history.Enqueue($received)
        if ($history.Count -gt 4) { [void]$history.Dequeue() }
        if ($history.Count -gt 1) { Show-NeutrinoBar -Done $received -Total $Size -Rate (($received - $history.Peek()) / ($history.Count - 1)) }
    }
    $status = Read-NeutrinoCurlOut $process
    if ($process.ExitCode -eq 0) { return '' }
    return Get-NeutrinoFailureReason -Code $process.ExitCode -Status $status -Late 'stalled'
}

# Download over the connections given, the ranges spread over the addresses
# given. Keeps the ranges already whole from an earlier site. Returns
# nothing when the file is whole, else why it stopped.
function Receive-NeutrinoRanged {
    param([string]$Address, [string[]]$Addresses, [string]$Target, [long]$Size, [string]$Name, [int]$Connections)
    $parts = Join-Path $script:Work 'parts'
    if (-not (Test-Path -LiteralPath $parts)) { New-Item -ItemType Directory -Path $parts | Out-Null }
    $rangeBytes = [long][math]::Min($script:NeutrinoRangeMaxBytes,
        [math]::Max($script:NeutrinoRangeMinBytes, [math]::Floor($Size / ($script:NeutrinoConnections * $script:NeutrinoRangesPerConnection))))
    $count = [int][math]::Ceiling($Size / $rangeBytes)
    $isGitHub = ($script:Site -eq $script:GitHubSite)
    $queue = New-Object System.Collections.Generic.Queue[int]
    $doneBytes = [long]0
    for ($index = 0; $index -lt $count; $index++) {
        $part = Join-Path $parts ('p.{0:d6}' -f $index)
        if (Test-Path -LiteralPath $part) { $doneBytes += (Get-Item -LiteralPath $part).Length } else { $queue.Enqueue($index) }
    }
    $active = New-Object System.Collections.ArrayList
    $url = $Address
    $history = New-Object System.Collections.Generic.Queue[double]
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $lastDraw = 0.0
    $lastLook = 0.0
    $failure = ''

    $startRange = {
        param($Range, $Spread)
        $ip = $Spread[($Range.Index + $Range.Asked) % $Spread.Count]
        $Range.Asked++
        $Range.Looked = -1
        $arguments = @('-s', '-N', '-L', '-o', $Range.Next, '-D', $Range.Head, '-r', "$($Range.First + $Range.Have)-$($Range.Last)",
            '--connect-timeout', "$($script:NeutrinoConnectSeconds)", '--speed-limit', "$($script:NeutrinoSlowFloorBytes)",
            '--speed-time', "$($script:NeutrinoLookSeconds)") + (Get-NeutrinoFileResolve $ip $url) + @($url)
        $Range.Process = Open-NeutrinoCurl $arguments
    }

    try {
        while (-not $failure -and ($queue.Count -gt 0 -or $active.Count -gt 0)) {
            foreach ($range in @($active)) {
                if (-not $range.Process.HasExited) { continue }
                [void](Read-NeutrinoCurlOut $range.Process)
                $code = '000'
                if (Test-Path -LiteralPath $range.Head) {
                    foreach ($line in Get-Content -LiteralPath $range.Head) {
                        if ($line -match '^HTTP\S*\s+(\d+)') { $code = $Matches[1] }
                    }
                    Remove-Item -LiteralPath $range.Head -Force
                }
                $before = $range.Have
                if ($code -eq '206' -and (Get-NeutrinoFileLength $range.Next) -gt 0) {
                    $out = New-Object IO.FileStream($range.Temp, [IO.FileMode]::Append, [IO.FileAccess]::Write)
                    $in = [IO.File]::OpenRead($range.Next)
                    try { $in.CopyTo($out) } finally { $in.Dispose(); $out.Dispose() }
                    $range.Have = (Get-Item -LiteralPath $range.Temp).Length
                }
                if (Test-Path -LiteralPath $range.Next) { Remove-Item -LiteralPath $range.Next -Force }
                if ($range.Have -eq ($range.Last - $range.First + 1)) {
                    Move-Item -LiteralPath $range.Temp -Destination $range.Part
                    $doneBytes += $range.Have
                    $active.Remove($range)
                    continue
                }
                if ($range.Have -eq $before) { $range.Tries++ } else { $range.Tries = 0 }
                if (@('200', '404', '410', '416') -contains $code -or (-not $isGitHub -and @('401', '403') -contains $code)) {
                    $failure = "http_$code"
                    break
                }
                if ($code -eq '401' -or $code -eq '403') {
                    $fresh = Get-NeutrinoGitHubLink $Name $script:NeutrinoLinkTrySeconds
                    if ($fresh) { $url = $fresh.Url }
                }
                if ($range.Tries -ge $script:NeutrinoRangeTries) {
                    $failure = 'stalled'
                    break
                }
                & $startRange $range $Addresses
            }
            while (-not $failure -and $active.Count -lt $Connections -and $queue.Count -gt 0) {
                $index = $queue.Dequeue()
                $first = [long]$index * $rangeBytes
                $last = [math]::Min($first + $rangeBytes - 1, $Size - 1)
                $partName = 'p.{0:d6}' -f $index
                $range = @{ Index = $index; First = $first; Last = $last; Have = [long]0; Tries = 0; Asked = 0; Looked = -1
                    Part = (Join-Path $parts $partName); Temp = (Join-Path $parts "$partName.tmp"); Next = (Join-Path $parts "$partName.next")
                    Head = (Join-Path $parts "$partName.head"); Process = $null }
                [IO.File]::WriteAllBytes($range.Temp, [byte[]]@())
                [void]$active.Add($range)
                & $startRange $range $Addresses
            }
            $elapsed = $clock.Elapsed.TotalSeconds
            if ($elapsed - $lastDraw -ge 1) {
                $lastDraw = $elapsed
                $received = $doneBytes
                foreach ($range in $active) { $received += $range.Have + (Get-NeutrinoFileLength $range.Next) }
                $history.Enqueue($received)
                if ($history.Count -gt 4) { [void]$history.Dequeue() }
                if ($history.Count -gt 1) { Show-NeutrinoBar -Done $received -Total $Size -Rate (($received - $history.Peek()) / ($history.Count - 1)) }
                if ($elapsed - $lastLook -ge $script:NeutrinoLookSeconds) {
                    $floor = [math]::Max($script:NeutrinoSlowFloorBytes, $received / $elapsed / $Connections * $script:NeutrinoSlowPercent / 100)
                    foreach ($range in $active) {
                        $has = Get-NeutrinoFileLength $range.Next
                        if ($range.Looked -ge 0 -and $has -ge $range.Looked -and ($has - $range.Looked) / ($elapsed - $lastLook) -lt $floor) {
                            Close-NeutrinoCurl $range.Process
                        }
                        $range.Looked = $has
                    }
                    $lastLook = $elapsed
                }
            }
            Start-Sleep -Milliseconds 100
        }
    } finally {
        foreach ($range in $active) { Close-NeutrinoCurl $range.Process }
    }
    if ($failure) { return $failure }
    $out = [IO.File]::Create($Target)
    try {
        for ($index = 0; $index -lt $count; $index++) {
            $in = [IO.File]::OpenRead((Join-Path $parts ('p.{0:d6}' -f $index)))
            try { $in.CopyTo($out) } finally { $in.Dispose() }
        }
    } finally { $out.Dispose() }
    Remove-Item -LiteralPath $parts -Recurse -Force
    return ''
}

# Download the package from the sites in the test's order, each moving to
# the next on a failure or other bytes, and check it against its digest.
# Stops, naming each site and why it failed, when no site serves it.
function Save-NeutrinoPackage {
    param([string]$Name, [string]$Sha256, $Results, [int]$Step, [int]$Steps)
    $target = Join-Path $script:Work $Name
    $parts = Join-Path $script:Work 'parts'
    $reasons = @()
    foreach ($result in $Results) {
        if ($result.State -eq 'failed') { $reasons += "$(Get-NeutrinoHostOf (Get-NeutrinoFilesAddress $result.Index)) ($($result.Reason))" }
    }
    $order = @($Results | Where-Object { $_.State -eq 'answered' } | Sort-Object -Property Speed -Descending) +
        @($Results | Where-Object { $_.State -eq 'late' })
    $isFirst = $true
    $mode = ''
    foreach ($result in $order) {
        $script:Site = $result.Index
        $siteText = Get-NeutrinoSiteName $result.Index
        $siteAddress = Get-NeutrinoHostOf (Get-NeutrinoFilesAddress $result.Index)
        $connections = 1
        if ($result.Best -lt $script:NeutrinoParallelBelow) { $connections = $script:NeutrinoConnections }
        $addresses = @('dns')
        $bestAddress = 'dns'
        if ($result.Index -eq $script:GitHubSite) {
            if (-not $script:GitHubLink) {
                Write-NeutrinoLine "      GitHub is asked again for up to $($script:NeutrinoLinkWaitSeconds) s"
                $script:GitHubLink = Get-NeutrinoGitHubLink $Name $script:NeutrinoLinkWaitSeconds
                if (-not $script:GitHubLink) {
                    $reasons += "$siteAddress ($($script:LinkReason))"
                    continue
                }
            }
            $address = $script:GitHubLink.Url
            $addresses = $script:FileAddresses
            $named = @($script:GitHubAnswered | Where-Object { $_ -ne 'dns' })
            if ($named.Count -ge 2) { $addresses = $named }
            if (@($script:GitHubAnswered).Count -gt 0) { $bestAddress = @($script:GitHubAnswered)[0] }
        } else {
            $address = (Get-NeutrinoFilesAddress $result.Index) + $Name
        }
        $size = [long]$result.Size
        if ($size -le 0) {
            $head = Join-Path $script:Work 'size.head'
            Remove-Item -Force -LiteralPath $head -ErrorAction SilentlyContinue
            $sized = Invoke-NeutrinoCurl (@('-s', '-L', '-o', $script:NeutrinoCurl.Nothing, '-D', $head, '-r', '0-0',
                    '--connect-timeout', "$($script:NeutrinoConnectSeconds)", '--max-time', '15') +
                (Get-NeutrinoFileResolve $bestAddress $address) + @('-w', '%{http_code}', $address))
            $size = Get-NeutrinoHeadSize $head
            if ($size -le 0) {
                $reasons += "$siteAddress ($(Get-NeutrinoFailureReason -Code $sized.Code -Status $sized.Out -Late 'timeout'))"
                continue
            }
        }
        $using = ''
        if ($connections -gt 1) { $using = ", $connections connections" }
        if ($isFirst) {
            Write-NeutrinoLine "[$Step/$Steps] Downloading $Name ($(Format-NeutrinoNumber ($size / 1000000)) MB) from $siteText$using"
            $isFirst = $false
        } else {
            Write-NeutrinoLine "      Going on from $siteText$using"
        }
        $wanted = 'whole'
        if ($connections -gt 1) { $wanted = 'ranges' }
        if ($mode -ne $wanted) {
            Remove-Item -Recurse -Force -LiteralPath $target, $parts -ErrorAction SilentlyContinue
            $mode = $wanted
        }
        $script:Tenth = 0
        $clock = [Diagnostics.Stopwatch]::StartNew()
        if ($connections -gt 1) {
            $failure = Receive-NeutrinoRanged -Address $address -Addresses $addresses -Target $target -Size $size -Name $Name -Connections $connections
        } else {
            $failure = Receive-NeutrinoWhole -Address $address -Extra (Get-NeutrinoFileResolve $bestAddress $address) -Target $target -Size $size
        }
        if ($failure) {
            Clear-NeutrinoBar
            Write-NeutrinoLine "      $siteText stopped: $failure"
            $reasons += "$siteAddress ($failure)"
            continue
        }
        if ($Sha256 -and (Get-NeutrinoSha256 $target) -ne $Sha256) {
            Clear-NeutrinoBar
            Write-NeutrinoLine "      $siteText sent other bytes"
            $reasons += "$siteAddress (digest_mismatch)"
            Remove-Item -Recurse -Force -LiteralPath $target, $parts -ErrorAction SilentlyContinue
            $mode = ''
            continue
        }
        $took = [math]::Max(1, [int]$clock.Elapsed.TotalSeconds)
        $tookText = "$took s"
        if ($took -ge 90) { $tookText = '{0} min {1} s' -f [int][math]::Floor($took / 60), ($took % 60) }
        $final = Get-NeutrinoBarLine -Done $size -Total $size -Rate ($size / $took) -Tail $tookText
        if ($script:IsConsole) { Write-NeutrinoLine ("`r" + $final + '      ') } else { Write-NeutrinoLine $final }
        return
    }
    throw "No release site served ${Name}: $($reasons -join ', ')."
}

# ---- elevation -------------------------------------------------------------

# This script's own text, however it was started: from a file, or fetched
# and run with Invoke-Expression.
function Get-NeutrinoScriptText {
    $ast = (Get-Command Install-Neutrino).ScriptBlock.Ast
    while ($ast.Parent) { $ast = $ast.Parent }
    return $ast.Extent.Text
}

# Ask Windows once for administrator rights: the same script, with what it
# was given, runs again in a PowerShell window opened as administrator, which
# stays open afterwards.
function Invoke-NeutrinoElevated {
    param([string]$Component, [switch]$Uninstall)
    if (-not $env:NEUTRINO_PERSON_APPDATA) { $env:NEUTRINO_PERSON_APPDATA = $env:APPDATA }
    $copy = Join-Path ([IO.Path]::GetTempPath()) ('neutrino_install_' + [guid]::NewGuid().ToString('N') + '.ps1')
    Set-Content -LiteralPath $copy -Value (Get-NeutrinoScriptText) -Encoding UTF8
    $settings = ''
    foreach ($name in $NeutrinoCarriedVariables) {
        $value = [Environment]::GetEnvironmentVariable($name)
        if ($value) {
            $settings += "`$env:$name = '$($value.Replace("'", "''"))'; "
        }
    }
    $given = $Component
    if ($Uninstall) { $given = "$Component -Uninstall -Yes".Trim() }
    $command = "$settings& '$($copy.Replace("'", "''"))' $given"
    $shell = (Get-Process -Id $PID).Path
    Write-NeutrinoLine 'Neutrino asks Windows for administrator rights once, and goes on in the window it opens.'
    try {
        Start-Process -FilePath $shell -Verb RunAs -ArgumentList @(
            '-NoProfile', '-NoExit', '-ExecutionPolicy', 'Bypass', '-Command', $command
        ) | Out-Null
    } catch {
        if ($Uninstall) { throw 'Windows did not grant administrator rights; nothing was removed.' }
        throw 'Windows did not grant administrator rights; nothing was installed.'
    }
}

# What the machine's and the person's PATH say now, so a program the install
# put on it answers in this window.
function Import-NeutrinoPath {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user = [Environment]::GetEnvironmentVariable('Path', 'User')
    $found = (@($machine, $user) | Where-Object { $_ }) -join ';'
    if ($found) { $env:Path = $found }
}

# ---- uninstall -------------------------------------------------------------

# The Neutrino programs Windows Installer holds, in the order they are
# removed, each with its product code.
function Get-NeutrinoInstalledProduct {
    $entries = @(Get-ItemProperty -Path $NeutrinoUninstallKeys -ErrorAction SilentlyContinue)
    $found = @()
    foreach ($product in $NeutrinoProducts) {
        $entry = $entries | Where-Object { $_.DisplayName -eq $product.Name -and $_.WindowsInstaller -eq 1 } | Select-Object -First 1
        if ($entry) {
            $found += [pscustomobject]@{ Component = $product.Component; Name = $product.Name; Text = $product.Text; Code = $entry.PSChildName }
        }
    }
    return $found
}

# Remove the Neutrino programs this machine holds, or the one named: list
# them, ask once unless told yes, then remove them in order.
function Uninstall-Neutrino {
    param([string]$Component, [switch]$Yes)
    if ($Component -and $Component -notin @('hub', 'agent', 'client')) {
        throw "Name hub, agent or client to remove, not $Component."
    }
    $found = @(Get-NeutrinoInstalledProduct | Where-Object { -not $Component -or $_.Component -eq $Component })
    if ($found.Count -eq 0) {
        if ($Component) { throw "The Neutrino $Component is not installed here." }
        throw 'No Neutrino program is installed here.'
    }
    Write-NeutrinoLine 'Neutrino programs on this machine:'
    foreach ($product in $found) { Write-NeutrinoLine ('  {0,-16} {1}' -f $product.Name, $product.Text) }
    if (-not $Yes) {
        if ([Console]::IsInputRedirected) {
            throw 'There is no console to answer on; nothing was removed. Run the script again with -Yes.'
        }
        $answer = Read-Host 'Remove them? [y/N]'
        if (@('y', 'yes') -notcontains ([string]$answer).Trim().ToLowerInvariant()) { throw 'Nothing was removed.' }
    }
    if (-not (Test-NeutrinoAdministrator)) {
        Invoke-NeutrinoElevated -Component $Component -Uninstall
        return
    }
    $step = 0
    foreach ($product in $found) {
        $step++
        Write-NeutrinoLine "[$step/$($found.Count)] Removing $($product.Name)"
        $arguments = @('/x', $product.Code, '/qn', '/norestart')
        if ($product.Component -eq 'client') { $arguments += $NeutrinoClientKeptProperty }
        $code = Invoke-NeutrinoMsiexec $arguments
        if ($code -notin $NeutrinoInstalledCodes) {
            throw "msiexec exited $code removing $($product.Name); the programs after it were left."
        }
        Write-NeutrinoLine "Removed $($product.Name)"
        if ($code -eq 3010) { Write-NeutrinoLine "Windows needs a restart to finish removing $($product.Name)." }
    }
}

# ---- install ---------------------------------------------------------------

function Install-Neutrino {
    param([string]$Component = '', [switch]$Uninstall, [switch]$Yes)

    if ($Uninstall) {
        Uninstall-Neutrino -Component $Component -Yes:$Yes
        return
    }
    if ($Yes) { throw '-Yes is an option of -Uninstall.' }
    if (-not $Component) { $Component = 'hub' }
    if ($Component -notin @('hub', 'agent', 'client')) {
        throw "Name hub, agent or client to install, not $Component."
    }
    if ($Component -eq 'client') {
        $script:NeutrinoReleaseSites = $script:NeutrinoClientReleaseSites
    }
    $machine = Get-NeutrinoMachine -Architecture $env:PROCESSOR_ARCHITECTURE
    if (-not $machine) {
        throw "No Neutrino package is published for Windows on $env:PROCESSOR_ARCHITECTURE."
    }
    if (-not $env:NEUTRINO_ASSET_DIR -and @($script:NeutrinoReleaseSites).Count -eq 0) {
        throw 'This script names no release site; take it from a release, or set NEUTRINO_ASSET_DIR.'
    }
    if (-not (Test-NeutrinoAdministrator)) {
        Invoke-NeutrinoElevated -Component $Component
        return
    }

    $script:Work = Join-Path ([IO.Path]::GetTempPath()) ('neutrino_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $script:Work | Out-Null
    $script:NeutrinoProcesses = New-Object System.Collections.ArrayList
    $script:NeutrinoCurl = Get-NeutrinoCurl
    $script:IsConsole = -not [Console]::IsOutputRedirected
    $script:ListingReaders = @()
    $script:PageResolve = @()
    $script:ApiResolve = @()
    $script:FileAddresses = @('dns')
    $script:HostsFileAddress = ''
    $script:GitHubAnswered = @()
    try {
        $script:Tag = $env:NEUTRINO_VERSION
        if ($env:NEUTRINO_ASSET_DIR) {
            $steps = 3
            $step = 1
            $source = (Resolve-Path -LiteralPath $env:NEUTRINO_ASSET_DIR).Path
            if (-not (Test-Path -LiteralPath (Join-Path $source 'SHA256SUMS'))) {
                throw "There is no SHA256SUMS in $source."
            }
        } else {
            Find-NeutrinoGitHubSite
            $steps = 6
            if ($script:GitHubSite -ge 0) { $steps = 7 }
            $step = 0
            if ($script:GitHubSite -ge 0) {
                $step++
                Read-NeutrinoHostsFile
                if ($script:PageResolve -or $script:ApiResolve -or $script:HostsFileAddress) {
                    Write-NeutrinoResult "[$step/$steps] Reading GitHub's addresses" "$(([Uri]$script:NeutrinoHostsUrl).Host) ($(Format-NeutrinoNumber $script:HostsSeconds) s)"
                } else {
                    Write-NeutrinoResult "[$step/$steps] Reading GitHub's addresses" 'not reached, DNS is used'
                }
            }
            $step++
            $way = ''
            if ($script:Tag) {
                if ($script:GitHubSite -ge 0) { [void](Open-NeutrinoListing "tags/$($script:Tag)") }
                Write-NeutrinoResult "[$step/$steps] Finding the latest release" "$($script:Tag) (given)"
            } else {
                $latest = Get-NeutrinoLatestTag
                $script:Tag = $latest.Tag
                $way = $latest.Way
                Write-NeutrinoResult "[$step/$steps] Finding the latest release" "$($script:Tag) ($(Get-NeutrinoWayText $way), $(Format-NeutrinoNumber $latest.Seconds) s)"
            }
            $step++
            $sumsSite = Save-NeutrinoSumsFile -Way $way -Target (Join-Path $script:Work 'SHA256SUMS')
            Write-NeutrinoResult "[$step/$steps] Reading SHA256SUMS" (Get-NeutrinoSiteName $sumsSite)
            $source = $script:Work
        }

        $sums = Join-Path $source 'SHA256SUMS'
        $asset = Find-NeutrinoAsset -Sums $sums -Component $Component -Machine $machine
        if (-not $asset) {
            throw "The release publishes no Neutrino $Component package for Windows on $machine."
        }
        $package = Join-Path $source $asset.Name
        if (-not $env:NEUTRINO_ASSET_DIR) {
            $step++
            Write-NeutrinoLine "[$step/$steps] Testing the download sites ($($script:NeutrinoTestSeconds) s)"
            $results = Test-NeutrinoEverySite $asset.Name
            Show-NeutrinoTest $results
            $best = @($results | Where-Object { $_.State -eq 'answered' } | Sort-Object -Property Speed -Descending) +
                @($results | Where-Object { $_.State -eq 'late' })
            if ($best.Count -eq 0) {
                $reasons = @($results | ForEach-Object { "$(Get-NeutrinoHostOf (Get-NeutrinoFilesAddress $_.Index)) ($($_.Reason))" })
                throw "No release site served $($asset.Name): $($reasons -join ', ')."
            }
            $using = ''
            if ($best[0].Best -lt $script:NeutrinoParallelBelow) { $using = ", $($script:NeutrinoConnections) connections" }
            if ($best[0].Best -gt 0) { $using = "$using (fastest connection $(Format-NeutrinoSpeed $best[0].Best))" }
            Write-NeutrinoLine "      Using $(Get-NeutrinoSiteName $best[0].Index)$using"
            $step++
            Save-NeutrinoPackage -Name $asset.Name -Sha256 $asset.Sha256 -Results $results -Step $step -Steps $steps
        }
        if (-not (Test-Path -LiteralPath $package)) {
            throw "There is no $($asset.Name) in $source."
        }
        if ($env:NEUTRINO_ASSET_DIR) {
            Write-NeutrinoResult "[1/$steps] Finding the package in $source" $asset.Name
        }
        if ((Get-NeutrinoSha256 $package) -ne $asset.Sha256) {
            throw "$($asset.Name) does not match its SHA256SUMS line; nothing was installed."
        }
        $step++
        Write-NeutrinoResult "[$step/$steps] Checking the file's SHA256" 'ok'

        $step++
        Write-NeutrinoLine "[$step/$steps] Installing $($asset.Name)"
        $code = Invoke-NeutrinoMsiexec @('/i', "`"$package`"", '/qn', '/norestart')
        if ($code -notin $NeutrinoInstalledCodes) {
            throw "msiexec exited $code installing $($asset.Name)."
        }
        Write-NeutrinoLine "Installed $($asset.Name)"
        if ($code -eq 3010) {
            Write-NeutrinoLine "Windows needs a restart to finish installing $($asset.Name)."
        }
    } finally {
        foreach ($process in $script:NeutrinoProcesses) { Close-NeutrinoCurl $process }
        Remove-Item -Recurse -Force -LiteralPath $script:Work -ErrorAction SilentlyContinue
    }
    Import-NeutrinoPath

    if ($Component -eq 'agent') {
        if (-not (Test-NeutrinoAgentBound)) {
            Write-NeutrinoLine "Next, in this window: nagent join '<enrollment link from the hub's Agents page>'"
        }
        return
    }
    if ($Component -eq 'client') {
        if (-not (Test-NeutrinoClientBound)) {
            Write-NeutrinoLine "Next, in a PowerShell of your own: nclient hub join '<client link from the hub's Clients page>'"
        }
        return
    }
    $nhub = Join-Path $env:ProgramFiles 'Neutrino\hub\nhub.exe'
    if (Test-NeutrinoHubSetUp) {
        try {
            $address = & $nhub open --print 2>$null
        } catch {
            $address = $null
        }
        if ($address) {
            Write-NeutrinoLine "The hub was upgraded; its panel is at: $address"
        } else {
            Write-NeutrinoLine "The hub was upgraded; in this window, & '$nhub' open opens its panel."
        }
        return
    }
    if (-not [Console]::IsInputRedirected) {
        & $nhub setup
        return
    }
    try {
        $address = & $nhub open --print 2>$null
    } catch {
        $address = $null
    }
    if ($address) {
        Write-NeutrinoLine "Next, set the hub up in a browser at: $address"
    } else {
        Write-NeutrinoLine "Next, in this window: & '$nhub' open"
    }
}

Install-Neutrino @args
