Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\Users\sales\Desktop\RAG Pipeline\AI_Vision_Trading"
WshShell.Run "python screen_monitor.py", 0
Set WshShell = Nothing
