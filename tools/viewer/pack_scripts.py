"""The scripts a map pack's zip carries (manager.pack), so that whoever gets the pack installs it with a double-click
and takes it out again the same way, without the editor: Install.cmd and Uninstall.cmd, which run pack-tools\\pack.ps1
with Windows' own PowerShell (5.1 or later).

Install asks for the game folder (or takes it as its argument; it offers the Steam installs it finds) and refuses
while that game runs: a process whose image lies in the game's XEW\\Binaries\\Win32 and is XComEW.exe or a copy of
it under another name (the same size as the XComEW.exe there and the same first 64 KB; a launcher, the real one or
a stand-in, is no copy), the editor's own test of a running game (procs.py, KB-7); a game of another folder does not
stop it, and where the processes' images can't be read any XComEW does. Before either way, this pack as the editor
0.6.0 to 0.7.2 left it is taken out: by its state file (an earlier Install.cmd, either way, below), and a folder
CookedPCConsole\\<Folder> holding this pack's own card (pack.json's oldCard, copied by hand): its card, README and
map files are deleted and the script says so (left there, the game would have each map file twice); a folder of
that name with another pack's card is left and named. Then one of two ways (a third argument, packs or classic,
forces one):

- The game reads map pack folders (its XComMutator.u holds the class LWRPackEnumerator: Long War Rebalance 3.00.00
  beta 18 or later): the pack's folder is copied into CookedPCConsole\\LWRMapPacks (made if it is not there; each map
  holds its baked lighting inside it, so nothing goes beside the folder), and the drop-in exclusion lines added
  where a map asks for them (the pack's ini can't carry them: LWR undoes a pack folder's config once it has read its
  lines). No other file of the game is touched. It names a file of the same name elsewhere under CookedPCConsole.
  Uninstall deletes the folder whole (and LWRMapPacks, when the install made it and nothing else is in it) and takes
  those lines back. Finding the folders needs the game's exe as LWR's installer patches it, which the script can't
  tell: its closing lines say how to check, and what "Removing : <Folder>" in Launch.log means.
- Any other install (plain Enemy Within, Long War, LWR 2.x, an LWR 3 beta before 18, which reads cards and no
  folders: the script says so), the classic way: it keeps copies of DefaultMaps.ini and DefaultLZMutator.ini as they are, copies the pack's files, adds each
map's records after its base map's (and, for a map made to replace its original, comments out the base map's own
records it has records for, by their DisplayName in pack.json's switch, leaving the others in use (F-118): each map
says which way in pack.json, so one pack can hold both kinds), adds its landing zones where the install has Long War's file,
adds its drop-in exclusion lines (a project that leaves scripted drop-ins where placed) where the install has Long War's
DefaultRandomSpawns.ini and its drop-in section, and writes down what it did in
<game>\\XCOM Map Workshop\\packs\\<pack id>.json (the pack id is the pack's folder name, the same at every version,
so a newer version installed over an older one takes the older out first, whichever way that one went in). Uninstall
undoes exactly that: the lines it added go, the lines it
commented out come back, the files it copied are deleted if unchanged; it says whether DefaultMaps.ini is then byte
for byte as it was before the pack (it is, unless something else changed the file meanwhile, whose changes stay).
What it can't take out (lines changed since, a file changed since) stays noted in the state file for the next
Uninstall, and a map whose records stay in the game keeps its files (review finding 26): a record naming a map that
is not there could be drawn by the game. An install over an earlier one with such leftovers stops until they are put
right. A state file of the cards way (route "cards", from 0.6.0 to 0.7.2) is still taken out: its files by checksum,
its folder once empty.

The lines come from pack.json, worked out from the install the pack was made from (installs.rotation_plan): a map whose
base map has no record in the target install is left out, and so is one that already has a record of its name there.
The files are read and written as bytes (Latin-1, CRLF), as the editor's own install step does.
"""

CMD = r'''@echo off
rem {what} this map pack. Double-click it, or give the game folder: {name}.cmd "D:\Steam\steamapps\common\XCom-Enemy-Unknown"
rem Windows PowerShell builds its own module path: one inherited from PowerShell 7 hides its Get-FileHash.
setlocal
set "PSModulePath="
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0pack-tools\pack.ps1" {action} %*
set code=%errorlevel%
if "%~1"=="" pause
exit /b %code%
'''

INSTALL_CMD = CMD.format(what='Installs', name='Install', action='install').replace('\n', '\r\n')
UNINSTALL_CMD = CMD.format(what='Takes out', name='Uninstall', action='uninstall').replace('\n', '\r\n')

PS1 = r'''# Installs a map pack made with the XCOM Map Workshop into a game folder, or takes it out again.
#   pack.ps1 install [<game folder> [packs|classic]]      pack.ps1 uninstall [<game folder>]
# Run by Install.cmd and Uninstall.cmd beside the pack's README. What it does is in the README.
# An install whose game reads map pack folders (Long War Rebalance 3.00.00 beta 18 or later) gets the pack's folder
# copied into CookedPCConsole\LWRMapPacks; any other gets the maps' files and their lines in DefaultMaps.ini. The
# third argument forces one way.
param([Parameter(Position = 0)][string]$Action = 'install', [Parameter(Position = 1)][string]$Game = '',
      [Parameter(Position = 2)][string]$Route = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$latin = [Text.Encoding]::GetEncoding(28591)

function Fail([string]$message) { Write-Host "Stopped: $message" -ForegroundColor Red; exit 1 }
function Read-Lines([string]$path) {
    $text = $latin.GetString([IO.File]::ReadAllBytes($path))
    if (([regex]::Matches($text, "`n")).Count -ne ([regex]::Matches($text, "`r`n")).Count) { Fail "$path has mixed line endings; it is left alone." }
    $list = New-Object 'System.Collections.Generic.List[string]'
    $list.AddRange([string[]]($text -split "`r`n"))
    return ,$list
}
# A config is written whole beside itself, read back, then put in its place (File.Replace keeps its attributes), so a
# write cut short (a full disk, the machine turned off) leaves the file as it was, never half of the new one; a file
# something holds open is tried again a few times.
function Write-Lines([string]$path, $lines) {
    $bytes = $latin.GetBytes([string]::Join("`r`n", [string[]]$lines))
    $temp = "$path.pack-new"
    try {
        [IO.File]::WriteAllBytes($temp, $bytes)
        if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($temp)) -ne [Convert]::ToBase64String($bytes)) { throw 'it did not read back as written' }
    } catch {
        Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
        Fail "$path could not be written ($_); it is left as it was."
    }
    for ($try = 1; ; $try++) {
        try {
            if (Test-Path -LiteralPath $path) { [IO.File]::Replace($temp, $path, [NullString]::Value) } else { [IO.File]::Move($temp, $path) }
            return
        } catch {
            if ($try -ge 5) {
                Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
                $why = if ($_.Exception.InnerException) { $_.Exception.InnerException.Message } else { $_.Exception.Message }
                Fail "$path could not be replaced ($why); it is left as it was."
            }
            Start-Sleep -Milliseconds 400
        }
    }
}
function Sha([string]$path) { (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLower() }
function Test-Game([string]$folder) {
    return $folder -and (Test-Path -LiteralPath (Join-Path $folder 'XEW\XComGame\Config\DefaultMaps.ini')) -and
        (Test-Path -LiteralPath (Join-Path $folder 'XEW\XComGame\CookedPCConsole'))
}
function Find-Games {
    $found = @()
    try {
        $steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath
        $libraries = @($steam)
        $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            foreach ($m in [regex]::Matches((Get-Content -Raw -LiteralPath $vdf), '"path"\s+"([^"]+)"')) { $libraries += $m.Groups[1].Value.Replace('\\', '\') }
        }
        foreach ($library in $libraries) {
            $folder = Join-Path $library 'steamapps\common\XCom-Enemy-Unknown'
            if ((Test-Game $folder) -and ($found -notcontains $folder)) { $found += $folder }
        }
    } catch { }
    return $found
}
# The first 64 KB of a file, as text to compare.
function Read-Head([string]$path) {
    $stream = [IO.File]::Open($path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]'ReadWrite, Delete')
    try { $buffer = New-Object byte[] 65536; $count = $stream.Read($buffer, 0, 65536); return [Convert]::ToBase64String($buffer, 0, $count) }
    finally { $stream.Close() }
}
# Whether the game of this folder runs: a process whose image lies in its XEW\Binaries\Win32 and is XComEW.exe, or a
# copy of it under another name (the same size as the XComEW.exe there and the same first 64 KB; a launcher is no
# copy). A game of another folder does not count; where the images can't be read, any XComEW does.
function Test-Running([string]$game) {
    $bin = [IO.Path]::GetFullPath((Join-Path $game 'XEW\Binaries\Win32')).TrimEnd('\')
    $exe = Join-Path $bin 'XComEW.exe'
    $size = -1; $head = $null
    try { if (Test-Path -LiteralPath $exe) { $size = (Get-Item -LiteralPath $exe).Length; $head = Read-Head $exe } } catch { }
    try { $all = @(Get-CimInstance Win32_Process -ErrorAction Stop) }
    catch { return [bool](Get-Process -Name XComEW -ErrorAction SilentlyContinue) }
    foreach ($process in $all) {
        $path = $process.ExecutablePath
        if (-not $path) { if ($process.Name -ieq 'XComEW.exe') { return $true }; continue }
        try { $path = [IO.Path]::GetFullPath($path) } catch { continue }
        if ([IO.Path]::GetDirectoryName($path).TrimEnd('\') -ine $bin) { continue }
        if ([IO.Path]::GetFileName($path) -ieq 'XComEW.exe') { return $true }
        if ($size -lt 0) { continue }
        try { if ((Get-Item -LiteralPath $path).Length -eq $size -and (Read-Head $path) -eq $head) { return $true } } catch { }
    }
    return $false
}
# EW writes some map names without quotes.
function Get-MapNamePattern([string]$name) {
    $escaped = [regex]::Escape($name)
    return '(?<!\w)Name\s*=\s*(?:"' + $escaped + '"|' + $escaped + '(?=\s*[,)]))'
}

# Where a run of lines starts in a list, or -1.
function Find-Run($lines, [string[]]$run) {
    if ($run.Count -eq 0) { return -1 }
    for ($i = 0; $i -le $lines.Count - $run.Count; $i++) {
        $same = $true
        for ($k = 0; $k -lt $run.Count; $k++) { if ($lines[$i + $k] -cne $run[$k]) { $same = $false; break } }
        if ($same) { return $i }
    }
    return -1
}

if (-not (Test-Path -LiteralPath (Join-Path $root 'pack.json'))) { Fail "pack.json is not beside the scripts: unzip the whole pack first." }
$pack = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $root 'pack.json') | ConvertFrom-Json
Write-Host "$($pack.name): $(@($pack.maps).Count) map(s), made with the XCOM Map Workshop $($pack.editorVersion)"

if (-not $Game) {
    $found = @(Find-Games)
    if ($found.Count) { Write-Host "Found: $($found -join '; ')" }
    $prompt = 'The game folder (the one with the XEW folder in it)'
    if ($found.Count) { $prompt += " [Enter for $($found[0])]" }
    $Game = (Read-Host $prompt).Trim().Trim('"')
    if (-not $Game -and $found.Count) { $Game = $found[0] }
}
if (-not (Test-Game $Game)) { Fail "'$Game' is not an XCOM game folder: it has no XEW\XComGame\Config\DefaultMaps.ini." }
$Game = (Resolve-Path -LiteralPath $Game).Path
if (Test-Running $Game) { Fail 'XCOM is running. Close it and run this again.' }

$mapsPath = Join-Path $Game 'XEW\XComGame\Config\DefaultMaps.ini'
$lzPath = Join-Path $Game 'XEW\XComGame\Config\DefaultLZMutator.ini'
$rsPath = Join-Path $Game 'XEW\XComGame\Config\DefaultRandomSpawns.ini'
$dropInSection = '[XComLZMutator.XComSpawnAlienMutator]'
$cooked = Join-Path $Game 'XEW\XComGame\CookedPCConsole'
$stateFolder = Join-Path $Game 'XCOM Map Workshop\packs'
$statePath = Join-Path $stateFolder "$($pack.id).json"
$backup = Join-Path $stateFolder "$($pack.id)-before"
$packFolder = $pack.folder
$sourceRoot = Join-Path $root 'CookedPCConsole'
$packsRoot = Join-Path $cooked 'LWRMapPacks'
$sourceFolder = Join-Path (Join-Path $sourceRoot 'LWRMapPacks') $packFolder

# Where a file of the pack lies in the unzipped pack: in the pack's folder.
function Source-Of([string]$name) { return Join-Path $sourceFolder $name }
# Whether the game's script has a class: LWRPackEnumerator, which reads map pack folders (Long War Rebalance 3.00.00
# beta 18 or later), or LWRMapPackCard, which read cards (betas 15 to 17).
function Test-Script([string]$class) {
    $script = Join-Path $cooked 'XComMutator.u'
    if (-not (Test-Path -LiteralPath $script)) { return $false }
    return $latin.GetString([IO.File]::ReadAllBytes($script)).Contains($class)
}
# This pack as the editor 0.6.0 to 0.7.2 left it when it was copied by hand: a folder CookedPCConsole\<Folder> with
# this pack's card (pack.json's oldCard). Its card, README and map files are deleted (left there, the game would have
# each map file twice), the folder too once empty. A folder of that name with another pack's card is left. Returns
# what to say.
function Remove-OldPlace {
    $old = Join-Path $cooked $packFolder
    if (-not $pack.oldCard -or $packFolder -ieq 'LWRMapPacks' -or -not (Test-Path -LiteralPath $old -PathType Container)) { return @() }
    $cards = @(Get-ChildItem -LiteralPath $old -File | Where-Object { $_.Name -match '^LWRMapPack_\d{4}\.upk$' })
    if (-not @($cards | Where-Object { $_.Name -ieq $pack.oldCard }).Count) {
        if ($cards.Count) { return @("CookedPCConsole\$packFolder holds another pack's card ($($cards[0].Name)): it is left as it is") }
        return @()
    }
    $gone = @(Get-ChildItem -LiteralPath $old -File | Where-Object { $_.Extension -ieq '.upk' -or $_.Name -ieq 'README.txt' })
    foreach ($file in $gone) { Remove-Item -LiteralPath $file.FullName }
    if (-not @(Get-ChildItem -LiteralPath $old -Force).Count) { Remove-Item -LiteralPath $old }
    return @("this pack's copy in CookedPCConsole\$packFolder (with its card $($pack.oldCard), which LWR 3.00.00 beta 18 no longer reads) was taken out: $($gone.Count) file(s)")
}
# A map's drop-in exclusion lines put into the lines of DefaultRandomSpawns.ini: after the last ExcludeMaps line of
# the drop-in section (live or commented), else at the section's end. Returns the lines added, or $null where a live
# line for the map is there already or the file has no such section.
function Add-Exclusion($rs, $map) {
    $start = -1; $end = $rs.Count; $last = -1; $there = $false
    for ($i = 0; $i -lt $rs.Count; $i++) {
        $t = $rs[$i].Trim()
        if ($t.StartsWith('[')) { if ($start -ge 0 -and $end -eq $rs.Count -and $i -gt $start) { $end = $i }; if ($t -eq $dropInSection -and $start -lt 0) { $start = $i }; continue }
        if ($start -lt 0 -or $i -ge $end) { continue }
        if ($t -match '^;*\s*[+.!]?ExcludeMaps\s*=') { $last = $i }
        if ($t -match ('^[+.!]?ExcludeMaps\s*=\s*"?' + [regex]::Escape($map.variant) + '"?\s*$')) { $there = $true }
    }
    if ($start -lt 0 -or $there) { return $null }
    $at = $last + 1
    if ($last -lt 0) { $at = $end; while ($at - 1 -gt $start -and $rs[$at - 1].Trim() -eq '') { $at-- } }
    $lines = [string[]]@($map.dropInExclusion)
    $rs.InsertRange($at, $lines)
    return ,$lines
}
function Remove-Exclusions($state, [ref]$left, [ref]$kept) {
    if (-not (@($state.exclusions).Count -and (Test-Path -LiteralPath $rsPath))) { return }
    $rs = Read-Lines $rsPath
    foreach ($block in @($state.exclusions)) {
        $run = [string[]]@($block.lines)
        $at = Find-Run $rs $run
        if ($at -lt 0) { $left.Value += "the drop-in exclusion of $($block.variant) has changed: take it out by hand"; $kept.Value += $block; continue }
        $rs.RemoveRange($at, $run.Count)
    }
    Write-Lines $rsPath $rs
}
# What could not be taken out stays noted in the pack's state file, for Uninstall.cmd to take out once it is put right.
function Save-Left($state, $keep) {
    foreach ($key in @($keep.Keys)) { $state | Add-Member -NotePropertyName $key -NotePropertyValue @($keep[$key]) -Force }
    ConvertTo-Json $state -Depth 6 | Set-Content -Encoding UTF8 -LiteralPath $statePath
    Write-Host "What is left stays noted in $statePath`: run Uninstall.cmd again once it is put right." -ForegroundColor Yellow
}

function Uninstall-Pack {
    if (-not (Test-Path -LiteralPath $statePath)) { return $false }
    $state = Get-Content -Raw -Encoding UTF8 -LiteralPath $statePath | ConvertFrom-Json
    $left = @()
    if ($state.route -eq 'packs') {
        # the pack's folder in LWRMapPacks, deleted whole (installing is copying it, taking it out deleting it), and
        # LWRMapPacks too when the install made it and nothing else is in it
        $keep = @{ exclusions = @() }
        $there = Join-Path $cooked $state.folder
        $gone = 0
        if ($state.folder -match '^LWRMapPacks\\[A-Za-z][A-Za-z0-9_]*$' -and (Test-Path -LiteralPath $there -PathType Container)) {
            $gone = @(Get-ChildItem -LiteralPath $there -Recurse -File -Force).Count
            Remove-Item -LiteralPath $there -Recurse -Force
        }
        if ($state.madeRoot -and (Test-Path -LiteralPath $packsRoot) -and -not @(Get-ChildItem -LiteralPath $packsRoot -Force).Count) { Remove-Item -LiteralPath $packsRoot }
        $kept = @()
        Remove-Exclusions $state ([ref]$left) ([ref]$kept)
        $keep.exclusions = $kept
        Write-Host "Taken out: the pack's folder $($state.folder), $gone file(s)."
        foreach ($note in $left) { Write-Host "  Left: $note" -ForegroundColor Yellow }
        if (@($keep.exclusions).Count) { Save-Left $state $keep; return $true }
        Remove-Item -LiteralPath $statePath
        if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Recurse }
        return $true
    }
    if ($state.route -eq 'cards') {
        # a pack installed the cards way (the editor 0.6.0 to 0.7.2, on LWR 3.00.00 betas 15 to 17): the files it
        # copied, each deleted if unchanged; the folder goes once empty
        $keep = @{ files = @(); exclusions = @() }
        $gone = 0
        foreach ($file in @($state.files)) {
            $path = Join-Path $cooked $file.name
            if (-not (Test-Path -LiteralPath $path)) { continue }
            if ((Sha $path) -ne $file.sha256) { $left += "$($file.name) has changed since: it stays"; $keep.files += $file; continue }
            Remove-Item -LiteralPath $path
            $gone++
        }
        $there = Join-Path $cooked $state.folder
        if ((Test-Path -LiteralPath $there) -and -not @(Get-ChildItem -LiteralPath $there -Force).Count) { Remove-Item -LiteralPath $there }
        $kept = @()
        Remove-Exclusions $state ([ref]$left) ([ref]$kept)
        $keep.exclusions = $kept
        Write-Host "Taken out: the pack's folder $($state.folder), $gone file(s)."
        foreach ($note in $left) { Write-Host "  Left: $note" -ForegroundColor Yellow }
        if (@($keep.files).Count -or @($keep.exclusions).Count) { Save-Left $state $keep; return $true }
        Remove-Item -LiteralPath $statePath
        if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Recurse }
        return $true
    }
    $maps = Read-Lines $mapsPath
    $keep = @{ added = @(); commented = @(); zones = @(); exclusions = @(); files = @() }
    $taken = 0; $back = 0; $held = @()
    foreach ($block in @($state.added)) {
        $run = [string[]]@($block.lines)
        $at = Find-Run $maps $run
        if ($at -ge 0) { $maps.RemoveRange($at, $run.Count); $taken++; continue }
        # not there as written: still in the game while a record of its name is, and then its files stay too (a record
        # naming a map that is not there could be drawn); with none, taken out by hand already
        $named = '^\s*Maps=\(.*' + (Get-MapNamePattern $block.variant)
        if (-not @($maps | Where-Object { $_ -match $named }).Count) { continue }
        $left += "the records of $($block.variant) have changed: take them out by hand"
        $keep.added += $block
        if ($block.PSObject.Properties.Name -contains 'files') { $held += @($block.files) }
        else { $held += @($state.files | ForEach-Object { $_.name }) }    # a state from before: which are its, nothing says
    }
    foreach ($line in @($state.commented)) {
        $at = $maps.IndexOf(';' + $line)
        if ($at -lt 0) { $left += 'a record this pack commented out has changed since: check it by hand'; $keep.commented += $line; continue }
        $maps[$at] = $line
        $back++
    }
    Write-Lines $mapsPath $maps
    if (@($state.zones).Count -and (Test-Path -LiteralPath $lzPath)) {
        $lz = Read-Lines $lzPath
        foreach ($block in @($state.zones)) {
            $run = [string[]]@($block.lines)
            $at = Find-Run $lz $run
            if ($at -lt 0) { $left += "the landing zones of $($block.variant) have changed: take them out by hand"; $keep.zones += $block; continue }
            $lz.RemoveRange($at, $run.Count)
        }
        Write-Lines $lzPath $lz
    }
    $kept = @()
    Remove-Exclusions $state ([ref]$left) ([ref]$kept)
    $keep.exclusions = $kept
    $gone = 0
    foreach ($file in @($state.files)) {
        $path = Join-Path $cooked $file.name
        if (-not (Test-Path -LiteralPath $path)) { continue }
        if ($held -contains $file.name) { $left += "$($file.name) stays: records that play it are still in DefaultMaps.ini"; $keep.files += $file; continue }
        if ((Sha $path) -ne $file.sha256) { $left += "$($file.name) has changed since: it stays"; $keep.files += $file; continue }
        Remove-Item -LiteralPath $path
        $gone++
    }
    Write-Host "Taken out: the records of $taken map(s), $back record(s) of the game's own back in use, $gone file(s)."
    foreach ($note in $left) { Write-Host "  Left: $note" -ForegroundColor Yellow }
    if (@($keep.Values | ForEach-Object { @($_) }).Count) { Save-Left $state $keep }
    else { Remove-Item -LiteralPath $statePath }
    $before = Join-Path $backup 'DefaultMaps.ini'
    if (Test-Path -LiteralPath $before) {
        if ((Sha $before) -eq (Sha $mapsPath)) {
            Write-Host 'DefaultMaps.ini is exactly as it was before the pack.'
            Remove-Item -LiteralPath $backup -Recurse
        } else {
            Write-Host "DefaultMaps.ini has other changes made since the pack was installed; they are kept. The file from before the pack is in $backup" -ForegroundColor Yellow
        }
    }
    return $true
}

if ($Action -eq 'uninstall') {
    if (-not (Uninstall-Pack)) { Write-Host "This pack is not installed in $Game (nothing to take out)." }
    exit 0
}
if ($Action -ne 'install') { Fail "Unknown action '$Action': install or uninstall." }

# ---- install
if ($pack.game -eq 'Enemy Within' -and @($pack.maps | Where-Object { $_.pairedSources }).Count -and
    (Test-Path -LiteralPath (Join-Path $Game 'XEW\XComGame\Config\DefaultLZMutator.ini') -PathType Leaf)) {
    Fail 'This pack uses the original Enemy Within Council records. Rebuild it for this game. Nothing was changed.'
}
if ($pack.requiresLwr -and -not (Test-Path -LiteralPath (Join-Path $Game 'XEW\XComGame\Config\DefaultLWRebalance.ini') -PathType Leaf)) {
    Fail 'This pack requires Long War Rebalance. Nothing was changed.'
}
if (Test-Path -LiteralPath $statePath) {
    Write-Host 'This pack is installed already: taking the earlier install out first.'
    [void](Uninstall-Pack)
    if (Test-Path -LiteralPath $statePath) { Fail 'Part of the earlier install could not be taken out (above), and it stays noted: put it right and run Install.cmd again.' }
}
$usePacks = Test-Script 'LWRPackEnumerator'
if ($Route -eq 'classic') { $usePacks = $false } elseif ($Route -eq 'packs') { $usePacks = $true } elseif ($Route) { Fail "Unknown way '$Route': packs or classic." }
if (-not $pack.ini) { Fail 'pack.json has no map pack ini: this pack was made by an older XCOM Map Workshop. Ask its maker for a new export.' }
$names = @($pack.files.PSObject.Properties | ForEach-Object { $_.Name })
foreach ($name in $names) {
    $from = Source-Of $name
    if (-not (Test-Path -LiteralPath $from)) { Fail "$name is missing from the pack: unzip the whole pack first." }
    if ((Sha $from) -ne $pack.files.$name) { Fail "$name in the pack is damaged (its checksum differs)." }
    # in CookedPCConsole itself go every file the classic way
    if ($usePacks) { continue }
    $to = Join-Path $cooked $name
    if ((Test-Path -LiteralPath $to) -and (Sha $to) -ne $pack.files.$name) {
        Fail "The game already has another $name. Nothing was changed; take that file's owner out first."
    }
}
$oldNotes = @(Remove-OldPlace)
if ($usePacks) {
    # ---- an install that reads map pack folders: the folder copied into LWRMapPacks, nothing else
    $iniPath = Join-Path $sourceFolder $pack.ini.file
    if (-not (Test-Path -LiteralPath $iniPath)) { Fail "$($pack.ini.file) is missing from the pack: unzip the whole pack first." }
    $target = Join-Path $packsRoot $packFolder
    $madeRoot = -not (Test-Path -LiteralPath $packsRoot)
    $notes = @()
    # a file of the same name elsewhere: the game finds one of the two
    $mine = @(Get-ChildItem -LiteralPath $sourceFolder -File | ForEach-Object { $_.Name })
    $lower = @($mine | ForEach-Object { $_.ToLower() })
    foreach ($other in @(Get-ChildItem -LiteralPath $cooked -Recurse -File | Where-Object { $_.Extension -eq '.upk' -and $lower -contains $_.Name.ToLower() -and $_.DirectoryName -ne $target })) {
        $where = $other.DirectoryName.Substring($cooked.Length).TrimStart('\')
        if (-not $where) { $where = 'CookedPCConsole itself' }
        $notes += "$($other.Name) is also in $where`: the game uses only one of the two files"
    }
    $rs = $null
    if (Test-Path -LiteralPath $rsPath) { $rs = Read-Lines $rsPath }
    $exclusions = @()
    if ($null -ne $rs) {
        foreach ($map in @($pack.maps)) {
            if (-not $map.dropInExclusion) { continue }
            $lines = Add-Exclusion $rs $map
            if ($null -ne $lines) { $exclusions += @{ variant = $map.variant; lines = $lines } }
        }
    }
    New-Item -ItemType Directory -Force -Path $stateFolder | Out-Null
    if ($exclusions.Count) {
        New-Item -ItemType Directory -Force -Path $backup | Out-Null
        Copy-Item -LiteralPath $rsPath -Destination (Join-Path $backup 'DefaultRandomSpawns.ini') -Force
    }
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    $copied = @()
    foreach ($name in $mine) {
        $to = Join-Path $target $name
        Copy-Item -LiteralPath (Join-Path $sourceFolder $name) -Destination $to -Force
        $copied += @{ name = "LWRMapPacks\$packFolder\$name"; sha256 = (Sha $to) }
    }
    $state = @{ pack = $pack.id; name = $pack.name; mode = $pack.mode; route = 'packs'; folder = "LWRMapPacks\$packFolder";
                madeRoot = $madeRoot; installedAt = (Get-Date).ToString('s'); exclusions = $exclusions; files = $copied }
    ConvertTo-Json $state -Depth 6 | Set-Content -Encoding UTF8 -LiteralPath $statePath
    if ($exclusions.Count) { Write-Lines $rsPath $rs }
    foreach ($note in $oldNotes) { Write-Host "  $note" }
    Write-Host "Installed $(@($pack.maps).Count) map(s) in $Game as the map pack folder LWRMapPacks\$packFolder." -ForegroundColor Green
    foreach ($map in @($pack.maps)) {
        $how = 'beside it in the rotation'
        if ($map.mode -eq 'replace' -or (-not $map.mode -and $pack.mode -eq 'replace')) { $how = 'in its place' }
        Write-Host "  $($map.variant): $($map.name), a variant of $($map.base), $how"
    }
    if ($exclusions.Count) { Write-Host "$($exclusions.Count) drop-in exclusion(s) were added to DefaultRandomSpawns.ini (the pack's ini can't carry them)." }
    foreach ($note in $notes) { Write-Host "  Note: $note" -ForegroundColor Yellow }
    $changed = 'No file of the game was changed.'
    if ($exclusions.Count) { $changed = 'No other file of the game was changed.' }
    Write-Host "$changed Uninstall.cmd takes the pack out again (or delete the folder LWRMapPacks\$packFolder)."
    Write-Host "To check it: in the game's console, Mutate LWRMapTest Packs lists the pack. If it is not listed and the game's"
    Write-Host "Launch.log says 'Removing : $packFolder', the game's exe is not the one LWR's installer patches (Steam may"
    Write-Host "have put the original back): run LWR's installer again."
    exit 0
}
if (Test-Script 'LWRMapPackCard') {
    Write-Host 'This Long War Rebalance reads map packs from cards and no pack folders (a beta before 3.00.00 beta 18): the pack goes in the classic way. LWR 3.00.00 beta 18 or later reads its folder.' -ForegroundColor Yellow
}
$maps = Read-Lines $mapsPath
$lz = $null
if (Test-Path -LiteralPath $lzPath) { $lz = Read-Lines $lzPath }
$hasLz = $null -ne $lz
$rs = $null
if (Test-Path -LiteralPath $rsPath) { $rs = Read-Lines $rsPath }
$hasRs = $null -ne $rs
$added = @(); $commented = @(); $zones = @(); $exclusions = @(); $skipped = @(); $done = @()
foreach ($map in @($pack.maps)) {
    $base = Get-MapNamePattern $map.base
    # a record's field as the game reads it: blanks may stand around its '=' (a record written by hand: KB-11)
    $live = '^\s*Maps=\(.*' + $base
    $any = '^\s*;*\s*Maps=\(.*' + $base
    $mine = '^\s*Maps=\(.*' + (Get-MapNamePattern $map.variant)
    $last = -1; $has = $false
    for ($i = 0; $i -lt $maps.Count; $i++) {
        if ($maps[$i] -match $any) { $last = $i }
        if ($maps[$i] -match $mine) { $has = $true }
    }
    if ($has) { $skipped += "$($map.variant): the game already has a record of that name"; continue }
    if ($last -lt 0 -and $map.imported) {
        # a map made on an imported map, which no game has a record of: after the last map record
        for ($i = 0; $i -lt $maps.Count; $i++) { if ($maps[$i] -match '^\s*;*\s*Maps=\(') { $last = $i } }
    }
    if ($last -lt 0) { $skipped += "$($map.variant): this game has no record for its base map, $($map.base)"; continue }
    $records = [string[]]@($map.records)
    $maps.InsertRange($last + 1, $records)
    # with its files, which stay while its records do (Uninstall-Pack)
    $added += @{ variant = $map.variant; lines = $records; files = [string[]]@($map.files) }
    # each map says whether it replaces its base map (a pack from before that says it once, for all)
    $way = $map.mode
    if (-not $way) { $way = $pack.mode }
    if ($way -eq 'replace') {
        # the base map's records the map has records for, by their DisplayName (switch); the others stay in use. A
        # pack from before switch comments out every one.
        $only = $null
        if ($map.PSObject.Properties.Name -contains 'switch') { $only = [string[]]@($map.switch) }
        if ($null -ne $only -and $map.PSObject.Properties.Name -contains 'pairedSources') {
            foreach ($other in $map.pairedSources) {
                $live += '|^\s*Maps=\(.*' + (Get-MapNamePattern $other)
            }
        }
        for ($i = 0; $i -lt $maps.Count; $i++) {
            if ($maps[$i] -notmatch $live) { continue }
            if ($null -ne $only) {
                $display = ''
                if ($maps[$i] -match '(?<![A-Za-z])DisplayName\s*=\s*"([^"]*)"') { $display = $Matches[1] }
                if ($only -cnotcontains $display) { continue }
            }
            $commented += $maps[$i]; $maps[$i] = ';' + $maps[$i]
        }
    }
    if ($hasLz -and $map.landingZones) {
        $tag = 'MapName="' + $map.base + '"'; $own = 'MapName="' + $map.variant + '"'
        $at = -1; $there = $false
        for ($i = 0; $i -lt $lz.Count; $i++) {
            if ($lz[$i].Contains($own)) { $there = $true }
            if ($lz[$i].Contains($tag) -and -not $lz[$i].TrimStart().StartsWith(';')) { $at = $i }
        }
        if (-not $there -and ($at -ge 0 -or $map.ownZones -or $map.imported)) {
            $lines = [string[]]@($map.landingZones)
            # the project's own zones on a map with none of its own go at the end
            if ($at -lt 0) { $at = $lz.Count - 1; while ($at -ge 0 -and $lz[$at] -eq '') { $at-- } }
            $lz.InsertRange($at + 1, $lines)
            $zones += @{ variant = $map.variant; lines = $lines }
        }
    }
    if ($hasRs -and $map.dropInExclusion) {
        $lines = Add-Exclusion $rs $map
        if ($null -ne $lines) { $exclusions += @{ variant = $map.variant; lines = $lines } }
    }
    $done += $map
}
if (-not $done.Count) {
    foreach ($note in $skipped) { Write-Host "  Left out: $note" -ForegroundColor Yellow }
    Fail 'None of the pack''s maps can go into this game. Nothing was changed.'
}
# the files as they are now, then the changes
New-Item -ItemType Directory -Force -Path $backup | Out-Null
Copy-Item -LiteralPath $mapsPath -Destination (Join-Path $backup 'DefaultMaps.ini') -Force
if ($hasLz) { Copy-Item -LiteralPath $lzPath -Destination (Join-Path $backup 'DefaultLZMutator.ini') -Force }
if ($hasRs) { Copy-Item -LiteralPath $rsPath -Destination (Join-Path $backup 'DefaultRandomSpawns.ini') -Force }
$copied = @()
$wanted = @($done | ForEach-Object { @($_.files) })
foreach ($name in $names) {
    if ($wanted -notcontains $name) { continue }
    $to = Join-Path $cooked $name
    if (Test-Path -LiteralPath $to) { continue }        # there already, the same file: it is not this pack's to delete
    Copy-Item -LiteralPath (Source-Of $name) -Destination $to
    $copied += @{ name = $name; sha256 = $pack.files.$name }
}
$state = @{ pack = $pack.id; name = $pack.name; mode = $pack.mode; route = 'classic'; installedAt = (Get-Date).ToString('s'); added = $added;
            commented = $commented; zones = $zones; exclusions = $exclusions; files = $copied }
New-Item -ItemType Directory -Force -Path $stateFolder | Out-Null
ConvertTo-Json $state -Depth 6 | Set-Content -Encoding UTF8 -LiteralPath $statePath
Write-Lines $mapsPath $maps
if ($zones.Count) { Write-Lines $lzPath $lz }
if ($exclusions.Count) { Write-Lines $rsPath $rs }

foreach ($note in $oldNotes) { Write-Host "  $note" }
Write-Host "Installed $($done.Count) map(s) in $Game." -ForegroundColor Green
foreach ($map in $done) {
    $how = 'beside it in the rotation'
    if ($map.mode -eq 'replace' -or (-not $map.mode -and $pack.mode -eq 'replace')) { $how = 'in its place' }
    Write-Host "  $($map.variant): $($map.name), a variant of $($map.base), $how"
}
if ($commented.Count) { Write-Host "$($commented.Count) record(s) of the game's own were commented out for the maps that replace theirs." }
foreach ($note in $skipped) { Write-Host "  Left out: $note" -ForegroundColor Yellow }
Write-Host "DefaultMaps.ini as it was is kept in $backup"
Write-Host 'Start a new mission to see them: a tactical save from before does not use the new maps. Uninstall.cmd takes them out again.'
exit 0
'''.replace('\n', '\r\n')
