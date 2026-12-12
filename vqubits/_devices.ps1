# Report the storage devices attached to this host as JSON.
#
# The script is shipped as a file rather than passed on the command line,
# because the device-manager pipeline contains enough quotes and braces that
# inline quoting is fragile.  Nothing is written: the script only reads.

$ErrorActionPreference = 'SilentlyContinue'

$rows = @()

foreach ($volume in (Get-Volume | Where-Object { $_.DriveLetter })) {
    $letter = $volume.DriveLetter
    $bus = ''
    $media = ''
    $removable = $false

    $partition = Get-Partition -DriveLetter $letter
    if ($partition) {
        $disk = Get-Disk -Number $partition.DiskNumber
        if ($disk) {
            $bus = [string]$disk.BusType
            $media = [string]$disk.MediaType
            $removable = [bool]$disk.IsRemovable
        }
    }

    $rows += [PSCustomObject]@{
        letter   = [string]$letter
        label    = [string]$volume.FileSystemLabel
        size     = [double]$volume.Size
        free     = [double]$volume.SizeRemaining
        fs       = [string]$volume.FileSystem
        health   = [string]$volume.HealthStatus
        bus      = $bus
        media    = $media
        removable = $removable
    }
}

foreach ($disk in (Get-Disk)) {
    $rows += [PSCustomObject]@{
        letter   = ''
        label    = [string]$disk.FriendlyName
        size     = [double]$disk.Size
        free     = [double]$disk.SizeRemaining
        fs       = ''
        health   = [string]$disk.HealthStatus
        bus      = [string]$disk.BusType
        media    = [string]$disk.MediaType
        removable = [bool]$disk.IsRemovable
        is_physical = $true
    }
}

$rows | ConvertTo-Json -Compress