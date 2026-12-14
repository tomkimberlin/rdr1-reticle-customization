param(
    [string]$Editor, [string]$InputFile, [string]$OutDir,
    [ValidateSet('flash','strings')][string]$Kind,
    [string]$Replacements, [string]$Destination, [switch]$TargetsOnly
)
$ErrorActionPreference = 'Stop'
if ([IntPtr]::Size -ne 4) {throw 'Use 32-bit Windows PowerShell'}
if (Test-Path -LiteralPath $OutDir) {throw 'Output exists'}
Set-Location -LiteralPath $Editor
[Environment]::CurrentDirectory = $Editor
if ((Get-FileHash -LiteralPath .\MagicRDR.exe).Hash -ine 'bf222b3f0ba3a10cef4e44385cb55973b3e618c9b823b1fa9721f87809df39c5') {throw 'Unsupported editor'}
foreach ($dll in 'PikIO','System.Buffers','System.Runtime.CompilerServices.Unsafe','System.Memory','ICSharpCode.SharpZipLib','Zstandard.Net') {
    [void][Reflection.Assembly]::LoadFrom((Join-Path $Editor "Assemblies\$dll.dll"))
}
[void][Reflection.Assembly]::LoadFrom((Join-Path $Editor 'MagicRDR.exe'))
[AppGlobals]::SetPlatform([AppGlobals+PlatformEnum]::Switch)
$names = [IO.File]::OpenRead((Join-Path $Editor 'Settings\ImportedFileNames.txt'))
try {[Magic_RDR.RPF.RPF6FileNameHandler]::LoadNames($names)} finally {$names.Dispose()}
[Magic_RDR.MainForm]::CommandLine = $true
$wanted = if ($Kind -eq 'flash') {
    'list.wsf','list_z.wsf','mp_hud.wsf','mp_hud_z.wsf' | ForEach-Object {"root/flash/efigs/$_"}
} else {
    'global-en.wst','interface-en.wst','global_win32.strtbl','interface_win32.strtbl' | ForEach-Object {"root/strings/$_"}
}
$incoming = [IO.File]::OpenRead($InputFile)
try {
    $rpf = [Magic_RDR.RPF6]::new($incoming)
    [void][IO.Directory]::CreateDirectory($OutDir)
    $files = 0
    $entries = 0
    $matchesFound = @{}
    $inventory = foreach ($s in $rpf.TOC.SuperEntries) {
        $entries++
        $p = $s.GetPath([char]'/')
        $e = $s.Entry
        if ($s.IsDir) {
            if ($TargetsOnly) {continue}
            [pscustomobject]@{path=$p; id=$e.NameOffset; count=$e.ContentEntryCount; flags=$e.Flags}
            continue
        }
        $files++
        # Setup checks the complete source and result hashes. Only manual audits
        # need the per-member inventory for resources outside the edited set.
        if ($TargetsOnly -and $p -cnotin $wanted) {continue}
        $m = [IO.MemoryStream]::new()
        try {
            $rpf.TOC.ExtractFile($s, $m)
            $m.Position = 0
            if ($p -cin $wanted) {
                $leaf = $p.Split('/')[-1]
                if ($matchesFound.ContainsKey($leaf) -or $e.Name -cne $leaf) {throw 'Unexpected member identity'}
                $matchesFound.Add($leaf,$s)
                [IO.File]::WriteAllBytes((Join-Path $OutDir $leaf),$m.ToArray())
            }
            if ($TargetsOnly) {continue}
            $digest = (Get-FileHash -InputStream $m -Algorithm SHA256).Hash
            [pscustomobject]@{path=$p; id=$e.NameOffset; length=$m.Length; stored=$e.AsFile.SizeInArchive; type=$e.AsFile.ResourceType; flag1=$e.AsFile.FlagInfo.Flag1; flag2=$e.AsFile.FlagInfo.Flag2; sha256=$digest}
        } finally {$m.Dispose()}
    }
    if ($files -ne $rpf.Header.FileCount -or $entries -ne $rpf.Header.EntryCount) {throw 'Incomplete directory'}
    if (-not $TargetsOnly) {
        $inventory | Sort-Object path | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $OutDir 'inventory.json') -Encoding UTF8
    }
    "$Kind $files files, $($matchesFound.Count) targets"
    if ($matchesFound.Count -ne 4) {throw 'Missing editor resources'}
    if ($Destination) {
        foreach ($path in $wanted) {
            $leaf = $path.Split('/')[-1]
            $selected = $matchesFound[$leaf]
            $old = $selected.Entry.AsFile
            $replacement = Join-Path $Replacements $leaf
            $form = [Magic_RDR.NewImportReplaceForm]::new($true, $selected.SuperParent, $selected, $selected, [System.Management.Automation.Language.NullString]::Value, $replacement, $true, $null)
            try {
                $result = $form.TOCResult
                if ($null -eq $result -or $form.Mode.ToString() -ne 'Replace' -or $null -eq $result.CustomDataStream) {throw 'Editor rejected replacement'}
                $new = $result.Entry.AsFile
                if ($new.NameOffset -ne $old.NameOffset -or $new.ResourceType -ne $old.ResourceType -or $new.FlagInfo.IsResource -ne $old.FlagInfo.IsResource) {throw "Resource type changed: $leaf"}
                if ($new.SizeInArchive -ne (Get-Item -LiteralPath $replacement).Length -or $result.CustomDataStream.Position -ne 0 -or $result.CustomDataStream.Length -ne $new.SizeInArchive) {throw "Unexpected replacement size: $leaf"}
                $selected.CustomDataStream = $result.CustomDataStream
                $selected.Entry = $result.Entry
                $selected.OldEntry = $result.OldEntry
                $selected.ReadBackFromRPF = $false
                "Editor accepted $leaf"
            } finally {$form.Dispose()}
        }
        $out = [IO.File]::Open($Destination,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
        try {$rpf.Write($out)} finally {$out.Dispose()}
    }
} finally {
    if ($null -ne $rpf) {$rpf.CloseAllStreams()}
    $incoming.Dispose()
}
