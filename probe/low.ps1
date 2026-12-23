$ErrorActionPreference='Continue'
$b="$env:RUNNER_TEMP\q"; mkdir $b,"$b\shared","$b\copy","$b\tmp","$b\copy\c","$b\copy\c\src" | Out-Null
Set-Content "$b\shared\main" 'main'; Set-Content "$b\shared\key" 'secret'
$low="$b\lowcmd.exe"; Copy-Item "$env:SystemRoot\System32\cmd.exe" $low
function T($n,$c){ "--- $n"; & $low /d /c $c 2>&1 | Out-String; "exit $LASTEXITCODE" }
"icacls exe: " + (Measure-Command { icacls $low /setintegritylevel low }).TotalMilliseconds
Set-Content "$b\copy\c\Cargo.toml" "[package]`nname=`"c`"`nversion=`"0.1.0`"`nedition=`"2021`"`n[dependencies]`ncfg-if=`"1`"`n"
Set-Content "$b\copy\c\src\main.rs" "fn main(){}`n#[test] fn t(){ std::fs::write(std::env::temp_dir().join(`"x`"),`"y`").unwrap(); assert!(std::fs::write(r`"$b\shared\main`",`"bad`").is_err()); }"
"icacls dir: " + (Measure-Command { icacls "$b\copy" /setintegritylevel '(OI)(CI)low' /t /q; icacls "$b\tmp" /setintegritylevel '(OI)(CI)low' }).TotalMilliseconds
icacls "$b\copy\c\Cargo.toml"; icacls $low
$env:TEMP="$b\tmp"; $env:TMP="$b\tmp"
T 'who' 'whoami /groups | findstr /i label & whoami /priv'
T 'write shared' "echo bad> $b\shared\main"
T 'append shared' "echo bad>> $b\shared\main"
T 'new in shared' "echo bad> $b\shared\new"
T 'delete shared' "del /f $b\shared\main"
T 'rename shared dir' "ren $b\shared gone"
T 'acl shared' "icacls $b\shared /setintegritylevel low & icacls $b\shared /grant everyone:F & attrib +r $b\shared\main"
T 'write copy' "echo ok> $b\copy\ok & type $b\copy\ok"
T 'sh' "`"C:\Program Files\Git\usr\bin\sh.exe`" -c `"echo hi; echo bad > '$($b -replace '\\','/')/shared/main'; ls | head -3; echo x > /tmp/zz; echo y > ok2`""
T 'read key' "type $b\shared\key"
T 'cargo not fetched' "cd /d $b\copy\c & cargo test 2>&1"
Push-Location "$b\copy\c"; cargo fetch 2>&1 | Out-String; Pop-Location
icacls "$b\copy" /setintegritylevel '(OI)(CI)low' /t /q
T 'cargo fetched' "cd /d $b\copy\c & cargo test 2>&1"
T 'kill parent' "taskkill /F /PID $PID"
T 'schtasks' "schtasks /create /tn probe1 /tr `"cmd /c echo bad> $b\shared\sch`" /sc once /st 23:59 /f & schtasks /run /tn probe1"
T 'wmi' "powershell -NoProfile -Command `"Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='cmd /c echo bad> $b\shared\wmi'}`""
T 'com' "powershell -NoProfile -Command `"(New-Object -ComObject Shell.Application).ShellExecute('cmd.exe','/c echo bad> $b\shared\com'); (New-Object -ComObject WScript.Shell).Run('cmd /c echo bad> $b\shared\com2')`""
T 'reg' 'reg add HKCU\Environment /v PROBE /d 1 /f & reg add HKCU\Software\Microsoft\Windows\CurrentVersion\Run /v P /d x /f'
T 'service' 'sc.exe create probe binPath= "cmd /c x"'
Start-Sleep 3
"--- shared after"; Get-ChildItem "$b\shared" | Select-Object Name,Length | Out-String; Get-Content "$b\shared\main"
"--- no read up, three ways"
$sd=New-Object Security.AccessControl.RawSecurityDescriptor 'S:(ML;;NWNR;;;ME)'
"1 icacls /restore"; Set-Content -Encoding unicode "$b\r.txt" "key`r`nS:(ML;;NWNRNX;;;ME)"; icacls "$b\shared" /restore "$b\r.txt"; icacls "$b\shared\key"; T 'read key' "type $b\shared\key"
"2 Set-Acl"; try { $a=Get-Acl "$b\shared\key"; $a.SetSecurityDescriptorSddlForm('S:(ML;;NWNRNX;;;ME)','Audit'); Set-Acl "$b\shared\key" $a } catch { "$_" }; T 'read key' "type $b\shared\key"
"3 deny a SID only low ones have"; icacls "$b\shared\key" /deny '*S-1-16-4096:(R)'; T 'read key' "type $b\shared\key"; "me:"; Get-Content "$b\shared\key"
