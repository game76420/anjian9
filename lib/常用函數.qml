// 常用函數命令庫（Import "常用函數.qml" 後可直接呼叫）
Function 兩點距離(x1, y1, x2, y2)
    兩點距離 = Sqr((x2 - x1) ^ 2 + (y2 - y1) ^ 2)
End Function
Sub 等待顏色(x, y, 顏色, 超時毫秒)
    Dim 開始
    開始 = Plugin.Sys.GetTime()
    Do
        If GetPixelColor(x, y) = 顏色 Then
            Exit Sub
        End If
        Delay 50
    Loop While Plugin.Sys.GetTime() - 開始 < 超時毫秒
End Sub
