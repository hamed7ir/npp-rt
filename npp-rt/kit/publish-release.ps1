# Notepad++ RT: publishes the 8.9.9.1 release on github.com/hamed7ir/npp-rt. Double-click publish-release.cmd beside
# this file (the release folder F:\npp-rt\deliver\release-8.9.9.1), or run:
#   powershell -NoProfile -ExecutionPolicy Bypass -File publish-release.ps1 [-DryRun]
#
#  1/8 the files here match SHA256SUMS.txt, their names are GitHub-safe, RELEASE-NOTES.md is here
#  2/8 gh is signed in as hamed7ir, git has your name and e-mail (the commits get them)
#  3/8 the branch npp-rt in D:\repo\npp-rt (fork\make-fork.sh: upstream's v8.9.9.1, one commit per series patch,
#      the npp-rt folder + README); checks that its files are the ones the release was built from
#  4/8 pushes the branch (never over another one)
#  5/8 the repository's default branch = npp-rt (its page shows this README)
#  6/8 the tag 8.9.9.1 on the branch: the pre-release made it on gh's README commit, it moves only from there
#  7/8 uploads the Setups, portable zips and SHA256SUMS.txt to the release, then makes it the full, latest release
#      with RELEASE-NOTES.md (the 152 plugin zips of Plugins Admin are on it already: publish-plugins)
#  8/8 checks what GitHub has: the files (size, sha256), the plugin zips, latest = 8.9.9.1 with both Setups (what the
#      update check reads), branch and tag
# Every step looks first and skips what is done, so after an error a second run goes on from where it stopped.
# Log: publish-log.txt beside this.
#   -DryRun   builds the branch in a copy of the clone (F:\npp-rt\work\dryrun-fork, commits by "npp-rt dry run"),
#             checks it, and only prints what it would do on GitHub
param([switch]$DryRun)
# native tools report through exit codes (Windows PowerShell 5.1 turns their stderr into errors under 'Stop')
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$Owner = 'hamed7ir'
$Repo = $Owner + '/npp-rt'
$Url = 'https://github.com/' + $Repo + '.git'
$Tag = '8.9.9.1'
$Branch = 'npp-rt'
$Base = 'v8.9.9.1'
$Title = 'Notepad++ RT ' + $Tag
$Here = $PSScriptRoot
$Files = @('Npp-RT-Setup-8.9.9.1-arm32.exe', 'Npp-RT-8.9.9.1-arm32-portable.zip', 'Npp-RT-Setup-8.9.9.1-x64.exe',
           'Npp-RT-8.9.9.1-x64-portable.zip', 'SHA256SUMS.txt')
$Notes = Join-Path $Here 'RELEASE-NOTES.md'
$Src = 'F:\npp-rt\src'
$Series = 'F:\npp-rt\series'
$Project = 'F:\npp-rt\src\npp-rt'
$PluginList = 'F:\npp-rt\deliver\publish-plugins-8.9.9.1\files\pl.arm32.json'
$Clone = 'D:\repo\npp-rt'
if ($DryRun) { $Clone = 'F:\npp-rt\work\dryrun-fork' }
$Sh = 'C:\Program Files\Git\bin\sh.exe'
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

# gh's JSON answer, or $null when gh fails (a release that isn't there)
function Get-Json([string[]]$Arguments) {
    $text = Get-ToolOutput 'gh' $Arguments
    if ($script:LastCode -ne 0 -or $text -eq '') { return $null }
    return ($text | ConvertFrom-Json)
}

# the commit a ref points to on GitHub, '' when it isn't there
function Get-RemoteRef([string]$Ref) {
    $text = Get-ToolOutput 'git' @('ls-remote', $Url, $Ref)
    if ($script:LastCode -ne 0) { throw ('git ls-remote ' + $Url + ' failed') }
    foreach ($l in ($text -split "`n")) {
        $parts = $l -split "`t"
        if ($parts.Count -eq 2 -and $parts[1] -eq $Ref) { return $parts[0] }
    }
    return ''
}

# name -> size, state and digest of the files the release has (all pages)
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

# the release has this file complete: same size, upload finished, GitHub's sha256 (when it shows one) = ours
function Test-Asset($Have, [string]$Name, [int64]$Size, [string]$Sha) {
    if (-not $Have.ContainsKey($Name)) { return $false }
    $a = $Have[$Name]
    if ($a.Size -ne $Size -or $a.State -ne 'uploaded') { return $false }
    return ($a.Digest -eq '' -or $a.Digest -eq ('sha256:' + $Sha))
}

function Get-Sha([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }

# 1/8
function Test-ReleaseFiles {
    $sums = Join-Path $Here 'SHA256SUMS.txt'
    if (-not (Test-Path -LiteralPath $sums)) { throw ('missing ' + $sums) }
    $n = 0
    foreach ($line in Get-Content -LiteralPath $sums) {
        if ($line -match '^([0-9a-f]{64})  (\S.*)$') {
            $name = $Matches[2]
            if ($Files -cnotcontains $name) { throw ('SHA256SUMS.txt lists ' + $name + ', which is not a release file') }
            $p = Join-Path $Here $name
            if (-not (Test-Path -LiteralPath $p)) { throw ('missing ' + $p) }
            if ((Get-Sha $p) -ne $Matches[1]) { throw ($name + ' does not match SHA256SUMS.txt') }
            $n++
        }
    }
    if ($n -ne 4) { throw ('SHA256SUMS.txt lists ' + $n + ' files, not 4') }
    foreach ($f in $Files) {
        # GitHub renames release files with other characters (the "++" of Notepad++)
        if ($f -cnotmatch '^[A-Za-z0-9][A-Za-z0-9._-]*$') { throw ('GitHub would rename ' + $f) }
    }
    if (-not (Test-Path -LiteralPath $Notes)) { throw ('missing ' + $Notes) }
    Say '  1/8 the release files match SHA256SUMS.txt, RELEASE-NOTES.md is here' 'Green'
}

# 3/8: the branch's files are the ones the release was built from
function Test-Branch([string]$Tip) {
    $want = @(Get-Content -LiteralPath (Join-Path $Series 'series.txt') | Where-Object { $_.Trim() -ne '' }).Count + 1
    $count = Get-ToolOutput 'git' @('-C', $Clone, 'rev-list', '--count', ($Base + '..' + $Branch))
    if ($count -ne [string]$want) { throw ('the branch has ' + $count + ' commits on ' + $Base + ', not ' + $want) }
    # upstream's files the series changed (refs/heads/: "npp-rt" alone is also the folder's name): exactly the files
    # the series' patches name, and each one = F:\npp-rt\src's file, byte for byte
    $diff = Get-ToolOutput 'git' @('-C', $Clone, '-c', 'core.quotepath=false', 'diff', '--name-only', $Base, ('refs/heads/' + $Branch), '--')
    if ($script:LastCode -ne 0 -or $diff -eq '') { throw ('git diff ' + $Base + ' ' + $Branch + ' failed') }
    $changed = @(($diff -split "`n") | Where-Object { $_ -ne '' -and -not $_.StartsWith('npp-rt/') -and $_ -ne 'README.md' -and $_ -ne 'README-NOTEPAD++.md' })
    $expect = New-Object 'System.Collections.Generic.HashSet[string]'
    foreach ($pf in Get-ChildItem -LiteralPath $Series -Filter '*.patch') {
        foreach ($m in [regex]::Matches([System.IO.File]::ReadAllText($pf.FullName), '(?m)^diff --git a/\S+ b/(\S+)')) { $null = $expect.Add($m.Groups[1].Value) }
    }
    if ($expect.Count -eq 0) { throw ('no patches in ' + $Series) }
    foreach ($p in $changed) { if (-not $expect.Contains($p)) { throw ('the branch changes ' + $p + ', which no series patch names') } }
    if ($changed.Count -ne $expect.Count) { throw ('the branch changes ' + $changed.Count + ' notepad++ files, the series names ' + $expect.Count) }
    foreach ($p in $changed) {
        $file = Join-Path $Src ($p.Replace('/', '\'))
        $blob = Get-ToolOutput 'git' @('-C', $Clone, 'rev-parse', ($Branch + ':' + $p))
        if (-not (Test-Path -LiteralPath $file)) { throw ('the branch has ' + $p + ', the source tree has not') }
        $here = Get-ToolOutput 'git' @('-C', $Src, 'hash-object', '--no-filters', $file)
        if ($blob -ne $here) { throw ('the branch''s ' + $p + ' is not the source tree''s') }
    }
    # the npp-rt folder: every file of the project folder (no Python caches), byte for byte
    $tree = @{}
    foreach ($l in ((Get-ToolOutput 'git' @('-C', $Clone, '-c', 'core.quotepath=false', 'ls-tree', '-r', $Branch, '--', 'npp-rt')) -split "`n")) {
        if ($l -match '^\d+ blob ([0-9a-f]{40})\t(.+)$') { $tree[$Matches[2]] = $Matches[1] }
    }
    $n = 0
    foreach ($f in Get-ChildItem -LiteralPath $Project -Recurse -File) {
        if ($f.FullName -match '\\__pycache__\\' -or $f.Extension -eq '.pyc') { continue }
        $rel = 'npp-rt/' + $f.FullName.Substring($Project.Length + 1).Replace('\', '/')
        if (-not $tree.ContainsKey($rel)) { throw ('the branch has no ' + $rel) }
        $here = Get-ToolOutput 'git' @('-C', $Src, 'hash-object', '--no-filters', $f.FullName)
        if ($tree[$rel] -ne $here) { throw ('the branch''s ' + $rel + ' is not the project folder''s') }
        $n++
    }
    if ($n -ne $tree.Count) { throw ('the branch''s npp-rt folder has ' + $tree.Count + ' files, the project folder ' + $n) }
    $null = Get-ToolOutput 'git' @('-C', $Clone, 'cat-file', '-e', ($Branch + ':README-NOTEPAD++.md'))
    if ($script:LastCode -ne 0) { throw 'the branch has no README-NOTEPAD++.md' }
    Say ('      ' + $count + ' commits on ' + $Base + '; ' + $changed.Count + ' notepad++ files = the source tree, ' + $n +
         ' npp-rt files = the project folder') 'Green'
}

Set-Location -LiteralPath $Here
Say ''
if ($DryRun) { Say 'Notepad++ RT release: DRY RUN (a copy of the clone, nothing changes on GitHub)' 'Yellow' } else { Say ('Notepad++ RT release ' + $Tag) 'White' }
try {
    # 1. the files here
    Test-ReleaseFiles

    # 2. gh and git
    foreach ($t in @('git', 'gh')) {
        if (-not (Get-Command $t -ErrorAction SilentlyContinue)) { throw ($t + ' is not on PATH') }
    }
    if (-not (Test-Path -LiteralPath $Sh)) { throw ('no Git Bash at ' + $Sh) }
    $login = Get-ToolOutput 'gh' @('api', 'user', '--jq', '.login')
    if ($script:LastCode -ne 0 -or $login -ne $Owner) { throw ('gh is not signed in as ' + $Owner + ' (it says "' + $login + '"): run gh auth login') }
    if ($DryRun) {
        $env:GIT_AUTHOR_NAME = 'npp-rt dry run'
        $env:GIT_AUTHOR_EMAIL = 'dryrun@localhost'
        $env:GIT_COMMITTER_NAME = 'npp-rt dry run'
        $env:GIT_COMMITTER_EMAIL = 'dryrun@localhost'
    } else {
        $gname = Get-ToolOutput 'git' @('-C', $Clone, 'config', 'user.name')
        $gmail = Get-ToolOutput 'git' @('-C', $Clone, 'config', 'user.email')
        if ($gname -eq '' -or $gmail -eq '') { throw 'git has no user.name / user.email for the commits: git config --global user.name ... / user.email ...' }
    }
    Say ('  2/8 gh is signed in as ' + $login) 'Green'
    if (-not $DryRun) {
        Write-Host ''
        Write-Host ('it makes the branch ' + $Branch + ' in ' + $Clone + ' (commits with your git name), pushes it to github.com/' + $Repo + ',') -ForegroundColor Yellow
        Write-Host ('moves the tag ' + $Tag + ' onto it, uploads the 4 files + SHA256SUMS.txt and makes ' + $Tag + ' the latest release (public).') -ForegroundColor Yellow
        $null = Read-Host 'press enter to start, or close this window to stop'
    }

    # 3. the branch
    if ($DryRun -and -not (Test-Path -LiteralPath $Clone)) {
        Invoke-Tool 'git' @('clone', '--quiet', 'D:\repo\npp-rt', $Clone)
        Invoke-Tool 'git' @('-C', $Clone, 'config', 'core.autocrlf', 'false')
    }
    if (-not (Test-Path -LiteralPath (Join-Path $Clone '.git'))) { throw ($Clone + ' is not a git clone') }
    $tip = Get-ToolOutput 'git' @('-C', $Clone, 'rev-parse', '-q', '--verify', ('refs/heads/' + $Branch))
    if ($script:LastCode -ne 0 -or $tip -eq '') {
        $status = Get-ToolOutput 'git' @('-C', $Clone, 'status', '--porcelain')
        if ($status -ne '') { throw ($Clone + ' has changes; make-fork needs a clean clone') }
        Push-Location -LiteralPath $Clone
        try {
            Invoke-Tool $Sh @(($Project + '\fork\make-fork.sh').Replace('\', '/'), $Series.Replace('\', '/'), $Project.Replace('\', '/'))
        } finally {
            Pop-Location
        }
        $tip = Get-ToolOutput 'git' @('-C', $Clone, 'rev-parse', '-q', '--verify', ('refs/heads/' + $Branch))
        if ($tip -eq '') { throw ('make-fork.sh made no branch ' + $Branch) }
        Say ('  3/8 branch ' + $Branch + ' made: ' + $tip) 'Green'
    } else {
        Say ('  3/8 the branch ' + $Branch + ' is there already: ' + $tip) 'Green'
    }
    Test-Branch $tip

    # 4. the push
    $have = Get-ToolOutput 'git' @('-C', $Clone, 'remote', 'get-url', 'fork')
    if ($script:LastCode -ne 0) {
        Invoke-Tool 'git' @('-C', $Clone, 'remote', 'add', 'fork', $Url)
    } elseif ($have -ne $Url) {
        throw ('the clone''s remote "fork" is ' + $have + ', not ' + $Url)
    }
    $onGitHub = Get-RemoteRef ('refs/heads/' + $Branch)
    if ($onGitHub -eq $tip) {
        Say '  4/8 GitHub has the branch already' 'Green'
    } elseif ($onGitHub -ne '') {
        throw ('GitHub''s ' + $Branch + ' is ' + $onGitHub + ', not this clone''s ' + $tip + '; not overwriting it')
    } else {
        Say '      (upstream''s history comes along: about 330 MB, a few minutes)'
        Invoke-Tool 'git' @('-C', $Clone, 'push', 'fork', ('refs/heads/' + $Branch + ':refs/heads/' + $Branch)) -GitHub
        if (-not $DryRun) {
            $onGitHub = Get-RemoteRef ('refs/heads/' + $Branch)
            if ($onGitHub -ne $tip) { throw ('after the push GitHub''s ' + $Branch + ' is "' + $onGitHub + '", not ' + $tip) }
            Say '  4/8 branch pushed' 'Green'
        }
    }

    # 5. the default branch
    $info = Get-Json @('repo', 'view', $Repo, '--json', 'defaultBranchRef,visibility')
    if ($null -eq $info) { throw ($Repo + ' is not there: run publish-plugins first') }
    if ($info.visibility -ne 'PUBLIC') { throw ($Repo + ' is ' + $info.visibility + ', not public') }
    if ($info.defaultBranchRef.name -eq $Branch) {
        Say ('  5/8 the default branch is ' + $Branch + ' already') 'Green'
    } else {
        Invoke-Tool 'gh' @('repo', 'edit', $Repo, '--default-branch', $Branch) -GitHub
        if (-not $DryRun) { Say ('  5/8 default branch: ' + $Branch) 'Green' }
    }

    # 6. the tag
    $tagRef = 'refs/tags/' + $Tag
    $tagged = Get-ToolOutput 'git' @('-C', $Clone, 'rev-parse', '-q', '--verify', ($tagRef + '^{commit}'))
    if ($script:LastCode -ne 0 -or $tagged -eq '') {
        Invoke-Tool 'git' @('-C', $Clone, 'tag', $Tag, $Branch)
    } elseif ($tagged -ne $tip) {
        throw ('the clone''s tag ' + $Tag + ' is on ' + $tagged + ', not on the branch (' + $tip + ')')
    }
    $remoteTag = Get-RemoteRef $tagRef
    if ($remoteTag -eq $tip) {
        Say ('  6/8 GitHub has the tag ' + $Tag + ' on the branch already') 'Green'
    } else {
        if ($remoteTag -ne '') {
            # only from gh's first commit (no parent, only README.md): the pre-release of the plugin zips made it there
            $c = Get-ToolOutput 'gh' @('api', ('repos/' + $Repo + '/commits/' + $remoteTag), '--jq', '[(.parents | length), (.files | length), .files[0].filename] | @tsv')
            if ($c -ne ("0`t1`tREADME.md")) { throw ('GitHub''s tag ' + $Tag + ' is on ' + $remoteTag + ', which is not gh''s README commit; not moving it') }
            Say ('      the tag is on gh''s README commit ' + $remoteTag.Substring(0, 10) + ': moving it to the branch')
        }
        Invoke-Tool 'git' @('-C', $Clone, 'push', 'fork', ('+' + $tagRef + ':' + $tagRef)) -GitHub
        if (-not $DryRun) {
            if ((Get-RemoteRef $tagRef) -ne $tip) { throw ('after the push GitHub''s tag ' + $Tag + ' is not on ' + $tip) }
            Say ('  6/8 tag ' + $Tag + ' on ' + $tip) 'Green'
        }
    }

    # 7. the files and the release
    $release = Get-Json @('api', ('repos/' + $Repo + '/releases/tags/' + $Tag))
    if ($null -eq $release) { throw ('GitHub has no release ' + $Tag + ': run publish-plugins first (Plugins Admin needs its zips)') }
    $assets = Get-Assets $release.id
    $todo = @()
    foreach ($f in $Files) {
        $p = Join-Path $Here $f
        if (-not (Test-Asset $assets $f (Get-Item -LiteralPath $p).Length (Get-Sha $p))) { $todo += $p }
    }
    if ($todo.Count -gt 0) {
        Invoke-Tool 'gh' (@('release', 'upload', $Tag, '--repo', $Repo, '--clobber') + $todo) -GitHub
    } else {
        Say '      the release has the 5 files already'
    }
    $isLatest = $false
    $latest = Get-Json @('api', ('repos/' + $Repo + '/releases/latest'))
    if ($null -ne $latest -and $latest.tag_name -eq $Tag) { $isLatest = $true }
    if ($release.prerelease -or $release.draft -or -not $isLatest -or $release.name -ne $Title) {
        Invoke-Tool 'gh' @('release', 'edit', $Tag, '--repo', $Repo, '--title', $Title, '--notes-file', $Notes, '--prerelease=false', '--draft=false', '--latest') -GitHub
    } else {
        Invoke-Tool 'gh' @('release', 'edit', $Tag, '--repo', $Repo, '--notes-file', $Notes) -GitHub
    }
    if ($DryRun) {
        Say ''
        Say 'DRY RUN DONE: the branch is right and gh is ready; nothing was changed on GitHub.' 'Green'
        Say ('(the dry-run copy of the clone stays in ' + $Clone + ')')
        exit 0
    }
    Say '  7/8 files uploaded, the release is the latest one' 'Green'

    # 8. what GitHub has now
    $release = Get-Json @('api', ('repos/' + $Repo + '/releases/tags/' + $Tag))
    if ($release.prerelease -or $release.draft) { throw ('the release ' + $Tag + ' is still a draft or a pre-release') }
    $assets = Get-Assets $release.id
    foreach ($f in $Files) {
        $p = Join-Path $Here $f
        $sha = Get-Sha $p
        if (-not (Test-Asset $assets $f (Get-Item -LiteralPath $p).Length $sha)) { throw ($f + ' on GitHub is not complete or not the same') }
        Say ('      ' + $f + '  sha256 ' + $sha + '  = GitHub') 'Green'
    }
    $plugins = @((Get-Content -LiteralPath $PluginList -Raw -Encoding UTF8 | ConvertFrom-Json).'npp-plugins')
    $missing = @($plugins | Where-Object { -not $assets.ContainsKey(([string]$_.repository).Substring(([string]$_.repository).LastIndexOf('/') + 1)) })
    if ($missing.Count -gt 0) { throw ($missing.Count.ToString() + ' plugin zips are not on the release (publish-plugins again)') }
    Say ('      all ' + $plugins.Count + ' plugin zips are still there') 'Green'
    $latest = Get-Json @('api', ('repos/' + $Repo + '/releases/latest'))
    if ($null -eq $latest -or $latest.tag_name -ne $Tag) { throw ('GitHub''s latest release is not ' + $Tag) }
    foreach ($cpu in @('arm32', 'x64')) {
        $s = @($latest.assets | Where-Object { $_.name -like ('*-RT-Setup-' + $Tag + '-' + $cpu + '.exe') -and $_.digest })
        if ($s.Count -ne 1) { throw ('the update check would not find the ' + $cpu + ' Setup in the latest release') }
    }
    Say ('      latest release = ' + $Tag + ', the update check finds both Setups') 'Green'
    if ((Get-RemoteRef ('refs/heads/' + $Branch)) -ne $tip -or (Get-RemoteRef $tagRef) -ne $tip) { throw 'GitHub''s branch or tag is not on the release commit' }
    Say ('  8/8 released: https://github.com/' + $Repo + '/releases/tag/' + $Tag) 'Green'
    Say ''
    Say 'ALL DONE.' 'Green'
    $main = Get-RemoteRef 'refs/heads/main'
    if ($main -ne '') {
        Say 'optional: the branch "main" only has gh''s README now. to remove it:'
        Say ('  gh api -X DELETE repos/' + $Repo + '/git/refs/heads/main')
    }
    exit 0
} catch {
    Say ''
    Say ('STOPPED: ' + $_.Exception.Message) 'Red'
    Say 'fix that and run this again: it skips the steps that are done.' 'Red'
    exit 1
}
