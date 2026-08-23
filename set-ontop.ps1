param(
  [Parameter(Mandatory = $true)][string]$ConfigPath,
  [Parameter(Mandatory = $true)][string]$UserDataDir
)

# Keep the clock's Edge app window synchronized with ontop.cfg. This stays
# alive with the clock so the Settings toggle applies without a restart.
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public static class ClockWindow {
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc callback, IntPtr param);

    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);

    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hWnd);

    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SetWindowPos(IntPtr hWnd, IntPtr insertAfter,
        int x, int y, int width, int height, uint flags);
}
"@

$HWND_TOPMOST = [IntPtr](-1)
$HWND_NOTOPMOST = [IntPtr](-2)
$flags = 0x0002 -bor 0x0001 -bor 0x0010 # no move, size, or activation
$profileNeedle = $UserDataDir.ToLowerInvariant()
$seenClock = $false
$missingPasses = 0

while ($true) {
  $edgePids = @{}
  Get-CimInstance Win32_Process -Filter "Name = 'msedge.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -and $_.CommandLine.ToLowerInvariant().Contains($profileNeedle) } |
    ForEach-Object { $edgePids[[uint32]$_.ProcessId] = $true }

  $enabled = $true
  if (Test-Path -LiteralPath $ConfigPath) {
    $enabled = (Get-Content -LiteralPath $ConfigPath -Raw -ErrorAction SilentlyContinue).Trim() -ne '0'
  }
  $insertAfter = if ($enabled) { $HWND_TOPMOST } else { $HWND_NOTOPMOST }
  $script:foundThisPass = $false

  $callback = {
    param([IntPtr]$hWnd, [IntPtr]$unused)
    [uint32]$processId = 0
    [ClockWindow]::GetWindowThreadProcessId($hWnd, [ref]$processId) | Out-Null
    if ($edgePids.ContainsKey($processId) -and [ClockWindow]::IsWindowVisible($hWnd)) {
      [ClockWindow]::SetWindowPos($hWnd, $insertAfter, 0, 0, 0, 0, $flags) | Out-Null
      $script:foundThisPass = $true
    }
    return $true
  }
  [ClockWindow]::EnumWindows($callback, [IntPtr]::Zero) | Out-Null

  if ($script:foundThisPass) {
    $seenClock = $true
    $missingPasses = 0
  } elseif ($seenClock) {
    $missingPasses++
    if ($missingPasses -ge 10) { break }
  }

  Start-Sleep -Milliseconds 500
}
