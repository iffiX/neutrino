# The agent's PowerShell host on Windows: one function per operation the
# agent asks for, and a loop that reads one JSON request per line on standard
# input and writes one JSON answer per line on standard output.
#
# A request is {"id": n, "op": "...", "args": {...}}. An answer is
# {"id": n, "ok": true, "value": {...}, "private_bytes": n}; a function that
# refuses returns @{refusal = @{code = ...; params = ...}}, answered as
# {"id": n, "ok": false, "kind": "refusal", "code": ..., "params": ...}; an
# exception is {"id": n, "ok": false, "kind": "error", "message": ...}.
# The end of standard input ends the loop and the process.

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$WarningPreference = 'SilentlyContinue'
$InformationPreference = 'SilentlyContinue'
# Both streams carry ASCII alone, whichever encoding the console takes.
try {
    [Console]::InputEncoding = New-Object -TypeName Text.UTF8Encoding -ArgumentList $false
    [Console]::OutputEncoding = New-Object -TypeName Text.UTF8Encoding -ArgumentList $false
} catch {
    $Error.Clear()
}

# Whether an error is Windows refusing a login (0x8007052E), in the error's
# message or only in its id and HResult.
function Test-NeutrinoLogonRefused($Failure) {
    $said = "$($Failure.Exception.Message) $($Failure.FullyQualifiedErrorId)"
    $hresult = '{0:X8}' -f $Failure.Exception.HResult
    return ($said -match '0x8007052E') -or ($hresult -eq '8007052E')
}

# The refusal a login Windows rejects at registration answers.
function Get-NeutrinoLogonRefusal($Account) {
    return @{refusal = @{code = 'credential_invalid'; params = @{account = $Account}}}
}

# The scheduled tasks a name matches, empty for no match. Another process
# removing any task fails a read, so a failed read is tried again, and one that
# keeps failing throws.
function Get-NeutrinoScheduledTask($TaskName) {
    $failure = $null
    foreach ($turn in 1..5) {
        $failures = $null
        $found = @(Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue `
                -ErrorVariable failures)
        $failure = @($failures | Where-Object {
                "$($_.FullyQualifiedErrorId)" -notlike 'CmdletizationQuery_NotFound*'
            })[0]
        if ($null -eq $failure) {
            return $found
        }
        Start-Sleep -Milliseconds 200
    }
    throw "the task read failed: $($failure.Exception.Message)"
}

# One task: whether it is there, its description and its state.
function Get-NeutrinoTask($Request) {
    $task = @(Get-NeutrinoScheduledTask $Request.task)[0]
    if ($null -eq $task) {
        return @{is_present = $false; description = ''; state = ''}
    }
    return @{is_present = $true; description = "$($task.Description)"; state = "$($task.State)"}
}

# Each task whose name starts with the prefix: its state and its last result.
function Get-NeutrinoTaskState($Request) {
    $tasks = @()
    foreach ($task in @(Get-NeutrinoScheduledTask "$($Request.prefix)*")) {
        $info = Get-ScheduledTaskInfo -TaskName $task.TaskName
        $tasks += @{
            name = "$($task.TaskName)"
            state = "$($task.State)"
            last_result = [int64]$info.LastTaskResult
        }
    }
    return @{tasks = $tasks}
}

# Registers an instance's task under the account's login: at startup, no time
# limit, started again a minute after it stops, a limited token, and the
# priority asked for, the Task Scheduler's own where none is.
function Register-NeutrinoTask($Request) {
    $action = New-ScheduledTaskAction -Execute $Request.program -Argument $Request.arguments
    $trigger = New-ScheduledTaskTrigger -AtStartup
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) `
        -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
    if ($Request.priority) {
        $settings.Priority = [int]$Request.priority
    }
    try {
        Register-ScheduledTask -TaskName $Request.task -Description $Request.description `
            -Action $action -Trigger $trigger -Settings $settings `
            -User $Request.account -Password $Request.password -RunLevel Limited -Force | Out-Null
    } catch {
        if (Test-NeutrinoLogonRefused $_) {
            return Get-NeutrinoLogonRefusal $Request.account
        }
        throw
    }
    return @{}
}

# Registers an instance's task in the account's desktop session: at the
# account's logon, with its interactive token and no password, no time limit,
# started again a minute after it stops, a limited token.
function Register-NeutrinoSessionTask($Request) {
    $action = New-ScheduledTaskAction -Execute $Request.program -Argument $Request.arguments
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $Request.account
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) `
        -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
    $principal = New-ScheduledTaskPrincipal -UserId $Request.account -LogonType Interactive `
        -RunLevel Limited
    Register-ScheduledTask -TaskName $Request.task -Description $Request.description `
        -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
        -Force | Out-Null
    return @{}
}

# Registers a one-shot task under the account's login with a time limit and a
# limited token, and starts it. A run of the task still going is stopped first.
function Invoke-NeutrinoOneShotTask($Request) {
    $action = New-ScheduledTaskAction -Execute $Request.program -Argument $Request.arguments
    $settings = New-ScheduledTaskSettingsSet `
        -ExecutionTimeLimit (New-TimeSpan -Seconds $Request.timeout_s) `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Stop-ScheduledTask -TaskName $Request.task -ErrorAction SilentlyContinue | Out-Null
    try {
        Register-ScheduledTask -TaskName $Request.task -Action $action -Settings $settings `
            -User $Request.account -Password $Request.password -RunLevel Limited -Force | Out-Null
    } catch {
        if (Test-NeutrinoLogonRefused $_) {
            return Get-NeutrinoLogonRefusal $Request.account
        }
        throw
    }
    Start-ScheduledTask -TaskName $Request.task | Out-Null
    return @{}
}

# Enables a task and starts it.
function Start-NeutrinoTask {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if ($PSCmdlet.ShouldProcess($Request.task)) {
        Enable-ScheduledTask -TaskName $Request.task | Out-Null
        Start-ScheduledTask -TaskName $Request.task | Out-Null
    }
    return @{}
}

# Enables a task without starting it.
function Enable-NeutrinoTask {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if ($PSCmdlet.ShouldProcess($Request.task)) {
        Enable-ScheduledTask -TaskName $Request.task | Out-Null
    }
    return @{}
}

# Stops a task's run and disables it; a task that is not there is left.
function Stop-NeutrinoTask {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if ($PSCmdlet.ShouldProcess($Request.task)) {
        Stop-ScheduledTask -TaskName $Request.task -ErrorAction SilentlyContinue | Out-Null
        Disable-ScheduledTask -TaskName $Request.task -ErrorAction SilentlyContinue | Out-Null
    }
    return @{}
}

# Stops a task's run and unregisters it; a task that is not there is left.
function Unregister-NeutrinoTask($Request) {
    Stop-ScheduledTask -TaskName $Request.task -ErrorAction SilentlyContinue | Out-Null
    Unregister-ScheduledTask -TaskName $Request.task -Confirm:$false `
        -ErrorAction SilentlyContinue | Out-Null
    return @{}
}

# Removes every firewall rule whose name starts with the prefix.
function Remove-NeutrinoFirewallRule {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if ($PSCmdlet.ShouldProcess($Request.prefix)) {
        Remove-NetFirewallRule -Name "$($Request.prefix)*" -ErrorAction SilentlyContinue | Out-Null
    }
    return @{}
}

# The services, the scheduled tasks and the firewall rules whose names start
# with the prefix.
function Get-NeutrinoAddition($Request) {
    $services = @(Get-Service -Name "$($Request.prefix)*" -ErrorAction SilentlyContinue |
        ForEach-Object { [string]$_.Name })
    $tasks = @(Get-NeutrinoScheduledTask "$($Request.prefix)*" |
        ForEach-Object { [string]$_.TaskName })
    $rules = @(Get-NetFirewallRule -Name "$($Request.prefix)*" -ErrorAction SilentlyContinue |
        ForEach-Object { [string]$_.Name })
    return @{services = $services; tasks = $tasks; rules = $rules}
}

# Stops and deletes the services named, stops and unregisters the tasks
# named, and removes the firewall rules named.
function Remove-NeutrinoAddition {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess('the agent''s additions')) {
        return @{}
    }
    foreach ($name in @($Request.services)) {
        Stop-Service -Name $name -Force -ErrorAction SilentlyContinue | Out-Null
        & sc.exe delete $name | Out-Null
    }
    foreach ($name in @($Request.tasks)) {
        Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue | Out-Null
        Unregister-ScheduledTask -TaskName $name -Confirm:$false `
            -ErrorAction SilentlyContinue | Out-Null
    }
    foreach ($name in @($Request.rules)) {
        Remove-NetFirewallRule -Name $name -ErrorAction SilentlyContinue | Out-Null
    }
    return @{}
}

# The relays' rules: each firewall rule whose name starts with the prefix,
# with the port it allows and the adapter it is scoped to.
function Get-NeutrinoRelayRule($Request) {
    $rules = @()
    foreach ($rule in @(Get-NetFirewallRule -Name "$($Request.prefix)*" -ErrorAction SilentlyContinue)) {
        $port = @($rule | Get-NetFirewallPortFilter)[0]
        $scope = @($rule | Get-NetFirewallInterfaceFilter)[0]
        $rules += @{
            name = "$($rule.Name)"
            port = "$($port.LocalPort)"
            alias = "$($scope.InterfaceAlias)"
        }
    }
    return @{rules = $rules}
}

# Removes the relays' rules named, and adds one inbound allow rule for TCP to
# each port asked for, scoped to its adapter.
function Set-NeutrinoRelayRule {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess('the relays'' rules')) {
        return @{}
    }
    foreach ($name in @($Request.remove)) {
        Remove-NetFirewallRule -Name $name -ErrorAction SilentlyContinue | Out-Null
    }
    foreach ($rule in @($Request.add)) {
        New-NetFirewallRule -Name $rule.name -DisplayName $rule.name `
            -Direction Inbound -Action Allow -Protocol TCP -LocalPort $rule.port `
            -InterfaceAlias $rule.alias -Profile Any | Out-Null
    }
    return @{}
}

# The program a shortcut starts; empty for no shortcut at the path.
function Get-NeutrinoShortcut($Request) {
    if (-not (Test-Path -LiteralPath $Request.path -PathType Leaf)) {
        return @{target = ''}
    }
    $shell = New-Object -ComObject WScript.Shell
    return @{target = "$($shell.CreateShortcut($Request.path).TargetPath)"}
}

# Writes a shortcut to a program, starting in the folder asked for.
function Set-NeutrinoShortcut {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess($Request.path)) {
        return @{}
    }
    $folder = Split-Path -Parent $Request.path
    if (-not (Test-Path -LiteralPath $folder -PathType Container)) {
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
    }
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($Request.path)
    $shortcut.TargetPath = $Request.target
    $shortcut.WorkingDirectory = $Request.directory
    $shortcut.Save()
    return @{}
}

# The thermal zones the firmware exposes, in tenths of a kelvin; none on most
# machines.
function Get-NeutrinoThermalZone {
    $readings = @()
    try {
        $zones = @(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature)
        foreach ($zone in $zones) {
            $readings += [double]$zone.CurrentTemperature
        }
    } catch {
        $readings = @()
    }
    return @{readings = $readings}
}

# The SMB server's state, the shares whose description starts with the
# marker, the sessions and the listed accounts.
function Get-NeutrinoShare($Request) {
    $svc = Get-Service -Name LanmanServer -ErrorAction SilentlyContinue
    $is_running = [bool]($svc -and $svc.Status -eq 'Running')
    $shares = @()
    foreach ($share in @(if ($is_running) { Get-SmbShare -ErrorAction SilentlyContinue })) {
        if (-not "$($share.Description)".StartsWith($Request.marker)) {
            continue
        }
        $access = @()
        foreach ($entry in @(Get-SmbShareAccess -Name $share.Name)) {
            $access += @{account = "$($entry.AccountName)"; right = "$($entry.AccessRight)"}
        }
        $shares += @{
            name = $share.Name
            path = $share.Path
            description = "$($share.Description)"
            access = $access
        }
    }
    $sessions = @()
    foreach ($session in @(if ($is_running) { Get-SmbSession -ErrorAction SilentlyContinue })) {
        $sessions += @{
            user = "$($session.ClientUserName)"
            address = "$($session.ClientComputerName)"
        }
    }
    $users = @()
    foreach ($name in @($Request.accounts)) {
        $held = Get-LocalUser -Name $name -ErrorAction SilentlyContinue
        $users += @{
            name = $name
            is_present = [bool]$held
            is_enabled = [bool]($held -and $held.Enabled)
        }
    }
    return @{
        is_present = [bool]$svc
        is_running = $is_running
        shares = $shares
        sessions = $sessions
        users = $users
    }
}

# Each path's own allow rules for the listed accounts, and whether the path
# inherits nothing from its parent. A path that is missing or unreadable is
# not present, and an account with no SID holds no rule.
function Get-NeutrinoFolderAccess($Request) {
    $names = @{}
    foreach ($name in @($Request.accounts)) {
        try {
            $account = New-Object -TypeName Security.Principal.NTAccount -ArgumentList $name
            $names["$($account.Translate([Security.Principal.SecurityIdentifier]).Value)"] = $name
        } catch {
            continue
        }
    }
    $folders = @()
    foreach ($path in @($Request.paths)) {
        $acl = $null
        if (Test-Path -LiteralPath $path) {
            $acl = Get-Acl -LiteralPath $path -ErrorAction SilentlyContinue
        }
        if (-not $acl) {
            $folders += @{path = $path; is_present = $false; is_protected = $false; rules = @()}
            continue
        }
        $rules = @()
        foreach ($rule in @($acl.GetAccessRules($true, $false, [Security.Principal.SecurityIdentifier]))) {
            $sid = "$($rule.IdentityReference.Value)"
            if ("$($rule.AccessControlType)" -ne 'Allow' -or -not $names.ContainsKey($sid)) {
                continue
            }
            $rules += @{
                account = $names[$sid]
                rights = [int]$rule.FileSystemRights
                inheritance = [int]$rule.InheritanceFlags
                propagation = [int]$rule.PropagationFlags
            }
        }
        $folders += @{
            path = $path
            is_present = $true
            is_protected = [bool]$acl.AreAccessRulesProtected
            rules = $rules
        }
    }
    return @{folders = $folders}
}

# Leaves off a share whose name a share the module did not make has, and
# refuses an account name the module did not make, then converges the
# server, the accounts and the shares, and deletes the block rule an earlier
# version made when it finds one; the shares' folders are granted by the
# agent afterwards. Without is_served the server is left as it is and no
# share is made.
function Set-NeutrinoShare {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess('the file share')) {
        return @{notes = @()}
    }
    $computer = $env:COMPUTERNAME
    $notes = @()
    $accounts_made = @()
    # A read of a stopped server of Manual start type starts it.
    $is_readable = $Request.is_served -or ((Get-Service -Name LanmanServer).Status -eq 'Running')
    # A share the server refuses, or whose name a share of the person's has,
    # is left off, and every other one is served.
    $refused = @()
    $taken = @()
    foreach ($s in @($Request.shares)) {
        $held = if ($is_readable) { Get-SmbShare -Name $s.name -ErrorAction SilentlyContinue }
        $is_ours = (@($Request.owned_shares) -contains $s.name) -and
            "$($held.Description)".StartsWith($Request.marker)
        if ($held -and -not $is_ours) {
            $taken += $s.name
            $refused += @{name = $s.name; code = 'share_name_taken'}
        }
    }
    foreach ($u in @($Request.users)) {
        $held = Get-LocalUser -Name $u -ErrorAction SilentlyContinue
        $is_ours = (@($Request.owned_accounts) -contains $u) -or
            ("$($held.Description)" -eq $Request.marker)
        if ($held -and -not $is_ours) {
            return @{refusal = @{code = 'user_name_taken'; params = @{user = $u}}}
        }
    }
    if ($Request.is_served) {
        $svc = Get-Service -Name LanmanServer
        if ("$($svc.StartType)" -eq 'Disabled') {
            Set-Service -Name LanmanServer -StartupType Automatic | Out-Null
        }
        if ($svc.Status -ne 'Running') {
            Start-Service -Name LanmanServer | Out-Null
            $notes += 'started the server'
        }
        foreach ($name in @($Request.server_dependents)) {
            Start-Service -Name $name -ErrorAction SilentlyContinue | Out-Null
        }
    }
    $retired =Get-NetFirewallRule -Name $Request.retired_rule_name -ErrorAction SilentlyContinue
    if ($retired) {
        Remove-NetFirewallRule -Name $Request.retired_rule_name -ErrorAction SilentlyContinue | Out-Null
        $notes += 'removed the fence'
    }
    $hidden = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon\SpecialAccounts\UserList'
    if (-not (Test-Path -Path $hidden)) {
        New-Item -Path $hidden -Force | Out-Null
    }
    foreach ($u in @($Request.users)) {
        if (-not (Get-LocalUser -Name $u -ErrorAction SilentlyContinue)) {
            # A session of an account of this name deleted by hand keeps its old token.
            foreach ($session in @(if ($is_readable) { Get-SmbSession -ErrorAction SilentlyContinue })) {
                if ("$($session.ClientUserName)".EndsWith("\$u")) {
                    Close-SmbSession -SessionId $session.SessionId -Force | Out-Null
                }
            }
            New-LocalUser -Name $u -NoPassword -Disabled -AccountNeverExpires `
                -UserMayNotChangePassword -Description $Request.marker | Out-Null
            Set-LocalUser -Name $u -PasswordNeverExpires $true | Out-Null
            $notes += "created account $u"
            $accounts_made += $u
        }
        New-ItemProperty -Path $hidden -Name $u -Value 0 -PropertyType DWord -Force | Out-Null
    }
    foreach ($u in @($Request.retired_accounts)) {
        $held = Get-LocalUser -Name $u -ErrorAction SilentlyContinue
        if ($held -and $held.Enabled) {
            Disable-LocalUser -Name $u | Out-Null
            $notes += "retired $u"
        }
    }
    foreach ($name in @($Request.removed_shares)) {
        $held = if ($is_readable) { Get-SmbShare -Name $name -ErrorAction SilentlyContinue }
        if ($held -and "$($held.Description)".StartsWith($Request.marker)) {
            Remove-SmbShare -Name $name -Force | Out-Null
            $notes += "removed share $name"
        }
    }
    foreach ($s in @($Request.shares)) {
        if (-not $Request.is_served) {
            continue
        }
        if ($taken -contains $s.name) {
            continue
        }
        try {
            $wanted = @()
            foreach ($u in @($s.accounts)) {
                $wanted += "$computer\$u"
            }
            $held = Get-SmbShare -Name $s.name -ErrorAction SilentlyContinue
            if ($held -and $held.Path -ne $s.path) {
                Remove-SmbShare -Name $s.name -Force | Out-Null
                $held = $null
            }
            if (-not $held) {
                $made = @{Name = $s.name; Path = $s.path; Description = $s.description}
                if ($wanted.Count -eq 0) {
                    $made.FullAccess = $Request.share_owner
                } elseif ($s.share_right -eq 'Change') {
                    $made.ChangeAccess = $wanted
                } else {
                    $made.ReadAccess = $wanted
                }
                New-SmbShare @made | Out-Null
                $notes += "created share $($s.name)"
                continue
            }
            Set-SmbShare -Name $s.name -Description $s.description -Force | Out-Null
            foreach ($entry in @(Get-SmbShareAccess -Name $s.name)) {
                $account = "$($entry.AccountName)"
                $is_kept = ($wanted -contains $account) -and ("$($entry.AccessRight)" -eq $s.share_right)
                if ($wanted.Count -eq 0) {
                    $is_kept = $account -eq $Request.share_owner
                }
                if (-not $is_kept) {
                    Revoke-SmbShareAccess -Name $s.name -AccountName $account -Force | Out-Null
                }
            }
            foreach ($account in $wanted) {
                Grant-SmbShareAccess -Name $s.name -AccountName $account `
                    -AccessRight $s.share_right -Force | Out-Null
            }
            if ($wanted.Count -eq 0) {
                Grant-SmbShareAccess -Name $s.name -AccountName $Request.share_owner `
                    -AccessRight Full -Force | Out-Null
            }
        } catch {
            $refused += @{name = $s.name; detail = "$($_.Exception.Message)"}
        }
    }
    # The SID each account of the record's and of the configuration's holds now.
    $sids = @{}
    foreach ($u in @($Request.users) + @($Request.owned_accounts)) {
        $held = Get-LocalUser -Name $u -ErrorAction SilentlyContinue
        if ($held) {
            $sids[$u] = "$($held.SID.Value)"
        }
    }
    return @{notes = $notes; refused = $refused; sids = $sids; made = $accounts_made}
}

# Deletes every share whose description starts with the marker, and every
# account whose description is the marker and whose name starts with one of
# the prefixes or the record lists, never an account by its name's start
# alone, with its sessions on the server and its entry in the sign-in
# screen's hidden list, and every entry of that list under a prefix whose
# account is gone; answers the
# folders of the shares and the SIDs of the accounts, whose entries the
# agent then takes off those folders. Without is_served the shares and the
# sessions are read only while the server runs.
function Clear-NeutrinoShare {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess('the file share')) {
        return @{notes = @(); paths = @(); sids = @()}
    }
    $notes = @()
    $paths = @()
    $sids = @()
    # A read of a stopped server of Manual start type starts it.
    $is_readable = $Request.is_served -or ((Get-Service -Name LanmanServer).Status -eq 'Running')
    foreach ($share in @(if ($is_readable) { Get-SmbShare -ErrorAction SilentlyContinue })) {
        if ("$($share.Description)".StartsWith($Request.marker)) {
            $paths += "$($share.Path)"
            Remove-SmbShare -Name $share.Name -Force | Out-Null
            $notes += "swept share $($share.Name)"
        }
    }
    $hidden = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon\SpecialAccounts\UserList'
    foreach ($user in @(Get-LocalUser -ErrorAction SilentlyContinue)) {
        $is_marked = "$($user.Description)" -eq $Request.marker
        $is_named = @($Request.user_prefixes | Where-Object { "$($user.Name)".StartsWith($_) }).Count -gt 0
        $is_ours = $is_marked -and ($is_named -or (@($Request.earlier_accounts) -contains "$($user.Name)"))
        if (-not $is_ours) {
            continue
        }
        $sids += "$($user.SID.Value)"
        # A session keeps the token of the account it signed in as.
        foreach ($session in @(if ($is_readable) { Get-SmbSession -ErrorAction SilentlyContinue })) {
            if ("$($session.ClientUserName)".EndsWith("\$($user.Name)")) {
                Close-SmbSession -SessionId $session.SessionId -Force | Out-Null
            }
        }
        Remove-LocalUser -SID $user.SID | Out-Null
        Remove-ItemProperty -Path $hidden -Name $user.Name -ErrorAction SilentlyContinue
        $notes += "swept account $($user.Name)"
    }
    foreach ($name in @((Get-Item -Path $hidden -ErrorAction SilentlyContinue).Property)) {
        $is_named = @($Request.user_prefixes | Where-Object { "$name".StartsWith($_) }).Count -gt 0
        if ($is_named -and -not (Get-LocalUser -Name $name -ErrorAction SilentlyContinue)) {
            Remove-ItemProperty -Path $hidden -Name $name -ErrorAction SilentlyContinue
        }
    }
    return @{notes = $notes; paths = $paths; sids = $sids}
}

# Takes down the marked shares the record lists; with is_removed also
# disables the listed accounts.
function Remove-NeutrinoShare {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess('the file share')) {
        return @{}
    }
    # A read of a stopped server of Manual start type starts it.
    $is_running = (Get-Service -Name LanmanServer).Status -eq 'Running'
    foreach ($name in @($Request.owned_shares)) {
        $held = if ($is_running) { Get-SmbShare -Name $name -ErrorAction SilentlyContinue }
        if ($held -and "$($held.Description)".StartsWith($Request.marker)) {
            Remove-SmbShare -Name $name -Force | Out-Null
        }
    }
    if ($Request.is_removed) {
        foreach ($u in @($Request.owned_accounts)) {
            $held = Get-LocalUser -Name $u -ErrorAction SilentlyContinue
            if ($held -and $held.Enabled) {
                Disable-LocalUser -Name $u | Out-Null
            }
        }
    }
    return @{}
}

# The SMB server's start type, whether it runs, and the names of the services
# that depend on it and run.
function Get-NeutrinoShareServer($Request) {
    $svc = Get-Service -Name LanmanServer
    $dependents = @()
    foreach ($dependent in @($svc.DependentServices)) {
        if ($dependent.Status -eq 'Running') {
            $dependents += "$($dependent.Name)"
        }
    }
    return @{
        start_type = "$($svc.StartType)"
        is_running = ($svc.Status -eq 'Running')
        dependents = $dependents
    }
}

# Disables the SMB server, and stops it and every service that depends on it.
function Stop-NeutrinoShareServer {
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSReviewUnusedParameter', 'Request')]
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess('the SMB server')) {
        return @{}
    }
    # A read of the server starts it while it is enabled, and a stop then fails.
    Set-Service -Name LanmanServer -StartupType Disabled | Out-Null
    if ((Get-Service -Name LanmanServer).Status -ne 'Stopped') {
        Stop-Service -Name LanmanServer -Force | Out-Null
    }
    return @{}
}

# Gives the SMB server the start type it had, and runs or stops it as it did.
# Each listed service a stop took down starts again with it.
function Set-NeutrinoShareServer {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess('the SMB server')) {
        return @{}
    }
    Set-Service -Name LanmanServer -StartupType $Request.start_type | Out-Null
    if ($Request.is_running) {
        Start-Service -Name LanmanServer | Out-Null
        foreach ($name in @($Request.dependents)) {
            Start-Service -Name $name -ErrorAction SilentlyContinue | Out-Null
        }
    } else {
        Stop-Service -Name LanmanServer -Force -ErrorAction SilentlyContinue | Out-Null
    }
    return @{}
}

# The SMB server's latest events, oldest first: the time, the event id and
# the first line of the message. wevtutil renders the newest events first,
# in UTF-16, and an empty or missing log leaves no line.
function Get-NeutrinoShareLog($Request) {
    $info = New-Object -TypeName Diagnostics.ProcessStartInfo
    $info.FileName = Join-Path -Path $env:SystemRoot -ChildPath 'System32\wevtutil.exe'
    $info.Arguments = "qe `"$($Request.log_name)`" /c:$([int]$Request.lines) " +
        '/rd:true /f:RenderedXml /uni:true'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.StandardOutputEncoding = [Text.Encoding]::Unicode
    $process = [Diagnostics.Process]::Start($info)
    $rendered = $process.StandardOutput.ReadToEnd()
    $null = $process.StandardError.ReadToEnd()
    $process.WaitForExit()
    $lines = @()
    if ($process.ExitCode -ne 0) {
        return @{lines = $lines}
    }
    $events = @(([xml]"<Events>$rendered</Events>").DocumentElement.ChildNodes)
    for ($k = $events.Count - 1; $k -ge 0; $k--) {
        $system = $events[$k].System
        $id = $system.EventID
        if ($id -is [Xml.XmlElement]) {
            $id = $id.InnerText
        }
        $time = ([DateTime]::Parse($system.TimeCreated.SystemTime)).ToString('s')
        $first = @("$($events[$k].RenderingInfo.Message)" -split '\r?\n' | Where-Object { $_.Trim() })
        $text = if ($first.Count -gt 0) { $first[0].Trim() } else { '' }
        $lines += "$time $id $text".TrimEnd()
    }
    return @{lines = $lines}
}

# Sets one listed account's password and lets it sign in over the network.
function Set-NeutrinoSharePassword {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess($Request.name)) {
        return @{}
    }
    $secret = New-Object -TypeName Security.SecureString
    foreach ($character in $Request.password.ToCharArray()) {
        $secret.AppendChar($character)
    }
    Set-LocalUser -Name $Request.name -Password $secret -PasswordNeverExpires $true | Out-Null
    Enable-LocalUser -Name $Request.name | Out-Null
    return @{}
}

# A module's service account: whether it is there, its SID, names and flags,
# whether the sign-in screen hides it, and the SIDs of the local groups it is
# a member of.
function Get-NeutrinoServiceAccount($Request) {
    $user = Get-LocalUser -Name $Request.account -ErrorAction SilentlyContinue
    if (-not $user) {
        return @{is_present = $false}
    }
    $hidden = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon\SpecialAccounts\UserList'
    $shown = (Get-ItemProperty -Path $hidden -Name $user.Name -ErrorAction SilentlyContinue).$($user.Name)
    $groups = @()
    $entry = [ADSI]"WinNT://$env:COMPUTERNAME/$($user.Name),user"
    foreach ($group in @($entry.Groups())) {
        $bytes = $group.GetType().InvokeMember('objectSid', 'GetProperty', $null, $group, $null)
        $sid = New-Object -TypeName Security.Principal.SecurityIdentifier -ArgumentList $bytes, 0
        $groups += "$($sid.Value)"
    }
    return @{
        is_present = $true
        sid = "$($user.SID.Value)"
        full_name = "$($user.FullName)"
        description = "$($user.Description)"
        is_enabled = [bool]$user.Enabled
        is_password_expiring = ($null -ne $user.PasswordExpires)
        can_change_password = [bool]$user.UserMayChangePassword
        is_hidden = (($null -ne $shown) -and ([int]$shown -eq 0))
        groups = $groups
    }
}

# Makes a module's service account when it is missing, sets its password
# when one is given, its names and flags, enables it, hides it from the
# sign-in screen and takes it out of every local group.
function Set-NeutrinoServiceAccount {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess($Request.account)) {
        return @{}
    }
    $secret = $null
    if ($Request.password) {
        $secret = New-Object -TypeName Security.SecureString
        foreach ($character in $Request.password.ToCharArray()) {
            $secret.AppendChar($character)
        }
    }
    if (-not (Get-LocalUser -Name $Request.account -ErrorAction SilentlyContinue)) {
        New-LocalUser -Name $Request.account -Password $secret -FullName $Request.full_name `
            -Description $Request.description -PasswordNeverExpires -UserMayNotChangePassword `
            -AccountNeverExpires | Out-Null
    } elseif ($secret) {
        Set-LocalUser -Name $Request.account -Password $secret | Out-Null
    }
    Set-LocalUser -Name $Request.account -FullName $Request.full_name `
        -Description $Request.description -PasswordNeverExpires $true `
        -UserMayChangePassword $false -AccountNeverExpires | Out-Null
    Enable-LocalUser -Name $Request.account | Out-Null
    $hidden = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon\SpecialAccounts\UserList'
    if (-not (Test-Path -Path $hidden)) {
        New-Item -Path $hidden -Force | Out-Null
    }
    New-ItemProperty -Path $hidden -Name $Request.account -Value 0 -PropertyType DWord -Force | Out-Null
    $entry = [ADSI]"WinNT://$env:COMPUTERNAME/$($Request.account),user"
    foreach ($group in @($entry.Groups())) {
        $bytes = $group.GetType().InvokeMember('objectSid', 'GetProperty', $null, $group, $null)
        $sid = New-Object -TypeName Security.Principal.SecurityIdentifier -ArgumentList $bytes, 0
        Remove-LocalGroupMember -SID $sid -Member $Request.account | Out-Null
    }
    return @{}
}

# Deletes a module's service account by its SID: its profile, found by the
# SID in the profile list, then the account and its entry in the sign-in
# screen's hidden list. A profile folder the removal leaves after its entry
# is gone is deleted with rmdir, which follows no junction. A profile Windows
# keeps loaded keeps the account, unless is_deferred: then the account goes,
# and a task of SYSTEM's tries the profile the same way at each start, every
# 10 seconds for 2 minutes, and unregisters itself once the entry and the
# folder are gone. Answers whether the profile stays, with the failure that
# kept it.
function Remove-NeutrinoServiceAccount {
    [CmdletBinding(SupportsShouldProcess = $true)]
    [OutputType([hashtable])]
    param($Request)
    if (-not $PSCmdlet.ShouldProcess($Request.account)) {
        return @{is_profile_left = $true; detail = ''}
    }
    $key = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\$($Request.sid)"
    $filter = "SID='$($Request.sid)'"
    $folder = "$((Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue).ProfileImagePath)"
    $detail = ''
    foreach ($held in @(Get-CimInstance -ClassName Win32_UserProfile -Filter $filter)) {
        try {
            $held | Remove-CimInstance
        } catch {
            $detail = "$($_.Exception.Message)"
        }
    }
    if ($folder -and -not (Test-Path -LiteralPath $key) -and (Test-Path -LiteralPath $folder)) {
        & cmd.exe /c rmdir /s /q $folder 2>&1 | Out-Null
    }
    $is_left = (Test-Path -LiteralPath $key) -or ($folder -and (Test-Path -LiteralPath $folder))
    if ($is_left -and -not $Request.is_deferred) {
        return @{is_profile_left = $true; detail = $detail}
    }
    if ($is_left) {
        $task = "$($Request.task_prefix)$($Request.sid)"
        $command = "foreach (`$turn in 1..12) { " +
            "Get-CimInstance -ClassName Win32_UserProfile -Filter `"$filter`" | " +
            "Remove-CimInstance -ErrorAction SilentlyContinue; " +
            "if (-not (Test-Path -LiteralPath '$key') -and (Test-Path -LiteralPath '$folder')) { " +
            "cmd.exe /c rmdir /s /q `"$folder`" }; " +
            "if (-not (Test-Path -LiteralPath '$key') -and -not (Test-Path -LiteralPath '$folder')) { " +
            "Unregister-ScheduledTask -TaskName $task -Confirm:`$false; break }; Start-Sleep 10 }"
        $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
        $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
            -Argument "-NoProfile -NonInteractive -EncodedCommand $encoded"
        $trigger = New-ScheduledTaskTrigger -AtStartup
        $principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount `
            -RunLevel Highest
        Register-ScheduledTask -TaskName $task -Action $action -Trigger $trigger `
            -Principal $principal -Force | Out-Null
    }
    if (Get-LocalUser -SID $Request.sid -ErrorAction SilentlyContinue) {
        Remove-LocalUser -SID $Request.sid | Out-Null
    }
    $hidden = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon\SpecialAccounts\UserList'
    Remove-ItemProperty -Path $hidden -Name $Request.account -ErrorAction SilentlyContinue
    return @{is_profile_left = [bool]$is_left; detail = $detail}
}

# Each operation the agent sends, by its name.
$NeutrinoOperations = @{
    'task_read' = 'Get-NeutrinoTask'
    'task_states' = 'Get-NeutrinoTaskState'
    'task_write' = 'Register-NeutrinoTask'
    'task_write_session' = 'Register-NeutrinoSessionTask'
    'task_enable' = 'Enable-NeutrinoTask'
    'task_run_once' = 'Invoke-NeutrinoOneShotTask'
    'task_start' = 'Start-NeutrinoTask'
    'task_stop' = 'Stop-NeutrinoTask'
    'task_remove' = 'Unregister-NeutrinoTask'
    'rules_forget' = 'Remove-NeutrinoFirewallRule'
    'added_list' = 'Get-NeutrinoAddition'
    'added_remove' = 'Remove-NeutrinoAddition'
    'thermal_zones' = 'Get-NeutrinoThermalZone'
    'share_status' = 'Get-NeutrinoShare'
    'folder_access' = 'Get-NeutrinoFolderAccess'
    'share_apply' = 'Set-NeutrinoShare'
    'share_withdraw' = 'Remove-NeutrinoShare'
    'share_sweep' = 'Clear-NeutrinoShare'
    'share_server_read' = 'Get-NeutrinoShareServer'
    'share_server_stop' = 'Stop-NeutrinoShareServer'
    'share_server_set' = 'Set-NeutrinoShareServer'
    'share_log' = 'Get-NeutrinoShareLog'
    'share_password' = 'Set-NeutrinoSharePassword'
    'relay_rules_read' = 'Get-NeutrinoRelayRule'
    'relay_rules_write' = 'Set-NeutrinoRelayRule'
    'shortcut_read' = 'Get-NeutrinoShortcut'
    'shortcut_write' = 'Set-NeutrinoShortcut'
    'service_account_read' = 'Get-NeutrinoServiceAccount'
    'service_account_write' = 'Set-NeutrinoServiceAccount'
    'service_account_remove' = 'Remove-NeutrinoServiceAccount'
}

# The answer to one request line: the function's value, its refusal, or the
# error it raised.
function Get-NeutrinoAnswer($Line) {
    $id = $null
    try {
        $request = ConvertFrom-Json -InputObject $Line
        $id = $request.id
        $name = $NeutrinoOperations["$($request.op)"]
        if (-not $name) {
            throw "no operation named $($request.op)"
        }
        $value = @(& $name $request.args)[-1]
        if ($value -is [hashtable] -and $value.ContainsKey('refusal')) {
            return @{
                id = $id
                ok = $false
                kind = 'refusal'
                code = $value.refusal.code
                params = $value.refusal.params
            }
        }
        return @{id = $id; ok = $true; value = $value}
    } catch {
        return @{id = $id; ok = $false; kind = 'error'; message = "$($_.Exception.Message)"}
    }
}

# One answer as one line of JSON, every character beyond ASCII escaped.
function ConvertTo-NeutrinoLine($Answer) {
    $json = ConvertTo-Json -InputObject $Answer -Compress -Depth 8
    return [regex]::Replace($json, '[^\x00-\x7F]', {
            param($found)
            '\u{0:x4}' -f [int][char]$found.Value
        })
}

while ($true) {
    $line = [Console]::In.ReadLine()
    if ($null -eq $line) {
        break
    }
    $answer = Get-NeutrinoAnswer $line
    $answer.private_bytes = [Diagnostics.Process]::GetCurrentProcess().PrivateMemorySize64
    [Console]::Out.WriteLine((ConvertTo-NeutrinoLine $answer))
    [Console]::Out.Flush()
}
