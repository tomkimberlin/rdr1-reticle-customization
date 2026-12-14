# Compare the directory walk from two trusted source trees. No editor or game required.
param([Parameter(Mandatory)][string]$Tree, [switch]$TargetsOnly, [switch]$Check)
$ErrorActionPreference = 'Stop'
$code = [IO.File]::ReadAllText((Resolve-Path (Join-Path $Tree 'windows/editor.ps1')).Path)
$start = $code.IndexOf('    $files = 0')
$end = $code.IndexOf('    if ($Destination) {')
if ($start -lt 0 -or $end -lt $start -or ($TargetsOnly -and !$code.Contains('[switch]$TargetsOnly'))) {
    throw 'Unexpected editor source'
}
$walk = [scriptblock]::Create($code.Substring($start, $end - $start))
Add-Type -TypeDefinition @'
using System;
using System.IO;
public class Member {
    public string Name, Path;
    public int NameOffset, ContentEntryCount, Flags, ResourceType, Flag1, Flag2;
    public int SizeInArchive = 4096;
    public bool IsDir;
    public string GetPath(char sep) {return Path;}
    public Member Entry {get {return this;}}
    public Member AsFile {get {return this;}}
    public Member FlagInfo {get {return this;}}
}
public class DirectoryFixture {
    public Member[] SuperEntries;
    public int Calls, FileCount, EntryCount;
    public byte[] Data = new byte[4096];
    public DirectoryFixture(int count) {
        FileCount = count;
        EntryCount = count + 15;
        SuperEntries = new Member[EntryCount];
        for (int i = 0; i < EntryCount; i++) {
            string name = "item" + i;
            SuperEntries[i] = new Member {Name = name, NameOffset = i, Path = "root/" + name, IsDir = i >= count};
        }
    }
    public void ExtractFile(Member member, Stream output) {
        Calls++;
        Data[0] = (byte)(member.NameOffset % 256);
        output.Write(Data,0,Data.Length);
    }
}
'@
$root = [IO.Directory]::CreateDirectory((Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())))
try {
    $wall = $cpu = $calls = $bytes = 0
    $proc = [Diagnostics.Process]::GetCurrentProcess()
    foreach ($round in 1,2) {
        foreach ($Kind in 'flash','strings') {
            $count = if ($Kind -eq 'flash') {207} else {8939}
            $table = [DirectoryFixture]::new($count)
            $rpf = @{TOC=$table; Header=$table}
            $indices = 0,13,100,($count-1)
            $wanted = $indices | ForEach-Object {"root/item$_"}
            $OutDir = [IO.Directory]::CreateDirectory((Join-Path $root.FullName "$round-$Kind")).FullName
            $begin = $proc.TotalProcessorTime.TotalMilliseconds
            $timer = [Diagnostics.Stopwatch]::StartNew()
            $null = & $walk
            $timer.Stop()
            $wall += $timer.Elapsed.TotalMilliseconds
            $cpu += $proc.TotalProcessorTime.TotalMilliseconds - $begin
            $calls += $table.Calls
            $expected = if ($TargetsOnly) {4} else {$count}
            if ($table.Calls -ne $expected) {throw 'Wrong extraction count'}
            foreach ($i in $indices) {
                $data = [IO.File]::ReadAllBytes((Join-Path $OutDir "item$i"))
                $table.Data[0] = $i % 256
                if ([Convert]::ToBase64String($data) -cne [Convert]::ToBase64String($table.Data)) {throw 'Wrong output'}
            }
            if ((Test-Path (Join-Path $OutDir 'inventory.json')) -eq [bool]$TargetsOnly) {throw 'Wrong inventory mode'}
            $bytes += (Get-ChildItem $OutDir -File | Measure-Object Length -Sum).Sum
        }
    }
    $proc.Refresh()
    [pscustomobject]@{tree=$Tree; selected=[bool]$TargetsOnly; wall_ms=$wall; cpu_ms=$cpu; calls=$calls; written=$bytes; peak=$(if ($proc.PeakWorkingSet64) {$proc.PeakWorkingSet64})} | ConvertTo-Json -Compress
    if ($Check) {
        foreach ($test in 'missing','duplicate','identity','filecount','entrycount') {
            $table = [DirectoryFixture]::new($count)
            $rpf = @{TOC=$table; Header=$table}
            switch ($test) {
                missing {$table.SuperEntries[0].Path = 'root/Item0'; $errorText='Missing editor resources'}
                duplicate {$table.SuperEntries[1] = $table.SuperEntries[0]; $errorText='Unexpected member identity'}
                identity {$table.SuperEntries[0].Name='Item0'; $errorText='Unexpected member identity'}
                filecount {$table.FileCount++; $errorText='Incomplete directory'}
                entrycount {$table.EntryCount--; $errorText='Incomplete directory'}
            }
            try {$null = & $walk; throw "Accepted $test"} catch {if ($_.Exception.Message -cne $errorText) {throw}}
        }
    }
} finally {
    $root.Delete($true)
}
