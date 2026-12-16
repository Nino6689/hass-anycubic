# =============================================================================
#  Anycubic Cloud token helper  —  Windows
# =============================================================================
#
#  WHAT THIS DOES, in plain English:
#    1. Reads ONE file that Anycubic Slicer Next already saved on your PC.
#    2. Copies your login token from it to your clipboard.
#    3. Shows a pop-up window telling you it's done.
#
#  WHAT IT DOES NOT DO:
#    * It does NOT connect to the internet or send anything anywhere.
#    * It does NOT change or delete anything.
#    * It does NOT ask for your password.
#
#  You can read every line below - it's short on purpose. Nothing is hidden.
#
#  TO RUN IT:  right-click this file  ->  "Run with PowerShell".
#  (If Windows warns about running a script, that's the normal prompt for any
#   .ps1 file; this one only reads one file and copies one value.)
# =============================================================================

Add-Type -AssemblyName System.Windows.Forms | Out-Null

function Show-Popup($text) {
    [System.Windows.Forms.MessageBox]::Show($text, "Anycubic Cloud token helper") | Out-Null
}

$conf = Join-Path $env:APPDATA "AnycubicSlicerNext\AnycubicSlicerNext.conf"

if (-not (Test-Path $conf)) {
    Show-Popup("Couldn't find Anycubic Slicer Next on this PC.`n`nPlease install it, sign in once (Settings -> Account), then run this again.")
    exit
}

$encrypted = "Your Slicer Next has encrypted its saved token, so it can't be read directly.`n`nThis happens on newer slicer versions. See the integration's README section 'If your slicer config is encrypted' for the recovery steps.`n`n(Nothing on your PC was changed.)"

try {
    # The slicer ends this file with a "# MD5 checksum ..." line on Windows.
    # It is not part of the settings, so read only as far as the last "}".
    $text = Get-Content $conf -Raw
    $settings = $text.Substring(0, $text.LastIndexOf('}') + 1)
    $account = ($settings | ConvertFrom-Json).anycubic_cloud
} catch {
    $account = $null
}

$token = $account.access_token

if ([string]::IsNullOrWhiteSpace($token)) {
    if ($account.PSObject.Properties.Name) {
        # Signed in, but newer builds encrypt the names as well as the token.
        Show-Popup($encrypted)
    } else {
        Show-Popup("Your Slicer Next didn't have a saved sign-in.`n`nSign in to your Anycubic account inside the slicer (Settings -> Account), close the slicer, then run this again.")
    }
    exit
}

if ($token.StartsWith("eyJ")) {
    Set-Clipboard -Value $token
    Show-Popup("Done!`n`nYour Anycubic token has been copied to your clipboard.`n`nNow go to Home Assistant, choose the Slicer option, and paste it (Ctrl+V) into the token box.")
} else {
    # Some builds keep the name readable and encrypt only the token.
    Show-Popup($encrypted)
}
