# Notepad++ RT: publishes the ARM32 plugin zips that Plugins Admin downloads, in their own repository: the plugin
# list in Notepad++ RT 8.9.9.1 (nppPluginList.dll) links every plugin to
# https://github.com/hamed7ir/npp-rt-plugins/releases/download/8.9.9.1/<zip> and checks the zip by its sha256.
# (11-29: first they were files of the npp-rt release itself; GitHub lists release files by name, so the Setups were
# lost among 152 zips.) Double-click publish-plugins.cmd beside this file, or run:
#   powershell -NoProfile -ExecutionPolicy Bypass -File publish-plugins.ps1 [-DryRun]
#
#  1/6 the files here: every zip in files\zips is in files\pl.arm32.json (its sha256 = the "id", its name = the end of
#      the "repository" link) and every plugin in the list has its zip
#  2/6 gh is signed in as hamed7ir
#  3/6 the repository hamed7ir/npp-rt-plugins (made public with only a README when it is not there; a release needs
#      a commit)
#  4/6 the release 8.9.9.1 there (made when it is not there; the latest of that repository - the update check of
#      Notepad++ RT reads npp-rt's releases, not this one)
#  5/6 uploads the zips the release does not have yet (or has with another size), 20 per gh call
#  6/6 downloads every zip through its public link, like Plugins Admin does, and checks its sha256 against the list
# Every step looks first and skips what is done, so after an error a second run goes on from where it stopped.
# Log: publish-log.txt beside this.
#   -DryRun   checks the files here and gh, and only prints what it would do on GitHub
param([switch]$DryRun)
# native tools report through exit codes (Windows PowerShell 5.1 turns their stderr into errors under 'Stop')
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$Owner = 'hamed7ir'
$Repo = $Owner + '/npp-rt-plugins'
$Tag = '8.9.9.1'
$Base = 'https://github.com/' + $Repo + '/releases/download/' + $Tag + '/'
$Description = 'the arm32 plugin zips that plugins admin in notepad++ rt downloads. notepad++ rt: github.com/hamed7ir/npp-rt'
$Title = 'Notepad++ RT ' + $Tag + ' plugins'
$Notes = 'the 152 arm32 plugin zips that plugins admin in notepad++ rt ' + $Tag + ' downloads, each checked by its sha256. you don''t need to download them yourself. notepad++ rt: https://github.com/hamed7ir/npp-rt/releases'
$Here = $PSScriptRoot
$Files = Join-Path $Here 'files'
$Zips = Join-Path $Files 'zips'
$Log = Join-Path $Here 'publish-log.txt'
if ($DryRun) { $Log = Join-Path $Here 'publish-dryrun-log.txt' }
$script:LastCode = 0

function Say([string]$Text, [string]$Color = 'Gray') {
    Write-Host $Text -ForegroundColor $Color
    Add-Content -LiteralPath $Log -Value ((Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + '  ' + $Text) -Encoding UTF8
}

function Format-Args([string[]]$Arguments) {
    ($Arguments | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join ' '
}

# runs a tool with its output on the screen; a non-zero exit code stops the run.
# -GitHub: a step that changes something on GitHub (a dry run only prints it)
function Invoke-Tool([string]$Exe, [string[]]$Arguments, [switch]$GitHub) {
    $line = $Exe + ' ' + (Format-Args $Arguments)
    if ($GitHub -and $DryRun) {
        Say ('  [dry run] would run: ' + $line) 'Yellow'
        return
    }
    Say ('  > ' + $line) 'Cyan'
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw ('{0} ended with exit code {1}' -f [System.IO.Path]::GetFileName($Exe), $LASTEXITCODE) }
}

# a tool's standard output as one string (its error output hidden); its exit code in $script:LastCode
function Get-ToolOutput([string]$Exe, [string[]]$Arguments) {
    $out = & $Exe @Arguments 2>$null
    $script:LastCode = $LASTEXITCODE
    if ($null -eq $out) { return '' }
    return ((@($out) | ForEach-Object { [string]$_ }) -join "`n").Trim()
}

# gh's JSON answer, or $null when gh fails (a repository or release that isn't there)
function Get-Json([string[]]$Arguments) {
    $text = Get-ToolOutput 'gh' $Arguments
    if ($script:LastCode -ne 0 -or $text -eq '') { return $null }
    return ($text | ConvertFrom-Json)
}

function Get-Sha256Hex([byte[]]$Bytes) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return (($sha.ComputeHash($Bytes) | ForEach-Object { $_.ToString('x2') }) -join '') } finally { $sha.Dispose() }
}

# 1/6: zip name -> sha256 from the list, after checking the zips here against it
function Test-Files {
    $json = Join-Path $Files 'pl.arm32.json'
    if (-not (Test-Path -LiteralPath $json)) { throw ('missing ' + $json) }
    $list = Get-Content -LiteralPath $json -Raw -Encoding UTF8 | ConvertFrom-Json
    $want = New-Object 'System.Collections.Generic.Dictionary[string,string]'
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($p in @($list.'npp-plugins')) {
        $url = [string]$p.repository
        if (-not $url.StartsWith($Base, [System.StringComparison]::Ordinal)) { throw ($p.'folder-name' + ': its link is not under ' + $Base + ' (' + $url + ')') }
        $name = $url.Substring($Base.Length)
        # GitHub renames release files with other characters: the link would not find them
        if ($name -cnotmatch '^[A-Za-z0-9][A-Za-z0-9._-]*\.zip$') { throw ($p.'folder-name' + ': GitHub would rename the zip "' + $name + '"') }
        if (-not $seen.Add($name)) { throw ('two plugins in the list use the zip ' + $name) }
        $want[$name] = ([string]$p.id).ToLowerInvariant()
    }
    if ($want.Count -eq 0) { throw ('no plugins in ' + $json) }
    $n = 0
    foreach ($z in @(Get-ChildItem -LiteralPath $Zips -Filter '*.zip' -File)) {
        if (-not $want.ContainsKey($z.Name)) { throw ('files\zips\' + $z.Name + ' is not in the list') }
        $h = (Get-FileHash -LiteralPath $z.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($h -ne $want[$z.Name]) { throw ($z.Name + ' has sha256 ' + $h + ', the list wants ' + $want[$z.Name]) }
        $n++
    }
    foreach ($name in $want.Keys) {
        if (-not (Test-Path -LiteralPath (Join-Path $Zips $name))) { throw ('the list has ' + $name + ', files\zips has not') }
    }
    Say ('  1/6 ' + $n + ' plugin zips here, each one = its sha256 in the list') 'Green'
    return $want
}

# name -> size, state and digest ('sha256:...', or '' when GitHub shows none) of the files the release has (all pages)
function Get-Assets($ReleaseId) {
    $text = Get-ToolOutput 'gh' @('api', '--paginate', ('repos/' + $Repo + '/releases/' + $ReleaseId + '/assets?per_page=100'),
                                  '--jq', '.[] | [.name, .size, .state, .digest] | @tsv')
    if ($script:LastCode -ne 0) { throw 'could not list the release files' }
    $have = New-Object 'System.Collections.Generic.Dictionary[string,object]'
    foreach ($l in ($text -split "`n")) {
        $parts = $l.TrimEnd("`r") -split "`t"
        if ($parts.Count -ge 3 -and $parts[0] -ne '') {
            $d = ''
            if ($parts.Count -ge 4) { $d = $parts[3].Trim() }
            $have[$parts[0]] = [pscustomobject]@{ Size = [int64]$parts[1]; State = $parts[2].Trim(); Digest = $d }
        }
    }
    return , $have
}

# the release has this zip complete: same size, upload finished, GitHub's sha256 (when it shows one) = the list's
function Test-Asset($Have, [string]$Name, [string]$Sha) {
    if (-not $Have.ContainsKey($Name)) { return $false }
    $a = $Have[$Name]
    if ($a.Size -ne (Get-Item -LiteralPath (Join-Path $Zips $Name)).Length -or $a.State -ne 'uploaded') { return $false }
    return ($a.Digest -eq '' -or $a.Digest -eq ('sha256:' + $Sha))
}

Set-Location -LiteralPath $Here
Say ''
if ($DryRun) { Say ('Notepad++ RT plugin zips: DRY RUN (nothing changes on GitHub)') 'Yellow' } else { Say 'Notepad++ RT plugin zips' 'White' }
try {
    # 1. the files here
    $want = Test-Files

    # 2. gh
    if (-not (Get-Command 'gh' -ErrorAction SilentlyContinue)) { throw 'gh is not on PATH' }
    $login = Get-ToolOutput 'gh' @('api', 'user', '--jq', '.login')
    if ($script:LastCode -ne 0 -or $login -ne $Owner) { throw ('gh is not signed in as ' + $Owner + ' (it says "' + $login + '"): run gh auth login') }
    Say ('  2/6 gh is signed in as ' + $login) 'Green'
    if (-not $DryRun) {
        Write-Host ''
        Write-Host ('it makes github.com/' + $Repo + ' (public) if it is not there, the release ' + $Tag + ' there and uploads ' + $want.Count + ' zips.') -ForegroundColor Yellow
        $null = Read-Host 'press enter to start, or close this window to stop'
    }

    # 3. the repository
    $info = Get-Json @('repo', 'view', $Repo, '--json', 'visibility,isEmpty,defaultBranchRef')
    if ($null -eq $info) {
        Invoke-Tool 'gh' @('repo', 'create', $Repo, '--public', '--add-readme', '--description', $Description) -GitHub
        if (-not $DryRun) {
            Say '  waiting for GitHub to make the first commit...'
            for ($i = 0; $i -lt 24; $i++) {
                Start-Sleep -Seconds 5
                $info = Get-Json @('repo', 'view', $Repo, '--json', 'visibility,isEmpty,defaultBranchRef')
                if ($null -ne $info -and -not $info.isEmpty) { break }
            }
            if ($null -eq $info -or $info.isEmpty) { throw ($Repo + ' is not ready after 2 minutes: run this again') }
            Say ('  3/6 repository made: https://github.com/' + $Repo) 'Green'
        }
    } else {
        if ($info.visibility -ne 'PUBLIC') { throw ($Repo + ' is ' + $info.visibility + ': Plugins Admin can only download from a public repository') }
        if ($info.isEmpty) { throw ($Repo + ' has no commit yet, and a release needs one: push a first commit, then run this again') }
        Say ('  3/6 the repository ' + $Repo + ' is there already') 'Green'
    }

    # 4. the release
    $release = $null
    if ($null -ne $info) { $release = Get-Json @('api', ('repos/' + $Repo + '/releases/tags/' + $Tag)) }
    if ($null -eq $release) {
        Invoke-Tool 'gh' @('release', 'create', $Tag, '--repo', $Repo, '--title', $Title, '--latest', '--notes', $Notes) -GitHub
        if (-not $DryRun) {
            $release = Get-Json @('api', ('repos/' + $Repo + '/releases/tags/' + $Tag))
            if ($null -eq $release) { throw ('GitHub has no release ' + $Tag + ' after making it') }
            Say ('  4/6 release made: https://github.com/' + $Repo + '/releases/tag/' + $Tag) 'Green'
        }
    } else {
        if ($release.draft) { throw ('the release ' + $Tag + ' is a draft: its files can not be downloaded without signing in') }
        $kind = 'release'
        if ($release.prerelease) { $kind = 'pre-release' }
        Say ('  4/6 the ' + $kind + ' ' + $Tag + ' is there already') 'Green'
    }
    if ($DryRun -and $null -eq $release) {
        Say ('  5/6 [dry run] would upload all ' + $want.Count + ' zips') 'Yellow'
        Say ''
        Say 'DRY RUN DONE: the files here are right and gh is ready; nothing was changed on GitHub.' 'Green'
        exit 0
    }

    # 5. the uploads
    $have = Get-Assets $release.id
    $todo = @()
    foreach ($name in ($want.Keys | Sort-Object)) {
        if (-not (Test-Asset $have $name $want[$name])) { $todo += (Join-Path $Zips $name) }
    }
    $extra = @($have.Keys | Where-Object { -not $want.ContainsKey($_) })
    if ($todo.Count -eq 0) {
        Say ('  5/6 the release has all ' + $want.Count + ' zips already') 'Green'
    } else {
        Say ('  5/6 uploading ' + $todo.Count + ' of ' + $want.Count + ' zips')
        for ($i = 0; $i -lt $todo.Count; $i += 20) {
            $batch = @($todo[$i..([Math]::Min($i + 19, $todo.Count - 1))])
            Invoke-Tool 'gh' (@('release', 'upload', $Tag, '--repo', $Repo, '--clobber') + $batch) -GitHub
        }
        if ($DryRun) {
            Say ''
            Say 'DRY RUN DONE: nothing was changed on GitHub.' 'Green'
            exit 0
        }
        $have = Get-Assets $release.id
        foreach ($name in $want.Keys) {
            if (-not (Test-Asset $have $name $want[$name])) { throw ('the release still has no complete ' + $name + ' (run this again)') }
        }
        Say ('  5/6 the release has all ' + $want.Count + ' zips now') 'Green'
    }
    $shown = @($want.Keys | Where-Object { $have[$_].Digest -ne '' }).Count
    Say ('      size and upload state right for all ' + $want.Count + '; GitHub''s sha256 = the list for ' + $shown) 'Green'
    if ($extra.Count -gt 0) { Say ('  (the release also has ' + $extra.Count + ' other files: ' + (($extra | Sort-Object) -join ', ') + ')') }
    if ($DryRun) {
        Say ''
        Say 'DRY RUN DONE: nothing was changed on GitHub.' 'Green'
        exit 0
    }

    # 6. what Plugins Admin will get
    Say ('  6/6 downloading every zip through its public link...')
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $wc = New-Object System.Net.WebClient
    $bad = @()
    $n = 0
    foreach ($name in ($want.Keys | Sort-Object)) {
        # up to 3 tries: one dropped connection is not a broken zip (11-29: FWDataViz once, its upload was right)
        $got = ''
        for ($try = 1; $try -le 3; $try++) {
            try {
                $got = Get-Sha256Hex ($wc.DownloadData($Base + $name))
                if ($got -eq $want[$name]) { break }
                $why = 'sha256 ' + $got
            } catch {
                $e = $_.Exception
                while ($null -ne $e.InnerException) { $e = $e.InnerException }   # the real cause, not "an exception occurred"
                $why = $e.Message
                $got = 'download failed: ' + $why
            }
            if ($try -lt 3) {
                Say ('      ' + $name + ': ' + $why + ' - trying again') 'Yellow'
                Start-Sleep -Seconds 5
            }
        }
        if ($got -ne $want[$name]) { $bad += ($name + ' -> ' + $got) }
        $n++
        if ($n % 25 -eq 0) { Say ('      ' + $n + ' of ' + $want.Count) }
    }
    $wc.Dispose()
    if ($bad.Count -gt 0) {
        foreach ($b in $bad) { Say ('      wrong: ' + $b) 'Red' }
        throw ($bad.Count.ToString() + ' zips did not download right 3 times (run this again: it uploads a zip again when its size or GitHub''s sha256 is wrong)')
    }
    Say ('  6/6 all ' + $want.Count + ' zips download from ' + $Base + ' with the sha256 the list wants') 'Green'
    Say ''
    Say 'ALL DONE. plugins admin in notepad++ rt 8.9.9.1 (arm32) can install the plugins now.' 'Green'
    exit 0
} catch {
    Say ''
    Say ('STOPPED: ' + $_.Exception.Message) 'Red'
    Say 'fix that and run this again: it skips the steps that are done.' 'Red'
    exit 1
}
