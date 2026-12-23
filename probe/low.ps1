$ErrorActionPreference='Continue'
$b="$env:RUNNER_TEMP\q"; mkdir $b,"$b\shared","$b\copy","$b\tmp" | Out-Null
Set-Content "$b\shared\main" 'main'
$low="$b\lowcmd.exe"; Copy-Item "$env:SystemRoot\System32\cmd.exe" $low
icacls $low /setintegritylevel low | Out-Null
icacls "$b\copy" /setintegritylevel '(OI)(CI)low' /q; icacls "$b\tmp" /setintegritylevel '(OI)(CI)low' /q
$env:TEMP="$b\tmp"; $env:TMP="$b\tmp"; $env:B=$b; $env:BU=$b -replace '\\','/'
$script:n=0
function T($n,$c){ $script:n++; $f="$b\t$($script:n).cmd"; Set-Content $f "@echo off`r`n$c"; "--- $n"; & $low /d /c $f 2>&1 | Out-String; "exit $LASTEXITCODE" }
Set-Content -NoNewline "$b\s.sh" "echo hi; echo bad > `"`$BU/shared/main`"; ls -a | head -3; echo y > ok2 && echo wrote; echo z > /tmp/zz && echo tmp; (sleep 1; echo bg) & wait; echo a | cat; git --version`n"
T 'sh alone' "cd /d $b\copy`r`n`"C:\Program Files\Git\usr\bin\sh.exe`" $env:BU/s.sh"
$bg=Start-Process -PassThru "C:\Program Files\Git\usr\bin\sh.exe" '-c "sleep 40"'
Start-Sleep 1
T 'sh while a normal one runs' "cd /d $b\copy`r`n`"C:\Program Files\Git\usr\bin\sh.exe`" $env:BU/s.sh"
T 'bash' "cd /d $b\copy`r`n`"C:\Program Files\Git\bin\bash.exe`" -lc `"echo hi from bash`""
$v=Start-Process -PassThru ping '-n 60 127.0.0.1'
T 'kill normal one' "taskkill /F /PID $($v.Id)"
"still runs: $(-not $v.HasExited)"
Set-Content "$b\bad.cmd" "echo bad> $b\shared\%1"
T 'schtasks' "schtasks /create /tn probe1 /tr `"$b\bad.cmd sch`" /sc once /st 23:59 /f`r`nschtasks /run /tn probe1"
Set-Content "$b\wmi.ps1" "Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='cmd /c $b\bad.cmd wmi'} | Out-String"
T 'wmi' "powershell -NoProfile -ExecutionPolicy Bypass -File $b\wmi.ps1"
Set-Content "$b\com.ps1" "(New-Object -ComObject Shell.Application).ShellExecute('$b\bad.cmd','com'); (New-Object -ComObject WScript.Shell).Run('$b\bad.cmd com2'); `$w=[Activator]::CreateInstance([Type]::GetTypeFromProgID('Shell.Application')).Windows(); `"windows `$(`$w.Count)`"; `$s=New-Object -ComObject Schedule.Service; `$s.Connect(); `$t=`$s.NewTask(0); `$a=`$t.Actions.Create(0); `$a.Path='$b\bad.cmd'; `$a.Arguments='svc'; `$s.GetFolder('\').RegisterTaskDefinition('probe2',`$t,6,`$null,`$null,3).Run(`$null)"
T 'com' "powershell -NoProfile -ExecutionPolicy Bypass -File $b\com.ps1"
T 'bits' "bitsadmin /transfer p file:///C:/Windows/win.ini $b\shared\bits"
T 'winrm' "winrs -r:localhost cmd /c $b\bad.cmd winrs"
T 'start' "start /wait $b\bad.cmd start"
T 'runas' "runas /trustlevel:0x20000 `"$b\bad.cmd runas`""
T 'junction' "cd /d $b\copy`r`nmklink /J j $b\shared`r`necho bad> j\junc`r`nmklink /H h $b\shared\main`r`necho bad> h"
Start-Sleep 4
"--- shared after"; Get-ChildItem "$b\shared" | Select-Object Name,Length | Out-String; Get-Content "$b\shared\main"
"--- a plain user"
$p=ConvertTo-SecureString ('Aa1!'+[guid]::NewGuid()) -AsPlainText -Force
New-LocalUser probeuser -Password $p | Out-Null; Add-LocalGroupMember Users probeuser
$c=New-Object Management.Automation.PSCredential('probeuser',$p)
$h='C:\pu'; mkdir $h | Out-Null; icacls $h /grant 'probeuser:(OI)(CI)F' | Out-Null
Set-Content "$h\go.cmd" "@echo off`r`ncd /d $h`r`nmkdir own copy`r`necho main> own\main`r`ncopy %SystemRoot%\System32\cmd.exe low.exe`r`nicacls low.exe /setintegritylevel low`r`nicacls copy /setintegritylevel (OI)(CI)low`r`nlow.exe /d /c `"echo bad> own\main`"`r`nlow.exe /d /c `"echo ok> copy\ok`"`r`nlow.exe /d /c schtasks /create /tn probe3 /tr `"cmd /c echo bad^>$h\own\sch`" /sc once /st 23:59 /f`r`nlow.exe /d /c schtasks /run /tn probe3`r`ntype own\main copy\ok`r`ndir /b own"
Start-Process -Credential $c -WorkingDirectory $h -Wait cmd "/c $h\go.cmd > $h\out.txt 2>&1"; Start-Sleep 2; Get-Content "$h\out.txt"
