# -*- coding: utf-8 -*-
"""按鍵精靈9 Python 復刻 — 命令說明（編輯器底部「幫助」分頁用）。

HELP 由原版證據 doc/command.ini（Big5，122 條）解析產生，
部分用語轉繁體台灣用語（滑鼠/螢幕/變數/陣列等），坐標/窗口/文件
照原版 STRING 與 plugin ini 用字，命令名與參數格式不變。
FindPicEx/ReadMemory 依 STRING 61933 參數提示補入。
PLUGIN_HELP 為依 plugin/*.ini 證據手寫補充的
插件命令說明；其餘插件方法說明由 qm_plugins.PLUGIN_UI
（逐項依 plugin/*.ini 核對的中文名/參數/返回/說明模板/插入格式）
產生，182 方法全覆蓋。get_help(name) 查無返回空字串。
"""

HELP = {'KeyPress': '格式：KeyPress {鍵盤虛擬碼},{次數}\n'
             '解釋：先「按下」再「彈起」鍵，模擬我們平時的「按鍵」操作\n'
             '我們在使用鍵盤的時候有兩種操作，,一種是「按下」鍵，一種是「彈起」鍵\n'
             '將這兩個動作連續進行，就是一個完整的「按鍵」動作。按鍵精靈可以模擬所有的鍵盤動作。',
 'KeyDown': '格式：KeyDown {鍵盤虛擬碼},{次數}\n'
            '解釋：「按下」鍵，模擬我們平時的「按下」操作\n'
            '注意：有些鍵在按下之後，會和其他鍵產生組合效果，比如「Alt/Ctrl/Shift」，\n'
            '如果使用「按下Alt」命令，那麼之後的「按鍵」動作將變成「Alt+A」等組合動作，\n'
            '因此記得在必要時使用「彈起」命令將組合鍵釋放，避免影響鍵盤的正常使用。',
 'KeyUp': '格式：KeyUp {鍵盤虛擬碼},{次數}\n解釋：「彈起」鍵，模擬我們平時的「彈起」操作',
 'KeyPressH': '格式：KeyPressH {鍵盤虛擬碼},{次數}\n'
              '解釋：模擬按鍵，與KeyPress功能類似，先「按下」再「彈起」鍵，但採取了硬體模擬的方式，\n'
              '在某些情況下普通模擬按鍵命令會失效，不妨試試硬體模擬命令。',
 'KeyDownH': '格式：KeyDownH {鍵盤虛擬碼},{次數}\n'
             '解釋：模擬按下，與KeyDown功能類似，「按下」鍵，但採取了硬體模擬的方式，\n'
             '在某些情況下普通模擬按鍵命令會失效，不妨試試硬體模擬命令。',
 'KeyUpH': '格式：KeyUpH {鍵盤虛擬碼},{次數}\n'
           '解釋：模擬彈起，與KeyUp功能類似，「彈起」鍵，但採取了硬體模擬的方式，\n'
           '在某些情況下普通模擬按鍵命令會失效，不妨試試硬體模擬命令。',
 'KeyPressS': '格式：KeyPressS {鍵盤虛擬碼},{次數}\n'
              '解釋：模擬按鍵，與KeyPress功能類似，先「按下」再「彈起」鍵，但採取了新的超級模擬方式，\n'
              '在某些情況下普通模擬按鍵命令會失效，不妨試試超級模擬命令。',
 'KeyDownS': '格式：KeyDownS {鍵盤虛擬碼},{次數}\n'
             '解釋：模擬按下，與KeyDown功能類似,「按下」鍵，但採取了新的超級模擬方式，\n'
             '在某些情況下普通模擬按鍵命令會失效，不妨試試超級模擬命令。',
 'KeyUpS': '格式：KeyUpS {鍵盤虛擬碼},{次數}\n'
           '解釋：模擬彈起，與KeyUp功能類似，「彈起」鍵，但採取了新的超級模擬方式，\n'
           '在某些情況下普通模擬按鍵命令會失效，不妨試試超級模擬命令。',
 'WaitKey': '格式：{變數名} = WaitKey  （注意這裡是「變數名」不是「表達式」）\n解釋：腳本執行到此句之後暫停，等待用戶按鍵，用戶按鍵之後，將按鍵結果保存到變數當中。',
 'GetLastKey': '格式：{變數名} = GetLastKey  （注意這裡是「變數名」不是「表達式」）\n解釋：腳本執行到此句之後不暫停，將上次用戶按鍵的結果保存到變數當中。',
 'LeftClick': '格式：LeftClick {次數}\n解釋：在滑鼠當前位置模擬點擊滑鼠左鍵。{次數}可以控制點擊的次數。',
 'RightClick': '格式：RightClick {次數}\n解釋：在滑鼠當前位置模擬點擊滑鼠右鍵。',
 'MiddleClick': '格式：MiddleClick {次數}\n解釋：在滑鼠當前位置模擬點擊滑鼠中鍵。',
 'LeftDoubleClick': '格式：LeftDoubleClick {次數}\n解釋：在滑鼠當前位置模擬雙擊滑鼠左鍵。',
 'LeftDown': '格式：LeftDown {次數}\n解釋：在滑鼠當前位置模擬按下滑鼠左鍵，{次數}在這個語句中雖然有效，但沒有實際意義。',
 'LeftUp': '格式：LeftUp {次數}\n解釋：在滑鼠當前位置模擬彈起滑鼠左鍵，{次數}在這個語句中雖然有效，但沒有實際意義。',
 'RightDown': '格式：RightDown {次數}\n解釋：在滑鼠當前位置模擬按下滑鼠右鍵，{次數}在這個語句中雖然有效，但沒有實際意義。',
 'RightUp': '格式：RightUp {次數}\n解釋：在滑鼠當前位置模擬彈起滑鼠右鍵，{次數}在這個語句中雖然有效，但沒有實際意義。',
 'LeftClickH': '格式：LeftClickH {次數}\n'
               '解釋：使用硬體模擬方式，在滑鼠當前位置模擬點擊滑鼠左鍵。{次數}可以控制點擊的次數，\n'
               '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'RightClickH': '格式：RightClickH {次數}\n解釋：使用硬體模擬方式，在滑鼠當前位置模擬點擊滑鼠右鍵，\n在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'MiddleClickH': '格式：MiddleClickH {次數}\n'
                 '解釋：使用硬體模擬方式，在滑鼠當前位置模擬點擊滑鼠中鍵，\n'
                 '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'LeftDoubleClickH': '格式：LeftDoubleClickH {次數}\n'
                     '解釋：使用硬體模擬方式，在滑鼠當前位置模擬雙擊滑鼠左鍵，\n'
                     '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'LeftDownH': '格式：LeftDownH {次數}\n'
              '解釋：使用硬體模擬方式，在滑鼠當前位置模擬按下滑鼠左鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
              '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'LeftUpH': '格式：LeftUpH {次數}\n'
            '解釋：使用硬體模擬方式，在滑鼠當前位置模擬彈起滑鼠左鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
            '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'RightDownH': '格式：RightDownH {次數}\n'
               '解釋：使用硬體模擬方式，在滑鼠當前位置模擬按下滑鼠右鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
               '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'RightUpH': '格式：RightUpH {次數}\n'
             '解釋：使用硬體模擬方式，在滑鼠當前位置模擬彈起滑鼠右鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
             '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'LeftClickS': '格式：LeftClickS {次數}\n'
               '解釋：使用超級模擬方式，在滑鼠當前位置模擬點擊滑鼠左鍵。{次數}可以控制點擊的次數，\n'
               '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'RightClickS': '格式：RightClickS {次數}\n解釋：使用超級模擬方式，在滑鼠當前位置模擬點擊滑鼠右鍵，\n在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'MiddleClickS': '格式：MiddleClickS {次數}\n'
                 '解釋：使用超級模擬方式，在滑鼠當前位置模擬點擊滑鼠中鍵，\n'
                 '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'LeftDoubleClickS': '格式：LeftDoubleClickS {次數}\n'
                     '解釋：使用超級模擬方式，在滑鼠當前位置模擬雙擊滑鼠左鍵，\n'
                     '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'LeftDownS': '格式：LeftDownS {次數}\n'
              '解釋：使用超級模擬方式，在滑鼠當前位置模擬按下滑鼠左鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
              '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'LeftUpS': '格式：LeftUpS {次數}\n'
            '解釋：使用超級模擬方式，在滑鼠當前位置模擬彈起滑鼠左鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
            '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'RightDownS': '格式：RightDownS {次數}\n'
               '解釋：使用超級模擬方式，在滑鼠當前位置模擬按下滑鼠右鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
               '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'RightUpS': '格式：RightUpS {次數}\n'
             '解釋：使用超級模擬方式，在滑鼠當前位置模擬彈起滑鼠右鍵，{次數}在這個語句中雖然有效，但沒有實際意義，\n'
             '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'MoveTo': '格式：MoveTo {X坐標},{Y坐標}\n'
           '解釋：移動滑鼠到(X坐標,Y坐標)處\n'
           '舉例：\n'
           'MoveTo 100,200\n'
           '把滑鼠移動到(100,200)這個點上\n'
           'MoveTo intX,intY\n'
           '把滑鼠移動到(intX,intY)這個點上，需要5.50以上版本支持。',
 'MoveR': '格式：MoveR {X偏移距離},{Y偏移距離}\n'
          '解釋：把滑鼠相對移動(X偏移距離,Y偏移距離)\n'
          '舉例：\n'
          '當前滑鼠在(100,100)點，使用下面語句\n'
          'MoveR 200,300\n'
          '之後,滑鼠就被移到了(100+200,100+300)處，也就是坐標(300,400)處。',
 'MouseWheel': '格式：MouseWheel {滾動量}\n'
               '解釋：滾動滑鼠滾輪。如果滾動量為正，向上滾動；否則向下滾動，\n'
               '僅支持Windows 2000以上的操作系統。\n'
               '舉例：\n'
               'MouseWheel 1\n'
               '把滑鼠滾輪向上滾動1格。',
 'MoveToH': '格式：MoveToH {X坐標},{Y坐標}\n'
            '解釋：移動滑鼠到(X坐標,Y坐標)處，類似於MoveTo，但採用了硬體模擬的方式，\n'
            '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'MoveRH': '格式：MoveRH {X偏移距離},{Y偏移距離}\n'
           '解釋：把滑鼠相對移動(X偏移距離,Y偏移距離)，類似於MoveR，但採用了硬體模擬的方式，\n'
           '在某些情況下普通模擬滑鼠命令會失效，不妨試試硬體模擬命令。',
 'MoveToS': '格式：MoveToS {X坐標},{Y坐標}\n'
            '解釋：移動滑鼠到(X坐標,Y坐標)處，類似於MoveTo，但採用了超級模擬的方式，\n'
            '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'MoveRS': '格式：MoveRS {X偏移距離},{Y偏移距離}\n'
           '解釋：把滑鼠相對移動(X偏移距離,Y偏移距離)，類似於MoveR，但採用了超級模擬的方式，\n'
           '在某些情況下普通模擬滑鼠命令會失效，不妨試試超級模擬命令。',
 'SaveMousePos': '格式：SaveMousePos\n解釋：保存當前滑鼠位置。',
 'RestoreMousePos': '格式：RestoreMousePos\n'
                    '解釋：將滑鼠移動到上一次保存的滑鼠位置。\n'
                    '舉例：保存/恢復滑鼠位置常用於製作網路遊戲練功腳本，腳本開始時保存滑鼠位置，腳本結束時恢復滑鼠位置，\n'
                    '這樣腳本執行後滑鼠的位置就不會變化。',
 'LockMouse': '格式：LockMouse\n'
              '解釋：鎖定滑鼠位置，用戶將不能通過移動滑鼠而改變滑鼠位置，而腳本仍可以改變滑鼠位置。\n'
              '舉例：在腳本開始的時候使用這個命令，可以有效防止用戶誤觸滑鼠引起腳本執行出錯。',
 'UnlockMouse': '格式：UnlockMouse\n'
                '解釋：解除LockMouse命令對滑鼠位置的鎖定。如果用戶使用了LockMouse命令而沒有使用UnlockMouse命令，\n'
                '按鍵精靈會在腳本結束時自動解除鎖定。',
 'WaitClick': '格式：{變數名} = WaitClick （注意這裡是「變數名」不是「表達式」）\n'
              '解釋：腳本執行到這一句暫停，按下任意滑鼠鍵之後繼續，按下的滑鼠鍵將被記錄在變數之中。\n'
              '舉例：last_click=WaitClick()\n'
              'MessageBox "您按下了" & last_click',
 'GetLastClick': '格式：{變數名} = GetLastClick （注意這裡是「變數名」不是「表達式」）\n解釋：檢測上一次按下的滑鼠代碼，不影響腳本執行的流程。',
 'GetCursorPos': '格式：Call GetCursorPos(返回螢幕x坐標,返回螢幕y坐標)\n解釋：得到當前滑鼠所在的位置坐標。',
 'GetCursorShape': '格式：{變數名} = GetCursorShape({形狀特徵碼方式})\n解釋：得到當前滑鼠的形狀特徵。',
 'If': '格式：\n'
       'If {表達式} Then\n'
       '…\n'
       'ElseIf {表達式} Then\n'
       '…\n'
       'Else\n'
       '…\n'
       'End If\n'
       '解釋：判斷表達式抓點顏色並執行語句－－通過判斷表達式的取值，來執行後面的動作或控制。',
 'IfColor': '格式：\n'
            'IfColor {X坐標},{Y坐標},{顏色},{判斷條件(0：等於 1：不等於 2：近似等於)} Then\n'
            '…\n'
            'Else\n'
            '…\n'
            'End If\n'
            '解釋：判斷顏色並執行語句－－通過判斷螢幕x,y坐標的某點的顏色，是等於、不等於、還是近似某顏色，來執行後面的動作或控制。',
 'Else': '格式：\n'
         'If {表達式} Then\n'
         '…\n'
         'ElseIf {表達式} Then\n'
         '…\n'
         'Else\n'
         '…\n'
         'End If\n'
         '或者\n'
         'IfColor {X坐標},{Y坐標},{顏色},{判斷條件(0：等於 1：不等於 2：近似等於)} Then\n'
         '…\n'
         'Else\n'
         '…\n'
         'End If\n'
         '解釋：和If或IfColor語句結合，進行高級語言的條件判斷。',
 'ElseIf': '格式：\n'
           'If {表達式} Then\n'
           '…\n'
           'ElseIf {表達式} Then\n'
           '…\n'
           'ElseIf {表達式} Then\n'
           '…\n'
           'Else\n'
           '…\n'
           'End If\n'
           '解釋：和If或IfColor語句結合，進行高級語言的條件判斷。',
 'Then': '格式：If {表達式} Then\n解釋：和If、IfColor、ElseIf語句結合，進行高級語言的條件判斷。',
 'While': '格式：\nWhile {循環條件}\n…\nWend\n解釋：循環語句－－當循環條件成立的時候，反覆執行循環體。',
 'Wend': '格式：\nWhile {循環條件}\n…\nWend\n解釋：和While一起構成循環語句。',
 'For': '格式：\nFor {循環次數}\n…\nNext\n解釋：循環語句－－循環一定次數。',
 'Next': '格式：\nFor {循環次數}\n…\nNext\n解釋：和For一起構成循環語句。',
 'Select': '格式：\n'
           'Select Case {變數名}\n'
           'Case {情況1}\n'
           '…\n'
           'Case {情況2}\n'
           '…\n'
           'Case Else\n'
           '…\n'
           'End Select\n'
           '解釋：根據情況選擇條件判斷。',
 'Case': '格式：\nSelect Case {變數名}\nCase {情況}\n…\nCase Else\n…\nEnd Select\n解釋：根據情況選擇條件判斷。',
 'Do': '格式：\nDo While {表達式}\n…\nLoop\n或者\nDo Until {表達式}\n…\nLoop\n解釋：條件循環。',
 'Loop': '格式：\nDo While {表達式}\n…\nLoop\n或者\nDo Until {表達式}\n…\nLoop\n解釋：條件循環。',
 'Until': '格式：\nDo Until {表達式}\n…\nLoop\n解釋：條件循環。',
 'Rem': '格式：Rem {文字}\n解釋：標記命令。即可當註釋，也可以為Goto跳轉指令作標記。',
 'Goto': '格式：Goto {標號}\n解釋：跳轉語句，可以跳轉到Rem標記過的標記處繼續執行。',
 'Sub': '格式：\nSub {過程名}\n…\nEnd Sub\n解釋：定義一個過程，可以在腳本中調用這個過程。',
 'Function': '格式：\nFunction {函數過程名}\n…\nEnd Function\n解釋：定義一個函數過程，可以在腳本中調用這個函數。',
 'Event': '格式：\n'
          'Event {窗體名.控件名.事件名}\n'
          '或\n'
          'Event {窗體名.事件名}\n'
          '…\n'
          'End Event\n'
          '解釋：定義一個事件處理過程，該過程會在相應的事件發生時，自動被調用。',
 'Call': '格式：\nCall {函數或者過程名}\n解釋：調用函數或者過程。',
 'End If': '解釋：用於配對結束 If 條件判斷。',
 'End Select': '解釋：用於配對結束 Select Case 選擇情況判斷。',
 'End Sub': '解釋：用於配對結束 Sub 子程序過程。',
 'End Function': '解釋：用於配對結束 Function 函數過程。',
 'End Event': '解釋：用於配對結束 Event 事件處理過程。',
 'End': '格式：End {關鍵字配對}\n'
        '解釋：\n'
        'End If       用於配對結束 If 條件判斷。\n'
        'End Select   用於配對結束 Select Case 選擇情況判斷。\n'
        'End Sub      用於配對結束 Sub 子程序過程。\n'
        'End Function 用於配對結束 Function 函數過程。\n'
        'End Event    用於配對結束 Event 事件處理過程。\n'
        'End With     用於配對結束 With 對象結構。',
 'Exit Do': '解釋：用於配對退出 Do 循環。',
 'Exit For': '解釋：用於配對退出 For 循環。',
 'Exit Sub': '解釋：用於配對退出 Sub 子程序過程。',
 'Exit Function': '解釋：用於配對退出 Function 函數過程。',
 'Exit Event': '解釋：用於配對退出 Event 事件處理過程。',
 'Exit': '格式：Exit {關鍵字配對}\n'
         '解釋：\n'
         'Exit Do       用於配對退出 Do 循環。\n'
         'Exit For      用於配對退出 For 循環。\n'
         'Exit Sub      用於配對退出 Sub 子程序過程。\n'
         'Exit Function 用於配對退出 Function 函數過程。\n'
         'Exit Event    用於配對退出 Event 事件處理過程。',
 'EndScript': '格式：EndScript\n解釋：強制結束腳本的執行。',
 'GetPixelColor': '格式：{變數名} = GetPixelColor(螢幕X坐標,螢幕Y坐標)\n解釋：得到指定位置的點的顏色。',
 'FindColor': '格式：Call FindColor(螢幕左上角x坐標,螢幕左上角y坐標,螢幕右下角x坐標,螢幕右下角y坐標,16進制顏色值,返回x坐標,返回y坐標)\n'
              '解釋：在螢幕區域從左到右、從上到下的查找指定的顏色。',
 'FindColorEx': '格式：Call '
                'FindColorEx(螢幕左上角x坐標,螢幕左上角y坐標,螢幕右下角x坐標,螢幕右下角y坐標,16進制顏色值,查找方式,相似度,返回x坐標,返回y坐標)\n'
                '解釋：在螢幕區域模糊查找指定的顏色。',
 'FindCenterColor': '格式：Call '
                    'FindCenterColor(螢幕左上角x坐標,螢幕左上角y坐標,螢幕右下角x坐標,螢幕右下角y坐標,16進制顏色值,返回x坐標,返回y坐標)\n'
                    '解釋：在螢幕區域從中心開始查找指定的顏色。',
 'FindPic': '格式：Call FindPic(螢幕左上角x坐標,螢幕左上角y坐標,螢幕右下角x坐標,螢幕右下角y坐標,bmp格式圖片路徑,相似度,返回x坐標,返回y坐標)\n'
            '解釋：在螢幕區域查找指定相似度的圖片。',
 'FindPicEx': '格式：Call FindPicEx(區域左邊,區域上邊,區域右邊,區域下邊,圖片路徑,相似度,透明色,輸出找到的x坐標,輸出找到的y坐標)\n'
              '解釋：在螢幕區域裡查找含透明色的圖形。相似度：0.5到1之間，1為最相似；透明色：字串，空串表示不使用透明色。',
 'ReadMemory': '格式：Call ReadMemory(記憶體位址,類型,輸出值)\n'
               '解釋：讀取記憶體位址。記憶體位址：整數（16進制）；類型：0-位元組 1-整數 2-長整數；輸出值：所讀取的內容。',
 'Dim': '格式：Dim {變數名}\n解釋：定義一個變數。',
 'ReDim': '格式：ReDim {陣列變數名}\n解釋：重定義一個陣列變數下標。\n舉例：\nDim a()\ni=0\nReDim a(i)\na(0)=1\nMsgBox a(0)',
 'Preserve': '解釋：當陣列被ReDim時，如果參數中有Preserve，已賦值的元素會被保護，值不會變。\n'
             '舉例：\n'
             'Dim a()\n'
             'ReDim a(0)\n'
             'a(0)=1\n'
             'ReDim Preserve a(2)\n'
             'MsgBox a(0)\n'
             '可以發現a(0)的值不會變空。',
 'Global': '格式：Global {變數名}\n解釋：定義一個全局變數，主要用於多執行緒之間傳值。',
 'UBound': '解釋：返回指定陣列維數的最大可用下標。',
 'True': '解釋：用於設置一個布林型的值為真。',
 'False': '解釋：用於設置一個布林型的值為假。',
 'Randomize': '解釋：初始化隨機數生成器。',
 'Replace': '解釋：其中指定數目的某子字串被替換為另一個子字串。\n'
            '舉例：\n'
            'i="我愛你按鍵精靈"\n'
            'i = Replace(i, "你", "")\n'
            'MsgBox i\n'
            '執行可以看到「你」字被替換為空。',
 'Delay': '格式：Delay {延時}\n解釋：腳本暫停執行一段時間。{延時}裡面填寫「毫秒」數。\n1秒＝1000毫秒\n1分鐘＝60000毫秒\n1小時＝3600000毫秒',
 'MessageBox': '格式：MessageBox {文字}\n解釋：簡單的彈出一個窗口，顯示一段文字。',
 'MsgBox': '格式：MsgBox {文字},{樣式},{標題}\n'
           '解釋：在對話框中顯示文字消息，等待用戶單擊按鈕，並返回一個值指示用戶單擊的按鈕。\n'
           '舉例：MsgBox "彈出對話框內容",3,"提示："',
 'SayString': '格式：SayString {文字}\n解釋：在當前窗口輸入文字。\n舉例：SayString "你好啊"',
 'VBSBegin': '格式：\n'
             'VBSBegin\n'
             '…\n'
             'VBSEnd\n'
             '解釋：構成一個VBScript塊。\n'
             '在VBScript塊中可以使用任何VBScript語句（包括VBScript的條件判斷、子程序調用等等），也可以使用大多數的按鍵精靈命令。',
 'VBSEnd': '格式：\n'
           'VBSBegin\n'
           '…\n'
           'VBSEnd\n'
           '解釋：構成一個VBScript塊。\n'
           '在VBScript塊中可以使用任何VBScript語句（包括VBScript的條件判斷、子程序調用等等），也可以使用大多數的按鍵精靈命令。',
 'UserVar': '用於支持用戶設置腳本參數。\n'
            '標準型自定義變數\n'
            '格式：UserVar {變數}={預設值} {註釋}\n'
            '解釋：這個命令主要用於用戶自定義的設置功能。\n'
            '舉例：\n'
            'UserVar var1=30 "當HP＜多少％時，使用紅藥"\n'
            'UserVar var2=30 "當MP＜多少％時，使用藍藥"\n'
            '當用戶使用這個腳本的時候，可以對這var1和var2這兩個變數的取值進行設置。\n'
            '下拉型自定義變數\n'
            '格式：UserVar 變數=DropList{"選項0":"值0"|"選項1":"值1"|"選項2":"值2"}=預設顯示的選項編號 {"註釋"}\n'
            '解釋：這個命令預先設置多個變數值，用戶可在界面通過下拉方式進行選擇\n'
            '舉例：\n'
            'UserVar Var1=DropList{"低於10%時補血":0.1|"低於20%時補血":0.2|"低於30%時補血":0.3}=2 "自動補血設置"\n'
            '特別提醒：預設顯示的選項編號從0開始。',
 'PutAttachment': '格式：PutAttachment {路徑},{要釋放的文件}\n'
                  '解釋：把當前腳本包含的附件展開到指定的路徑下。<路徑>是指定的相對路徑或者絕對路徑。\n'
                  '如果省略<路徑>或者<路徑>為 . ，則預設展開到按鍵精靈所在的文件夾中，\n'
                  '可以指定要釋放的文件，允許使用通配符，如 *.bmp。如果不指定要釋放的文件，則預設釋放所有文件。\n'
                  '舉例：\n'
                  'PutAttachment "C:\\","*.bmp"\n'
                  '所有bmp文件釋放到C盤',
 'Import': '格式：Import {vbs文件}\n'
           '或 Import {插件dll文件}\n'
           '解釋：導入一個vbs文件或者插件dll文件。當文件被導入後，裡面的函數可以直接被調用，不需要使用（Plugin.）命令，\n'
           '在VBScript塊中需要調用vbs文件或者插件中的函數時，必須採用這種方式，不能使用（Plugin.）命令。\n'
           '舉例：\n'
           'Import "Color.dll"\n'
           'MsgBox Color.GetRGB(255, 0, 0)',
 'TracePrint': '格式：TracePrint {要輸出的資訊}\n'
               '解釋：如果腳本在按鍵精靈的調試狀態下執行，這行命令會把要輸出的資訊（可以包含變數）發送到調試框，\n'
               '如果腳本不在調試狀態下執行，這行命令沒有任何作用。',
 'SetSimMode': '格式：SetSimMode {模擬方式}\n'
               '解釋：設置滑鼠、鍵盤的模擬方式。當模擬方式設為1時，所有的普通模擬都自動變為硬體模擬；當模擬方式設為2時，所有的普通模擬都自動變為超級模擬，\n'
               '當模擬方式設為0時，將變回普通模擬。',
 'Beep': '解釋：主板蜂鳴器響一聲。',
 'RunApp': '格式：Call RunApp(要執行的程式或者文件路徑)\n解釋：啟動一個程式或者打開一個文件。',
 'Plugin': '格式：Plugin.{插件名}.{插件函數}\n解釋：調用一個外部插件提供的函數。我們將逐漸製作多種複雜功能的插件並隨按鍵精靈最新版本提供。',
 'Lib': '格式：Lib.{命令庫名}.{命令庫函數}\n解釋：調用一個命令庫提供的函數。我們將逐漸製作多種複雜功能的命令庫並隨按鍵精靈最新版本提供。',
 'LogStart': '格式：LogStart {日誌文件名}\n解釋：將腳本執行的日誌資訊保存在指定的文件中，以便作者調試檢查。\n舉例：LogStart "C:\\日誌.log"',
 'LogStop': '格式：LogStop\n解釋：停止記錄腳本日誌，用於配對結束LogStart。',
 'ExitScript': '格式：ExitScript\n解釋：退出當前腳本的執行，包含所有子執行緒。',
 'RestartScript': '格式：RestartScript\n解釋：退出當前腳本的執行，包含所有子執行緒，並重新啟動執行。',
 'DimEnv': '備註：用於多執行緒功能，不推薦新手使用。',
 'BeginThread': '格式：{返回執行緒ID} = BeginThread(過程名)\n解釋：啟動某個執行緒。\n備註：用於多執行緒功能，不推薦新手使用。',
 'StopThread': '格式：StopThread {執行緒ID}\n解釋：停止某個執行緒。\n備註：用於多執行緒功能，不推薦新手使用。',
 'PauseThread': '格式：PauseThread {執行緒ID}\n解釋：暫停某個執行緒。\n備註：用於多執行緒功能，不推薦新手使用。',
 'ContinueThread': '格式：ContinueThread {執行緒ID}\n解釋：繼續某個執行緒。\n備註：用於多執行緒功能，不推薦新手使用。',
 'GetThreadID': '格式：{執行緒ID} = GetThreadID()\n解釋：得到當前執行緒ID。\n備註：用於多執行緒功能，不推薦新手使用。'}


# 插件命令說明（依原版 plugin/*.ini 證據整理，繁體）
PLUGIN_HELP = {
    "Plugin.Color.ColorToRGB": "分解顏色 RGB 值：Call Plugin.Color.ColorToRGB(16進位顏色,R,G,B)，結果寫回 R/G/B 變數。顏色為 BGR 格式（\"0000FF\" 為紅色）。",
    "Plugin.Color.GetRGB": "合併紅綠藍分量為 BGR 顏色字串：Plugin.Color.GetRGB(R,G,B)。",
    "Plugin.Color.CountColor": "統計區域內指定顏色的點數：Plugin.Color.CountColor(左,上,右,下,顏色,相似度)。",
    "Plugin.Color.FindMutiColor": "區域多點找色：Plugin.Color.FindMutiColor(左,上,右,下,起點顏色,\"dx|dy|顏色,...\",相似度)，返回 \"x|y\"。",
    "Plugin.Color.FindShape": "區域多點找形狀：Plugin.Color.FindShape(左,上,右,下,\"dx|dy|1或0,...\",相似度)，返回 \"x|y\"。",
    "Plugin.ColorEx.FindColor": "區域找色：Plugin.ColorEx.FindColor(左,上,右,下,顏色,相似度,查找方式)，返回 \"x|y\"。",
    "Plugin.ColorEx.FindPic": "區域找圖：Plugin.ColorEx.FindPic(左,上,右,下,圖片路徑,相似度,查找方式)，返回 \"x|y\"。",
    "Plugin.Bkgnd.LeftClick": "後台滑鼠左鍵單擊：Call Plugin.Bkgnd.LeftClick(窗口句柄,X坐標,Y坐標)。",
    "Plugin.Bkgnd.KeyPress": "後台模擬按鍵：Call Plugin.Bkgnd.KeyPress(窗口句柄,按鍵碼)。",
    "Plugin.Bkgnd.GetPixelColor": "後台取色：Plugin.Bkgnd.GetPixelColor(窗口句柄,X坐標,Y坐標)，返回 BGR 顏色。",
    "Plugin.Bkgnd.FindColor": "後台區域找色：Plugin.Bkgnd.FindColor(窗口句柄,左,上,右,下,顏色)，返回 \"x|y\"。",
    "Plugin.Bkgnd.FindColorEx": "後台模糊找色：Plugin.Bkgnd.FindColorEx(窗口句柄,左,上,右,下,顏色,查找類型,相似度)，返回 \"x|y\"。",
    "Plugin.Bkgnd.FindPic": "後台找圖：Plugin.Bkgnd.FindPic(窗口句柄,左,上,右,下,圖片[,相似度[,intX,intY]])，返回 \"x|y\" 並可 ByRef 寫回坐標。",
    "Plugin.Bkgnd.FindPicEx": "後台找圖（加強）：Plugin.Bkgnd.FindPicEx(窗口句柄,左,上,右,下,圖片,相似度,查找方式[,intX,intY])。",
    "Plugin.Window.Find": "查找窗口句柄：Plugin.Window.Find(類名,標題)。",
    "Plugin.Window.FindEx": "查找子窗口：Plugin.Window.FindEx(父窗口,子窗口,子窗口類名,子窗口標題)。",
    "Plugin.Window.Search": "遍歷符合標題的窗口：Plugin.Window.Search(模糊標題)，返回 \"句柄1|句柄2|\"。",
    "Plugin.Window.SearchEx": "遍歷符合類名與標題的窗口：Plugin.Window.SearchEx(類名,標題,查找方式)，返回 \"句柄1|句柄2|\"。",
    "Plugin.Window.Move": "移動窗口：Call Plugin.Window.Move(窗口句柄,X坐標,Y坐標)。",
    "Plugin.Window.Top": "窗口置頂：Call Plugin.Window.Top(窗口句柄,0) 置前、1 取消置前（原版慣例）。",
    "Plugin.Sys.GetTime": "取得系統計時器時間（毫秒）：Plugin.Sys.GetTime()，常用於計時差。",
    "Plugin.Sys.GetScRX": "取得螢幕解析度寬度：Plugin.Sys.GetScRX()。",
    "Plugin.Sys.GetScRY": "取得螢幕解析度高度：Plugin.Sys.GetScRY()。",
    "Plugin.Sys.SetCLB": "設置剪切板內容：Call Plugin.Sys.SetCLB(文字)。",
    "Plugin.Sys.GetCLB": "得到剪切板文字：Plugin.Sys.GetCLB()。",
    "Plugin.File.ReadFileEx": "讀取文本全部內容：Plugin.File.ReadFileEx(文件路徑)。",
    "Plugin.File.WriteFileEx": "附加寫入文本：Call Plugin.File.WriteFileEx(文件路徑,內容)。",
    "Plugin.File.IsFileExit": "判斷文件是否存在：Plugin.File.IsFileExit(文件路徑)（原版拼寫 Exit）。",
    "Plugin.File.ReadINI": "讀取 INI 設置值：Plugin.File.ReadINI(區段名,鍵名,INI文件路徑)。",
    "Plugin.File.WriteINI": "寫入 INI 設置值：Call Plugin.File.WriteINI(區段名,鍵名,內容,INI文件路徑)。",
    "Plugin.Encrypt.Md5String": "MD5 加密字串：Plugin.Encrypt.Md5String(字串)。",
    "Plugin.Encrypt.Md5File": "MD5 加密文件：Plugin.Encrypt.Md5File(文件路徑)。",
    "Plugin.Msg.Tips": "顯示提示訊息：Call Plugin.Msg.Tips(訊息內容)。",
    "Plugin.Msg.ShowScrTXT": "在螢幕上顯示提示文字：Call Plugin.Msg.ShowScrTXT(左,上,右,下,內容,文字顏色)。",
    "Plugin.Media.Beep": "蜂鳴器發聲：Call Plugin.Media.Beep(頻率,持續毫秒)。",
    "Plugin.Media.Play": "播放音訊文件：Call Plugin.Media.Play(音樂路徑)。",
    "Plugin.Pic.PrintScreen": "螢幕範圍截圖存檔：Call Plugin.Pic.PrintScreen(左,上,右,下,保存路徑)。",
    "Plugin.Memory.Read32Bit": "依位址讀取 32 位元數值：Plugin.Memory.Read32Bit(窗口句柄,記憶體位址)。",
    "Plugin.Memory.Find32Bit": "搜尋 32 位元資料並返回位址：Plugin.Memory.Find32Bit(窗口句柄,比對值,起始位址,結束位址,步長)。",
    "Plugin.Office.OpenXls": "開啟 Excel 文件：Call Plugin.Office.OpenXls(文件路徑)。",
    "Plugin.Office.ReadXls": "讀取 Excel 儲存格：Plugin.Office.ReadXls(工作表頁,行,列)。",
    "Plugin.Office.WriteXls": "寫入 Excel 儲存格：Call Plugin.Office.WriteXls(工作表頁,行,列,內容)。",
    "Plugin.Console.Open": "開啟控制台窗口：Call Plugin.Console.Open()。",
    "Plugin.Console.WriteLine": "向控制台寫入一行文字：Call Plugin.Console.WriteLine(文字)。",
    "Plugin.Console.ReadLine": "從控制台讀取一行文字：Plugin.Console.ReadLine()。",
    "Plugin.Net.IsOnline": "判斷網路是否連線：Plugin.Net.IsOnline()。",
    "Plugin.Web.Go": "開啟網址：Call Plugin.Web.Go(網址)（本復刻版以系統瀏覽器開啟）。",
}

def _generated_plugin_help():
    """由 PLUGIN_UI（plugin/*.ini 證據）產生全部 182 插件方法說明。"""
    try:
        import qm_plugins
        methods = qm_plugins.plugin_ui_methods()
    except Exception:
        return {}
    generated = {}
    for item in methods:
        params = [x for x in str(item.get("params") or "").split(",") if x]
        desc = str(item.get("desc") or "")
        for i, param in enumerate(params, 1):
            desc = desc.replace("$%d" % i, param)
        text = "%s（%s）：%s" % (item.get("name") or item["method"],
                                 item.get("category") or "",
                                 item.get("insert") or "")
        if desc and desc != item.get("name"):
            text += "\n說明：" + desc
        if item.get("return"):
            text += "\n返回：" + str(item["return"])
        generated["Plugin.%s.%s" % (item["plugin"], item["method"])] = text
    return generated


# 手寫 PLUGIN_HELP 優先，其餘 182 方法以 ini 產生說明補齊
PLUGIN_HELP = {**_generated_plugin_help(), **PLUGIN_HELP}


# 清單11：標準 VBS 函數/語句/對像/事件子程序說明。
# 證據：doc/command.xml「標準VBS命令」節點（desc/insertinfo/
# helpfile，如 Abs 函數 insertinfo="Abs(數值)" helpfile=
# vbs.vsfctAbs；數學14/字符串20/數組5/類型轉換10/時間日期19/
# 其他21，Replace/UBound/MsgBox 原已有 HELP 不重複）、
# 「語句」Const/Erase/Set、「對像」Dictionary/Drive/Err/File/
# FileSystemObject/Folder/TextStream、「事件子程序」
# OnScriptLoad/OnScriptExit/OnThreadExit 節點。
# 原 get_help 對這些名稱一律回空字串，編輯器全部命令底部幫助
# 只剩分類名、無格式/說明。格式照 command.xml insertinfo
# 參數名；中文說明依 VBScript 標準語意（原版 VBS 幫助為外部
# HTML，證據包內無全文），屬推定用語，不改執行行為。
VBS_HELP = {
    # 數學函數（command.xml 數學函數，helpfile vbs.vsfct*）
    "Abs": "格式：Abs(數值)\n解釋：返回數值的絕對值。",
    "Atn": "格式：Atn(數值)\n解釋：返回數值的反正切值（弧度）。",
    "Cos": "格式：Cos(數值)\n解釋：返回角度（弧度）的餘弦值。",
    "Exp": "格式：Exp(數值)\n解釋：返回 e 的數值次方。",
    "Fix": "格式：Fix(數值)\n解釋：返回數值的整數部分（向零截斷，負數與 Int 不同）。",
    "Int": "格式：Int(數值)\n解釋：返回不大於數值的最大整數。",
    "Log": "格式：Log(數值)\n解釋：返回數值的自然對數（數值須大於 0）。",
    "Oct": "格式：Oct(數值)\n解釋：返回數值的八進制字串。",
    "Sgn": "格式：Sgn(數值)\n解釋：返回數值的正負號（正數 1、零 0、負數 -1）。",
    "Sin": "格式：Sin(數值)\n解釋：返回角度（弧度）的正弦值。",
    "Rnd": "格式：Rnd(數值)\n解釋：返回 0 以上、1 以下的隨機數；參數可省略，配合 Randomize 換種子。",
    "Round": "格式：Round(數值)\n解釋：返回四捨五入（銀行家捨入）後的數值，可加小數位數參數。",
    "Sqr": "格式：Sqr(數值)\n解釋：返回數值的平方根（數值不可為負）。",
    "Tan": "格式：Tan(數值)\n解釋：返回角度（弧度）的正切值。",
    # 字符串函數（Replace 原已有 HELP）
    "Asc": "格式：Asc(字符串)\n解釋：返回字符串首字元的字元代碼。",
    "Chr": "格式：Chr(可以標識字符的數字)\n解釋：返回代碼對應的字元。",
    "Hex": "格式：Hex(表達式)\n解釋：返回表達式值的十六進制字串。",
    "InStr": "格式：InStr(接受搜索的字符串,要搜索的字符串)\n解釋：返回子字串首次出現的位置（1 起算，找不到返回 0）；可加起始位置與比較方式參數。",
    "InStrRev": "格式：InStrRev(接受搜索的字符串,要搜索的字符串)\n解釋：由尾端往前查找子字串，返回其位置（1 起算，找不到返回 0）。",
    "Join": "格式：Join(字符串數組)\n解釋：把陣列元素連接成一個字串，可加分隔符參數。",
    "LCase": "格式：LCase(字符串)\n解釋：返回轉為小寫的字串。",
    "Left": "格式：Left(字符串,要返回字符數)\n解釋：返回字串左側指定個數的字元。",
    "Len": "格式：Len(字符串)\n解釋：返回字串的字元個數。",
    "LTrim": "格式：LTrim(字符串)\n解釋：返回去除左側空白的字串。",
    "Mid": "格式：Mid(字符串,開始位置,返回字符數)\n解釋：由開始位置（1 起算）取指定個數的字元；返回字符數可省略（取到結尾）。",
    "Right": "格式：Right(字符串,要返回的字符數)\n解釋：返回字串右側指定個數的字元。",
    "RTrim": "格式：RTrim(字符串)\n解釋：返回去除右側空白的字串。",
    "Space": "格式：Space(需要的空格數)\n解釋：返回由指定個數空格組成的字串。",
    "StrComp": "格式：StrComp(字符串1,字符串2)\n解釋：比較兩字串，返回 -1/0/1；可加比較方式參數（0 二進位、1 文字）。",
    "StrReverse": "格式：StrReverse(字符串)\n解釋：返回字元順序反轉的字串。",
    "String": "格式：String(字符串長度,字符)\n解釋：返回由同一字元重複指定次數組成的字串。",
    "Trim": "格式：Trim(字符串)\n解釋：返回去除兩端空白的字串。",
    "UCase": "格式：UCase(字符串)\n解釋：返回轉為大寫的字串。",
    # 數組函數（UBound 原已有 HELP）
    "Array": "格式：Array(值1,值2,值3)\n解釋：以所列值建立陣列並返回。",
    "Filter": "格式：Filter(數組,要搜索的字符串)\n解釋：返回含（或加參數排除）指定子字串的元素所組成的陣列。",
    "LBound": "格式：LBound(數組變量)\n解釋：返回陣列指定維數的最小可用下標，可加維數參數。",
    "Split": "格式：Split(字符串,分隔符)\n解釋：依分隔符把字串分割為陣列並返回。",
    # 類型轉換函數
    "CBool": "格式：CBool(表達式)\n解釋：把表達式轉為布林值（非零為 True、零為 False）。",
    "CByte": "格式：CByte(表達式)\n解釋：把表達式轉為 Byte 型（0-255）。",
    "CCur": "格式：CCur(表達式)\n解釋：把表達式轉為貨幣型。",
    "CDate": "格式：CDate(日期表達式)\n解釋：把日期/時間表達式轉為日期型。",
    "CDbl": "格式：CDbl(表達式)\n解釋：把表達式轉為雙精度浮點數。",
    "CInt": "格式：CInt(表達式)\n解釋：把表達式轉為整數型（銀行家捨入）。",
    "CLng": "格式：CLng(表達式)\n解釋：把表達式轉為長整數型。",
    "CSng": "格式：CSng(表達式)\n解釋：把表達式轉為單精度浮點數。",
    "CStr": "格式：CStr(表達式)\n解釋：把表達式轉為字串。",
    "RGB": "格式：RGB(紅,綠,藍)\n解釋：以紅、綠、藍分量（0-255）合成顏色值。",
    # 時間日期函數
    "Date": "格式：Date\n解釋：返回目前系統日期。",
    "DateAdd": "格式：DateAdd(時間間隔,間隔的個數,時間)\n解釋：返回日期加減指定間隔後的日期；時間間隔如 \"d\" 日、\"m\" 月、\"yyyy\" 年。",
    "DateDiff": "格式：DateDiff(時間間隔,開始時間,結束時間)\n解釋：返回兩日期之間相差的間隔數。",
    "DatePart": "格式：DatePart(時間間隔,日期表達式)\n解釋：返回日期的指定部分（如年、月、日、時）。",
    "DateSerial": "格式：DateSerial(年,月,日)\n解釋：以年、月、日組合並返回日期。",
    "DateValue": "格式：DateValue(日期字符串表達式)\n解釋：把日期字串轉為日期值（只取日期部分）。",
    "Day": "格式：Day(日期表達式)\n解釋：返回日期的日（1-31）。",
    "Hour": "格式：Hour(時間表達式)\n解釋：返回時間的小時（0-23）。",
    "Minute": "格式：Minute(時間表達式)\n解釋：返回時間的分鐘（0-59）。",
    "Month": "格式：Month(日期表達式)\n解釋：返回日期的月份（1-12）。",
    "MonthName": "格式：MonthName(月份的數值)\n解釋：返回月份數值對應的月份名稱。",
    "Now": "格式：Now\n解釋：返回目前系統日期與時間。",
    "Second": "格式：Second(時間表達式)\n解釋：返回時間的秒（0-59）。",
    "Time": "格式：Time\n解釋：返回目前系統時間。",
    "TimeSerial": "格式：TimeSerial(小時,分鐘,秒)\n解釋：以時、分、秒組合並返回時間。",
    "TimeValue": "格式：TimeValue(時間表達式)\n解釋：把時間字串轉為時間值（只取時間部分）。",
    "Weekday": "格式：Weekday(日期表達式)\n解釋：返回日期為星期幾（1 星期日-7 星期六）。",
    "WeekdayName": "格式：WeekdayName(星期中某天的數值)\n解釋：返回星期數值對應的星期名稱。",
    "Year": "格式：Year(日期表達式)\n解釋：返回日期的年份。",
    # 其他函數（MsgBox 原已有 HELP）
    "CreateObject": "格式：CreateObject(應用程序名.對像類型)\n解釋：建立並返回 COM 物件，如 CreateObject(\"Scripting.Dictionary\")，須以 Set 賦值。",
    "Eval": "格式：Eval(表達式)\n解釋：求字串表達式的值並返回。",
    "FormatCurrency": "格式：FormatCurrency(表達式)\n解釋：把表達式格式化為貨幣字串。",
    "FormatDateTime": "格式：FormatDateTime(日期表達式)\n解釋：把日期格式化為字串，可加格式參數（0-4）。",
    "FormatNumber": "格式：FormatNumber(表達式)\n解釋：把表達式格式化為數字字串。",
    "FormatPercent": "格式：FormatPercent(表達式)\n解釋：把表達式格式化為百分比字串。",
    "GetObject": "格式：GetObject(對像路徑)\n解釋：取得檔案或已執行物件的參照，須以 Set 賦值。",
    "InputBox": "格式：變量名=InputBox(消息字符串,標題,預設值)\n解釋：彈出輸入框，返回使用者輸入的文字；標題與預設值可省略。",
    "IsArray": "格式：IsArray(變量)\n解釋：判斷變量是否為陣列，返回 True/False。",
    "IsDate": "格式：IsDate(日期)\n解釋：判斷表達式是否可轉為日期，返回 True/False。",
    "IsEmpty": "格式：IsEmpty(表達式)\n解釋：判斷變量是否未初始化（Empty），返回 True/False。",
    "IsNull": "格式：IsNull(表達式)\n解釋：判斷表達式是否為 Null，返回 True/False。",
    "IsNumeric": "格式：IsNumeric(表達式)\n解釋：判斷表達式是否可轉為數字，返回 True/False。",
    "IsObject": "格式：IsObject(表達式)\n解釋：判斷表達式是否為物件參照，返回 True/False。",
    "LoadPicture": "格式：LoadPicture(文件名稱)\n解釋：載入圖片檔案並返回圖片物件。",
    "ScriptEngine": "格式：ScriptEngine\n解釋：返回腳本引擎名稱字串。",
    "ScriptEngineBuildVersion": "格式：ScriptEngineBuildVersion\n解釋：返回腳本引擎的編譯版本號。",
    "ScriptEngineMajorVersion": "格式：ScriptEngineMajorVersion\n解釋：返回腳本引擎的主版本號。",
    "ScriptEngineMinorVersion": "格式：ScriptEngineMinorVersion\n解釋：返回腳本引擎的次版本號。",
    "TypeName": "格式：TypeName(變量)\n解釋：返回變量型別名稱字串（如 \"String\"、\"Long\"）。",
    "VarType": "格式：VarType(變量)\n解釋：返回變量型別代碼（如 8 字串、3 長整數）。",
    # 語句（command.xml 語句，helpfile vbs.vsstm*）
    "Const": "格式：Const 常數名=值\n解釋：宣告常數，宣告後不可再賦值。",
    "Erase": "格式：Erase 數組變量\n解釋：釋放陣列元素並回收記憶體（固定陣列清為 Empty）。",
    "Set": "格式：Set 變量=對像\n解釋：把物件參照賦給變量（物件賦值須用 Set）。",
    # 對像（command.xml 對像，helpfile vbs.vsobj*）
    "Dictionary": "對像：Dictionary\n解釋：鍵值對集合，以 CreateObject(\"Scripting.Dictionary\") 建立；常用 Add/Item/Exists/Keys/Items/Remove。",
    "Drive": "對像：Drive\n解釋：磁碟機物件，經 FileSystemObject.GetDrive 取得；屬性如 DriveLetter/TotalSize/FreeSpace/IsReady。",
    "Err": "對像：Err\n解釋：執行期錯誤物件；屬性 Number/Description/Source，方法 Clear/Raise，配合 On Error 使用。",
    "File": "對像：File\n解釋：檔案物件，經 FileSystemObject.GetFile 取得；屬性如 Name/Size/Path，方法 Copy/Move/Delete。",
    "FileSystemObject": "對像：FileSystemObject\n解釋：檔案系統物件，以 CreateObject(\"Scripting.FileSystemObject\") 建立；常用 OpenTextFile/CreateTextFile/FileExists/FolderExists。",
    "Folder": "對像：Folder\n解釋：資料夾物件，經 FileSystemObject.GetFolder 取得；屬性如 Name/Files/SubFolders，方法 Copy/Move/Delete。",
    "TextStream": "對像：TextStream\n解釋：文字串流物件，經 OpenTextFile/CreateTextFile 取得；方法 Read/ReadLine/Write/WriteLine/Close。",
    # 事件子程序（command.xml 事件子程序，helpfile qm.OnScript*）
    "OnScriptLoad": "格式：Sub OnScriptLoad()\n解釋：腳本載入完成時自動呼叫的事件子程序。",
    "OnScriptExit": "格式：Sub OnScriptExit()\n解釋：腳本停止時自動呼叫的事件子程序。",
    "OnThreadExit": "格式：Sub OnThreadExit()\n解釋：執行緒停止時自動呼叫的事件子程序。",
}

# 清單12：標準 VBS 方法/屬性/運算符/常數 + 界面事件控件說明。
# 證據：doc/command.xml「標準VBS命令」方法47（helpfile
# vbs.vsmth*）/屬性39（vbs.vspro*）/運算符17（vbs.vsopr*）/
# 常數13（vbs.vscon*，True/False 原已有 HELP 不重複）節點、
# 「界面事件」Form+基本控件16 節點（insertinfo 事件範本，
# GroupBox/Container/ProgressBar/BrowseBox 原 insertinfo 為空）。
# 清單11 明列此四分類待逐節點核對：原 get_help 對這些名稱
# 一律回空字串（或誤回同名插件方法說明，如 CopyFile/Size），
# 編輯器命令樹點選只剩分類名。中文說明依 VBScript 標準語意
# （原版 VBS 幫助為外部 HTML，證據包內無全文），屬推定用語；
# 常數值與 qm_engine.CONSTANTS 逐項核對一致（測試驗證）。
# 同名撞名者（插件方法/對像/函數）不覆蓋原說明，改附加於
# 原說明之後（見 _LOOKUP 合併邏輯），兩種語境都看得到。
VBS_METHOD_HELP = {
    "Add": "方法：Add（Dictionary）\n格式：字典.Add 鍵,值\n解釋：新增鍵值對；鍵已存在會出錯（Err 457）。",
    "AddFolders": "方法：AddFolders（Folders 集合）\n格式：Set 資料夾=父資料夾.SubFolders.AddFolders(名稱)\n解釋：在父資料夾下建立子資料夾並返回 Folder 物件。",
    "BuildPath": "方法：BuildPath（FileSystemObject）\n格式：路徑=檔案系統.BuildPath(路徑,名稱)\n解釋：把名稱接到路徑後（自動補分隔符），返回完整路徑字串。",
    "Clear": "方法：Clear（Err）\n格式：Err.Clear\n解釋：清除 Err 物件的錯誤資訊（Number 歸 0）。",
    "Close": "方法：Close（TextStream）\n格式：串流.Close\n解釋：關閉已開啟的文字串流，寫入內容落盤。",
    "Copy": "方法：Copy（File/Folder）\n格式：物件.Copy 目的路徑[,覆寫]\n解釋：複製檔案或資料夾到目的路徑；覆寫預設 True。",
    "CopyFile": "方法：CopyFile（FileSystemObject）\n格式：檔案系統.CopyFile 來源,目的[,覆寫]\n解釋：複製檔案（來源可含萬用字元）；覆寫預設 True。",
    "CopyFolder": "方法：CopyFolder（FileSystemObject）\n格式：檔案系統.CopyFolder 來源,目的[,覆寫]\n解釋：複製資料夾及其內容；覆寫預設 True。",
    "CreateFolder": "方法：CreateFolder（FileSystemObject）\n格式：Set 資料夾=檔案系統.CreateFolder(路徑)\n解釋：建立資料夾並返回 Folder 物件；已存在會出錯（Err 58）。",
    "CreateTextFile": "方法：CreateTextFile（FileSystemObject/Folder）\n格式：Set 串流=檔案系統.CreateTextFile(檔名[,覆寫])\n解釋：建立文字檔並返回可寫入的 TextStream；覆寫預設 True。",
    "Delete": "方法：Delete（File/Folder）\n格式：物件.Delete [強制]\n解釋：刪除檔案或資料夾；強制=True 時連唯讀檔一併刪除。",
    "DeleteFile": "方法：DeleteFile（FileSystemObject）\n格式：檔案系統.DeleteFile 路徑[,強制]\n解釋：刪除檔案（可含萬用字元）；檔案不存在會出錯（Err 53）。",
    "DeleteFolder": "方法：DeleteFolder（FileSystemObject）\n格式：檔案系統.DeleteFolder 路徑[,強制]\n解釋：刪除資料夾及其內容；資料夾不存在會出錯（Err 76）。",
    "DriveExists": "方法：DriveExists（FileSystemObject）\n格式：真假=檔案系統.DriveExists(磁碟機代號)\n解釋：判斷磁碟機是否存在，返回 True/False。",
    "Execute": "方法：Execute（RegExp）\n格式：Set 結果集=正則.Execute(字串)\n解釋：以 Pattern 搜尋字串，返回 Matches 集合（Count/Item/Value）。",
    "Exists": "方法：Exists（Dictionary）\n格式：真假=字典.Exists(鍵)\n解釋：判斷鍵是否存在於字典，返回 True/False。",
    "FileExists": "方法：FileExists（FileSystemObject）\n格式：真假=檔案系統.FileExists(路徑)\n解釋：判斷檔案是否存在，返回 True/False。",
    "FolderExists": "方法：FolderExists（FileSystemObject）\n格式：真假=檔案系統.FolderExists(路徑)\n解釋：判斷資料夾是否存在，返回 True/False。",
    "GetAbsolutePathName": "方法：GetAbsolutePathName（FileSystemObject）\n格式：路徑=檔案系統.GetAbsolutePathName(相對路徑)\n解釋：把相對路徑轉為絕對路徑字串返回。",
    "GetBaseName": "方法：GetBaseName（FileSystemObject）\n格式：名稱=檔案系統.GetBaseName(路徑)\n解釋：返回不含副檔名的檔案主名。",
    "GetDrive": "方法：GetDrive（FileSystemObject）\n格式：Set 磁碟=檔案系統.GetDrive(磁碟機代號)\n解釋：返回指定磁碟機的 Drive 物件。",
    "GetDriveName": "方法：GetDriveName（FileSystemObject）\n格式：代號=檔案系統.GetDriveName(路徑)\n解釋：返回路徑的磁碟機代號（如 \"C:\"）。",
    "GetExtensionName": "方法：GetExtensionName（FileSystemObject）\n格式：副檔名=檔案系統.GetExtensionName(路徑)\n解釋：返回檔案副檔名（不含點）。",
    "GetFile": "方法：GetFile（FileSystemObject）\n格式：Set 檔案=檔案系統.GetFile(路徑)\n解釋：返回 File 物件；檔案不存在會出錯（Err 53）。",
    "GetFileName": "方法：GetFileName（FileSystemObject）\n格式：檔名=檔案系統.GetFileName(路徑)\n解釋：返回路徑最後一段的檔案（或資料夾）名稱。",
    "GetFolder": "方法：GetFolder（FileSystemObject）\n格式：Set 資料夾=檔案系統.GetFolder(路徑)\n解釋：返回 Folder 物件；資料夾不存在會出錯（Err 76）。",
    "GetParentFolderName": "方法：GetParentFolderName（FileSystemObject）\n格式：父路徑=檔案系統.GetParentFolderName(路徑)\n解釋：返回上一層資料夾的路徑字串。",
    "GetSpecialFolder": "方法：GetSpecialFolder（FileSystemObject）\n格式：Set 資料夾=檔案系統.GetSpecialFolder(模式)\n解釋：返回特殊資料夾：0 WindowsFolder、1 SystemFolder、2 TemporaryFolder。",
    "GetTempName": "方法：GetTempName（FileSystemObject）\n格式：檔名=檔案系統.GetTempName()\n解釋：返回隨機產生的暫存檔名（不實際建檔）。",
    "Items": "方法：Items（Dictionary）\n格式：陣列=字典.Items\n解釋：返回字典所有值組成的陣列。",
    "Keys": "方法：Keys（Dictionary）\n格式：陣列=字典.Keys\n解釋：返回字典所有鍵組成的陣列。",
    "Move": "方法：Move（File/Folder）\n格式：物件.Move 目的路徑\n解釋：移動檔案或資料夾到目的路徑，物件路徑隨之更新。",
    "MoveFile": "方法：MoveFile（FileSystemObject）\n格式：檔案系統.MoveFile 來源,目的\n解釋：移動檔案；目的已存在會出錯（Err 58）。",
    "MoveFolder": "方法：MoveFolder（FileSystemObject）\n格式：檔案系統.MoveFolder 來源,目的\n解釋：移動資料夾及其內容。",
    "OpenAsTextStream": "方法：OpenAsTextStream（File）\n格式：Set 串流=檔案.OpenAsTextStream([模式])\n解釋：以文字串流開啟檔案：1 讀（ForReading）、2 寫、8 附加。",
    "OpenTextFile": "方法：OpenTextFile（FileSystemObject）\n格式：Set 串流=檔案系統.OpenTextFile(檔名[,模式[,建立]])\n解釋：開啟文字檔返回 TextStream：1 讀、2 寫、8 附加；建立=True 時不存在先建檔。",
    "Raise": "方法：Raise（Err）\n格式：Err.Raise 編號[,來源[,說明[,說明檔[,內容編號]]]]\n解釋：主動引發執行期錯誤，配合 On Error 處理。",
    "Read": "方法：Read（TextStream）\n格式：文字=串流.Read(字元數)\n解釋：由目前位置讀取指定字元數並返回。",
    "ReadAll": "方法：ReadAll（TextStream）\n格式：文字=串流.ReadAll\n解釋：讀取串流剩餘全部內容並返回。",
    "ReadLine": "方法：ReadLine（TextStream）\n格式：文字=串流.ReadLine\n解釋：讀取一整行（不含換行符）並返回。",
    "Remove": "方法：Remove（Dictionary）\n格式：字典.Remove 鍵\n解釋：刪除指定鍵；鍵不存在會出錯。",
    "RemoveAll": "方法：RemoveAll（Dictionary）\n格式：字典.RemoveAll\n解釋：清空字典全部鍵值對。",
    "Skip": "方法：Skip（TextStream）\n格式：串流.Skip 字元數\n解釋：讀取時跳過指定字元數。",
    "SkipLine": "方法：SkipLine（TextStream）\n格式：串流.SkipLine\n解釋：讀取時跳過一整行。",
    "Write": "方法：Write（TextStream）\n格式：串流.Write 文字\n解釋：寫入文字（不加換行）。",
    "WriteBlankLines": "方法：WriteBlankLines（TextStream）\n格式：串流.WriteBlankLines 行數\n解釋：寫入指定行數的空行。",
    "WriteLine": "方法：WriteLine（TextStream）\n格式：串流.WriteLine [文字]\n解釋：寫入一行文字並加換行；省略文字只寫換行。",
}

VBS_PROPERTY_HELP = {
    "Attributes": "屬性：Attributes（File/Folder）\n解釋：檔案屬性位元組合（FileAttributes 常數，如 1 唯讀、16 資料夾）；唯讀位元可寫。",
    "AtEndOfLine": "屬性：AtEndOfLine（TextStream）\n解釋：讀取位置是否已到行尾，返回 True/False。",
    "AtEndOfStream": "屬性：AtEndOfStream（TextStream）\n解釋：讀取位置是否已到串流結尾，返回 True/False。",
    "AvailableSpace": "屬性：AvailableSpace（Drive）\n解釋：磁碟機可用空間（位元組，計入配額）。",
    "Column": "屬性：Column（TextStream）\n解釋：目前讀寫位置的欄號（1 起算）。",
    "CompareMode": "屬性：CompareMode（Dictionary）\n解釋：鍵比較方式：0 二進位（分大小寫）、1 文字（不分大小寫）；有資料後不可變更。",
    "Count": "屬性：Count（Dictionary/集合）\n解釋：字典鍵值對個數，或 Files/SubFolders/Drives 集合元素個數。",
    "DateCreated": "屬性：DateCreated（File/Folder）\n解釋：建立日期時間。",
    "DateLastAccessed": "屬性：DateLastAccessed（File/Folder）\n解釋：最後存取日期時間。",
    "DateLastModified": "屬性：DateLastModified（File/Folder）\n解釋：最後修改日期時間。",
    "Description": "屬性：Description（Err）\n解釋：錯誤說明文字。",
    "Drive": "屬性：Drive（File/Folder）\n解釋：檔案或資料夾所在磁碟機的 Drive 物件。",
    "DriveLetter": "屬性：DriveLetter（Drive）\n解釋：磁碟機代號字母（如 \"C\"）。",
    "Drives": "屬性：Drives（FileSystemObject）\n解釋：全部磁碟機組成的 Drives 集合（Count/For Each）。",
    "DriveType": "屬性：DriveType（Drive）\n解釋：磁碟機類型（DriveType 常數：1 Removable、2 Fixed、3 Remote、4 CDRom、5 RamDisk）。",
    "Files": "屬性：Files（Folder）\n解釋：資料夾內全部檔案組成的 Files 集合（Count/Item/For Each）。",
    "FileSystem": "屬性：FileSystem（Drive）\n解釋：檔案系統名稱（如 NTFS/FAT32）。",
    "FreeSpace": "屬性：FreeSpace（Drive）\n解釋：磁碟機剩餘空間（位元組）。",
    "HelpContext": "屬性：HelpContext（Err）\n解釋：錯誤說明主題的內容編號。",
    "HelpFile": "屬性：HelpFile（Err）\n解釋：錯誤說明檔路徑。",
    "IsReady": "屬性：IsReady（Drive）\n解釋：磁碟機是否就緒（已插入媒體），返回 True/False。",
    "IsRootFolder": "屬性：IsRootFolder（Folder）\n解釋：是否為根資料夾，返回 True/False。",
    "Item": "屬性：Item（Dictionary/集合）\n格式：值=字典.Item(鍵)\n解釋：依鍵取得（或設定）字典值，讀不存在的鍵會自動新增 Empty；集合以名稱取元素。",
    "Line": "屬性：Line（TextStream）\n解釋：目前讀寫位置的行號（1 起算）。",
    "Name": "屬性：Name（File/Folder）\n解釋：檔案或資料夾名稱（不含路徑），可寫入改名。",
    "Number": "屬性：Number（Err）\n解釋：錯誤編號（0 表示無錯誤）。",
    "ParentFolder": "屬性：ParentFolder（File/Folder）\n解釋：上一層 Folder 物件；根資料夾返回 Nothing。",
    "Path": "屬性：Path（File/Folder/Drive）\n解釋：完整路徑字串。",
    "RootFolder": "屬性：RootFolder（Drive）\n解釋：磁碟機根資料夾的 Folder 物件。",
    "SerialNumber": "屬性：SerialNumber（Drive）\n解釋：磁碟序號（十進制）。",
    "ShareName": "屬性：ShareName（Drive）\n解釋：網路磁碟機的共用名稱，本機磁碟返回空字串。",
    "ShortName": "屬性：ShortName（File/Folder）\n解釋：8.3 短檔名；非 Windows 無短名，返回原名稱（降級）。",
    "ShortPath": "屬性：ShortPath（File/Folder）\n解釋：8.3 短路徑；非 Windows 無短名，返回原路徑（降級）。",
    "Size": "屬性：Size（File/Folder）\n解釋：檔案大小（位元組）；資料夾為其內全部檔案總大小。",
    "Source": "屬性：Source（Err）\n解釋：引發錯誤的物件或應用程式名稱。",
    "SubFolders": "屬性：SubFolders（Folder）\n解釋：子資料夾組成的 Folders 集合（Count/Item/AddFolders/For Each）。",
    "TotalSize": "屬性：TotalSize（Drive）\n解釋：磁碟機總容量（位元組）。",
    "Type": "屬性：Type（File/Folder）\n解釋：檔案類型說明；資料夾返回「資料夾」。",
    "VolumeName": "屬性：VolumeName（Drive）\n解釋：磁碟標籤名稱，可寫入設定。",
}

VBS_OPERATOR_HELP = {
    "加法運算符": "運算符：加法 (+)\n格式：表達式1 + 表達式2\n解釋：兩數相加；日期加天數亦可。",
    "And": "運算符：And\n格式：表達式1 And 表達式2\n解釋：邏輯與（兩者皆真才真）；數值時作位元 AND。不短路，兩邊都求值。",
    "連接運算符": "運算符：連接 (&)\n格式：表達式1 & 表達式2\n解釋：把兩邊轉為字串後連接。",
    "除法運算符": "運算符：除法 (/)\n格式：表達式1 / 表達式2\n解釋：浮點除法；除以零出錯（Err 11）。",
    "Eqv": "運算符：Eqv\n格式：表達式1 Eqv 表達式2\n解釋：邏輯等價（兩者相同才真）；數值時作位元等價。",
    "求冪運算符": "運算符：求冪 (^)\n格式：數值 ^ 指數\n解釋：乘冪運算，優先級最高。",
    "Imp": "運算符：Imp\n格式：表達式1 Imp 表達式2\n解釋：邏輯蘊含（前真後假才假，其餘皆真）；數值時作位元蘊含。",
    "整數除法運算符": "運算符：整數除法 (\\)\n格式：表達式1 \\ 表達式2\n解釋：整數除法，結果截斷為整數。",
    "Is": "運算符：Is\n格式：物件1 Is 物件2\n解釋：判斷兩物件變量是否參照同一物件，返回 True/False。",
    "Mod": "運算符：Mod\n格式：表達式1 Mod 表達式2\n解釋：取餘數，結果正負號同被除數。",
    "乘法運算符": "運算符：乘法 (*)\n格式：表達式1 * 表達式2\n解釋：兩數相乘。",
    "求負運算符": "運算符：求負 (-)\n格式：-表達式\n解釋：取負值（一元運算）。",
    "Not": "運算符：Not\n格式：Not 表達式\n解釋：邏輯非；數值時作位元反轉。",
    "Or": "運算符：Or\n格式：表達式1 Or 表達式2\n解釋：邏輯或（任一為真即真）；數值時作位元 OR。不短路，兩邊都求值。",
    "運算符優先級": "運算符：優先級\n解釋：由高到低：^、求負、* 與 /、\\、Mod、+ 與 -、&、比較（= <> < > <= >= Is）、Not、And、Or、Xor、Eqv、Imp；同級由左至右，括號可改順序。",
    "減法運算符": "運算符：減法 (-)\n格式：表達式1 - 表達式2\n解釋：兩數相減；日期相減得天數差。",
    "Xor": "運算符：Xor\n格式：表達式1 Xor 表達式2\n解釋：邏輯互斥或（兩者不同才真）；數值時作位元 XOR。",
}

VBS_CONSTANT_HELP = {
    "顏色常數": "常數：顏色常數\n解釋：vbBlack=0、vbRed=255、vbGreen=65280、vbYellow=65535、vbBlue=16711680、vbMagenta=16711935、vbCyan=16776960、vbWhite=16777215（BGR 排列）。",
    "比較常數": "常數：比較常數\n解釋：vbBinaryCompare=0（二進位，分大小寫）、vbTextCompare=1（文字，不分大小寫）、vbDatabaseCompare=2；用於 InStr/StrComp/Filter 等。",
    "日期和時間常數": "常數：日期和時間常數\n解釋：vbSunday=1、vbMonday=2、vbTuesday=3、vbWednesday=4、vbThursday=5、vbFriday=6、vbSaturday=7；vbUseSystem=0、vbUseSystemDayOfWeek=0、vbFirstJan1=1、vbFirstFourDays=2、vbFirstFullWeek=3；vbJanuary=1 至 vbDecember=12。",
    "日期格式常數": "常數：日期格式常數\n解釋：vbGeneralDate=0、vbLongDate=1、vbShortDate=2、vbLongTime=3、vbShortTime=4；用於 FormatDateTime 第二參數。",
    "DriveType": "常數：DriveType 常數\n解釋：Unknown=0、Removable=1、Fixed=2、Remote=3、CDRom=4、RamDisk=5；與 Drive.DriveType 屬性對照。",
    "FileAttributes": "常數：FileAttributes 常數\n解釋：Normal=0、ReadOnly=1、Hidden=2、System=4、Volume=8、Directory=16、Archive=32、Alias=64、Compressed=2048；與 Attributes 屬性位元對照。",
    "文件輸入/輸出常數": "常數：文件輸入/輸出常數\n解釋：ForReading=1（讀）、ForWriting=2（寫）、ForAppending=8（附加）；用於 OpenTextFile/OpenAsTextStream 模式。",
    "其他常數": "常數：其他常數\n解釋：vbObjectError=-2147221504（自訂錯誤編號基準，Err.Raise vbObjectError+編號）；vbTrue=-1、vbFalse=0。",
    "MsgBox": "常數：MsgBox 常數\n解釋：按鈕 vbOKOnly=0、vbOKCancel=1、vbAbortRetryIgnore=2、vbYesNoCancel=3、vbYesNo=4、vbRetryCancel=5；圖示 vbCritical=16、vbQuestion=32、vbExclamation=48、vbInformation=64；預設鈕 vbDefaultButton1=0、2=256、3=512、4=768；vbApplicationModal=0、vbSystemModal=4096、vbMsgBoxHelpButton=16384、vbMsgBoxSetForeground=65536、vbMsgBoxRight=524288、vbMsgBoxRtlReading=1048576；返回值 vbOK=1、vbCancel=2、vbAbort=3、vbRetry=4、vbIgnore=5、vbYes=6、vbNo=7。",
    "SpecialFolder": "常數：SpecialFolder 常數\n解釋：WindowsFolder=0、SystemFolder=1、TemporaryFolder=2；用於 GetSpecialFolder 模式。",
    "字符串常數": "常數：字符串常數\n解釋：vbCr（回車）、vbLf（換行）、vbCrLf（回車換行）、vbNewLine（平台換行）、vbTab（定位）、vbBack（退格）、vbFormFeed（換頁）、vbVerticalTab（垂直定位）、vbNullChar（空字元）、vbNullString（空字串指標）。",
    "Tristate": "常數：Tristate 常數\n解釋：vbTristateTrue=-1、vbTristateFalse=0、vbTristateUseDefault=-2（亦可寫 TristateTrue/TristateFalse/TristateUseDefault）；用於 FormatNumber 等格式函數的開關參數。",
    "VarType": "常數：VarType 常數\n解釋：vbEmpty=0、vbNull=1、vbInteger=2、vbLong=3、vbSingle=4、vbDouble=5、vbCurrency=6、vbDate=7、vbString=8、vbObject=9、vbError=10、vbBoolean=11、vbVariant=12、vbDataObject=13、vbDecimal=14、vbByte=17、vbArray=8192（與其他值相加表示陣列）；與 VarType 函數返回值對照。",
}

# 界面事件控件：command.xml 界面事件節點 insertinfo 事件範本；
# whatsnew.txt 9.50 新增滑塊/進度條/列表框/熱鍵/瀏覽框控件。
QUI_HELP = {
    "Form": "控件：Form 窗體\n格式：Event Form1.Load\n解釋：自定義界面窗體；Load 事件於窗體載入時觸發。",
    "Label": "控件：Label 標籤\n格式：Event Form1.Label1.Click\n解釋：顯示靜態文字；Click 事件於標籤被點擊時觸發。",
    "InputBox": "控件：InputBox 輸入框\n格式：Event Form1.InputBox1.Change\n解釋：文字輸入框；Change 事件於文本內容被修改時觸發，Text 屬性讀寫內容。",
    "Button": "控件：Button 按鈕\n格式：Event Form1.Button1.Click\n解釋：命令按鈕；Click 事件於按鈕被點擊時觸發。",
    "OptionBox": "控件：OptionBox 單選框\n格式：Event Form1.OptionBox1.Click\n解釋：同組互斥的單選項；Click 事件於被點擊時觸發，Value 表示選中狀態。",
    "CheckBox": "控件：CheckBox 多選框\n格式：Event Form1.CheckBox1.Click\n解釋：可獨立勾選的核取方塊；Click 事件於被點擊時觸發，Value 表示勾選狀態。",
    "GroupBox": "控件：GroupBox 組合框\n解釋：分組框線容器，包住相關控件；command.xml 此節點無事件範本（insertinfo 為空）。",
    "PictureBox": "控件：PictureBox 圖像\n格式：Event Form1.PictureBox1.Click\n解釋：顯示圖片；Click 事件於圖像被點擊時觸發。",
    "ComboBox": "控件：ComboBox 下拉框\n格式：Event Form1.ComboBox1.SelectChange\n解釋：下拉選單；SelectChange 事件於下拉內容被選擇時觸發，ListIndex 為選中索引。",
    "TabControl": "控件：TabControl 選項卡\n格式：Event Form1.TabControl1.SelectChange\n解釋：分頁選項卡容器；SelectChange 事件於選項被選擇時觸發。",
    "Container": "控件：Container 容器\n解釋：容器控件，包住其他控件整體移動/顯示；command.xml 此節點無事件範本（insertinfo 為空）。",
    "Timer": "控件：Timer 定時器\n格式：Event Form1.Timer1.Timer\n解釋：依定時週期（Interval 毫秒）觸發 Timer 事件。",
    "Slider": "控件：Slider 滑塊\n格式：Event Form1.Slider1.Slide\n解釋：滑動調整數值（9.50 新增）；Slide 事件於滑塊位置被鼠標拖動時觸發，Value 為目前值。",
    "ProgressBar": "控件：ProgressBar 進度條\n解釋：顯示進度（9.50 新增），Value 設定目前進度；command.xml 此節點無事件範本（insertinfo 為空）。",
    "ListBox": "控件：ListBox 列表框\n格式：Event Form1.ListBox1.DblClick\n解釋：列表選項（9.50 新增）；DblClick 事件於內容被鼠標雙擊時觸發，ListIndex 為選中索引。",
    "Hotkey": "控件：Hotkey 熱鍵\n格式：Event Form1.Hotkey1.Hotkey\n解釋：熱鍵擷取框（9.50 新增）；Hotkey 事件於熱鍵註冊成功並被按下時觸發。",
    "BrowseBox": "控件：BrowseBox 瀏覽框\n解釋：檔案/資料夾路徑瀏覽選擇框（9.50 新增）；command.xml 此節點無事件範本（insertinfo 為空）。",
}

# 清單13：lib 命令庫函數說明（49項）。證據：lib/*.qml
# 11 檔 Function/Sub 宣告、參數名與檔內例子/註解（Big5）；
# 原 get_help 對命令樹「我的命令庫」49 葉一律回空字串。
# 格式照 qm_commands.BUILTIN_LIB_FUNCTIONS 插入形式
# （Function 賦值、Sub Call）；解釋依 qml 實作與例子，
# 無例子者依函數名與實作敘述，屬【推定】用語。
LIB_HELP = {
    'Lib.API.查找窗口句柄': '命令庫：Lib.API.查找窗口句柄（API.qml）\n格式：變量名=Lib.API.查找窗口句柄(窗口類名,窗口標題)\n解釋：以 FindWindow 依類名/標題查找窗口句柄並返回；類名或標題傳 0 表示該項不限（例子：MsgBox lib.API.查找窗口句柄("notepad",0)）。',
    'Lib.API.激活窗口並置前': '命令庫：Lib.API.激活窗口並置前（API.qml）\n格式：Call Lib.API.激活窗口並置前(窗口句柄)\n解釋：句柄非 0 時 ShowWindow(SW_SHOWNORMAL=1) 顯示並 SetForegroundWindow 置前激活。',
    'Lib.API.設置窗口透明度': '命令庫：Lib.API.設置窗口透明度（API.qml）\n格式：Call Lib.API.設置窗口透明度(窗口句柄,透明度)\n解釋：透明度 0~255；加 WS_EX_LAYERED 後以 SetLayeredWindowAttributes(LWA_ALPHA) 設定（例子透明度 100）。',
    'Lib.API.設置窗口鼠標穿透': '命令庫：Lib.API.設置窗口鼠標穿透（API.qml）\n格式：Call Lib.API.設置窗口鼠標穿透(窗口句柄)\n解釋：加 WS_EX_LAYERED|WS_EX_TRANSPARENT，鼠標點擊穿透該窗口。',
    'Lib.API.取消窗口設置': '命令庫：Lib.API.取消窗口設置（API.qml）\n格式：Call Lib.API.取消窗口設置(窗口句柄,模式)\n解釋：模式 0 一般窗體：擴展樣式清 0；模式 1 UpdateLayeredWindow 畫窗體：只保留 WS_EX_LAYERED。',
    'Lib.API.運行程序': '命令庫：Lib.API.運行程序（API.qml）\n格式：Call Lib.API.運行程序(程序路徑)\n解釋：拆出目錄與檔名後 ShellExecute open 運行（例子 Lib.API.運行程序("E:\\\\網絡遊戲\\\\S三國策6\\\\GLSGC.exe")）。',
    'Lib.圖像.查找屏幕圖片數量': '命令庫：Lib.圖像.查找屏幕圖片數量（圖像.qml）\n格式：變量名=Lib.圖像.查找屏幕圖片數量(左坐標,上坐標,右坐標,下坐標,圖片路徑,相似度)\n解釋：在區域內反覆 FindPic 計數並返回圖片數量（例子 0,0,800,300,"C:\\\\圖標.bmp",0.9）。',
    'Lib.圖像.無限屏幕截圖': '命令庫：Lib.圖像.無限屏幕截圖（圖像.qml）\n格式：Call Lib.圖像.無限屏幕截圖(左坐標,上坐標,右坐標,下坐標,保存圖片路徑,文件格式)\n解釋：以年月日時分秒組檔名，Plugin.Pic.PrintScreen 截圖存到保存路徑（例子 "C:\\\\","bmp"）。',
    'Lib.文件.讀取指定行文本內容': '命令庫：Lib.文件.讀取指定行文本內容（文件.qml）\n格式：變量名=Lib.文件.讀取指定行文本內容(文本路徑,行數)\n解釋：FSO 讀第 N 行返回；行數溢出返回「溢出！」，文件不存在返回「文件不存在！」（例子 "C:\\\\Log.txt",3）。',
    'Lib.文件.刪除指定行文本內容': '命令庫：Lib.文件.刪除指定行文本內容（文件.qml）\n格式：Call Lib.文件.刪除指定行文本內容(文本路徑,行數)\n解釋：逐行重寫文本、跳過指定行；行數=0 時每一行都跳過（照 qml 原邏輯）。',
    'Lib.文件.替換指定行文本內容': '命令庫：Lib.文件.替換指定行文本內容（文件.qml）\n格式：Call Lib.文件.替換指定行文本內容(文本路徑,文本內容,行數)\n解釋：逐行重寫，指定行換成文本內容；行數=0 時每一行都替換（照 qml 原邏輯）。',
    'Lib.文件.插入文本內容到指定行': '命令庫：Lib.文件.插入文本內容到指定行（文件.qml）\n格式：Call Lib.文件.插入文本內容到指定行(文本路徑,文本內容,行數)\n解釋：逐行重寫並在指定行之後插入文本內容一行；行數=0 時每行後都插入（照 qml 原邏輯）。',
    'Lib.文件.遍歷指定目錄下所有文件名': '命令庫：Lib.文件.遍歷指定目錄下所有文件名（文件.qml）\n格式：變量名=Lib.文件.遍歷指定目錄下所有文件名(文件夾路徑)\n解釋：返回存每一個文件名的數組（Split 以逗號切分，末尾多一空元素，UBound-1 為最後一項）。',
    'Lib.文件.遍歷指定目錄下所有文件夾名': '命令庫：Lib.文件.遍歷指定目錄下所有文件夾名（文件.qml）\n格式：變量名=Lib.文件.遍歷指定目錄下所有文件夾名(文件夾路徑)\n解釋：返回存每一個子文件夾名的數組（Split 以逗號切分，末尾多一空元素）。',
    'Lib.文件.判斷文件夾是否存在': '命令庫：Lib.文件.判斷文件夾是否存在（文件.qml）\n格式：變量名=Lib.文件.判斷文件夾是否存在(文件夾路徑)\n解釋：返回 FSO FolderExists 結果 True/False（例子 "c:\\\\WINDOWS"）。',
    'Lib.測試.移動': '命令庫：Lib.測試.移動（測試.qml）\n格式：Call Lib.測試.移動(a,b)\n解釋：MoveTo a,b、Delay 1000 後再 Call lib.測試.Yidong(500,200)（測試庫範例）。',
    'Lib.測試.Yidong': '命令庫：Lib.測試.Yidong（測試.qml）\n格式：Call Lib.測試.Yidong(a,b)\n解釋：MoveTo a,b（移動的英文名版，測試庫範例）。',
    'Lib.測試.連接': '命令庫：Lib.測試.連接（測試.qml）\n格式：Call Lib.測試.連接(a,b)\n解釋：MsgBox a & "   " & b 彈框顯示兩參數連接（測試庫範例）。',
    'Lib.測試.加法': '命令庫：Lib.測試.加法（測試.qml）\n格式：變量名=Lib.測試.加法(a,b)\n解釋：返回 a+b（測試庫範例）。',
    'Lib.測試.彈出窗口': '命令庫：Lib.測試.彈出窗口（測試.qml）\n格式：Call Lib.測試.彈出窗口()\n解釋：Call Lib.窗口.彈出對話框("彈出窗口a",9000,"這是在窗口庫中實現的",0) 跨庫調用範例。',
    'Lib.窗口.得到鼠標在窗口上位置': '命令庫：Lib.窗口.得到鼠標在窗口上位置（窗口.qml）\n格式：變量名=Lib.窗口.得到鼠標在窗口上位置()\n解釋：Plugin.Window.MousePoint 取鼠標下句柄、GetCursorPos 減 GetClientRect 左上，返回 "x|y" 相對坐標。',
    'Lib.窗口.彈出對話框': '命令庫：Lib.窗口.彈出對話框（窗口.qml）\n格式：變量名=Lib.窗口.彈出對話框(提示內容,等待時間,提示標題,顯示樣式)\n解釋：WScript.Shell Popup 彈框，返回 CInt(按鈕結果)；等待時間 0 不自動關閉（例子樣式 68）。',
    'Lib.算法.結構數組排序': '命令庫：Lib.算法.結構數組排序（算法.qml）\n格式：變量名=Lib.算法.結構數組排序(數組,返回類型)\n解釋：數組元素格式「數字大小=值」（如 "100=A"），依數字排序後依返回類型返回。',
    'Lib.算法.提取字串符中所有數字': '命令庫：Lib.算法.提取字串符中所有數字（算法.qml）\n格式：變量名=Lib.算法.提取字串符中所有數字(字符串)\n解釋：提取字符串中所有數字字元連成一串返回（例子 "dfghhj12dsfg3..."）。',
    'Lib.算法.提取漢字拼音首字母': '命令庫：Lib.算法.提取漢字拼音首字母（算法.qml）\n格式：變量名=Lib.算法.提取漢字拼音首字母(中文漢字)\n解釋：返回每個漢字拼音首字母串（例子 "我是一隻魚！"）。',
    'Lib.算法.中文漢字轉拼音': '命令庫：Lib.算法.中文漢字轉拼音（算法.qml）\n格式：變量名=Lib.算法.中文漢字轉拼音(中文漢字)\n解釋：返回漢字轉拼音串（例子 "我是一隻魚！"）。',
    'Lib.算法.隨機字符串': '命令庫：Lib.算法.隨機字符串（算法.qml）\n格式：變量名=Lib.算法.隨機字符串(位數)\n解釋：返回指定位數隨機字符串（例子 16 位）。',
    'Lib.算法.隨機數字串': '命令庫：Lib.算法.隨機數字串（算法.qml）\n格式：變量名=Lib.算法.隨機數字串(位數)\n解釋：返回指定位數隨機數字串（例子 16 位）。',
    'Lib.算法.隨機取姓名': '命令庫：Lib.算法.隨機取姓名（算法.qml）\n格式：變量名=Lib.算法.隨機取姓名()\n解釋：隨機返回一個姓名。',
    'Lib.算法.得到字符串中字母的數量': '命令庫：Lib.算法.得到字符串中字母的數量（算法.qml）\n格式：變量名=Lib.算法.得到字符串中字母的數量(字符串)\n解釋：以 RegExp Pattern "([a-z]{1})" 計小寫字母個數返回（照 qml 原邏輯，只計小寫）。',
    'Lib.算法.十六進制轉十進制': '命令庫：Lib.算法.十六進制轉十進制（算法.qml）\n格式：變量名=Lib.算法.十六進制轉十進制(十六進制字符串)\n解釋：十六進制字符串轉十進制數返回（例子 "FFFFFF"）。',
    'Lib.算法.乘法表生成器': '命令庫：Lib.算法.乘法表生成器（算法.qml）\n格式：Call Lib.算法.乘法表生成器()\n解釋：生成乘法表（Call lib.算法.乘法表生成器()）。',
    'Lib.算法.洗牌': '命令庫：Lib.算法.洗牌（算法.qml）\n格式：變量名=Lib.算法.洗牌(字符串內容)\n解釋：打亂一句內容順序後返回（qml 說明原文；例子 "123啊456"）。',
    'Lib.算法.判斷是否在一條直線上': '命令庫：Lib.算法.判斷是否在一條直線上（算法.qml）\n格式：變量名=Lib.算法.判斷是否在一條直線上(起點x坐標,起點y坐標,終點x坐標,終點y坐標,判斷點x坐標,判斷點y坐標)\n解釋：以 y=k*x+b 判斷第三點是否在前兩點直線上，例子以 CBool 包住結果。',
    'Lib.算法.角度計算': '命令庫：Lib.算法.角度計算（算法.qml）\n格式：變量名=Lib.算法.角度計算(中心點x坐標,中心點y坐標,移動點x坐標,移動點y坐標)\n解釋：返回移動點相對中心點角度：上 0°、右 90°、下 180°、左 270°（例子 0,0,10,10）。',
    'Lib.系統.結束進程': '命令庫：Lib.系統.結束進程（系統.qml）\n格式：Call Lib.系統.結束進程(映像名稱)\n解釋：WMI Win32_Process 依 Name 查進程並 Terminate（例子 "notepad.exe"）。',
    'Lib.網游.前台喊話': '命令庫：Lib.網游.前台喊話（網游.qml）\n格式：Call Lib.網游.前台喊話(數組內容,每句間隔秒,循環時間秒)\n解釋：逐句 SayString+KeyPressS 13，每句間隔與整輪循環各 Delay 秒數，Goto 開始無限循環（無停止條件，照 qml）。',
    'Lib.網游.方形漸開線': '命令庫：Lib.網游.方形漸開線（網游.qml）\n格式：Call Lib.網游.方形漸開線(中心點x坐標,中心點y坐標,兩點間距離,圈數)\n解釋：鼠標以方形漸開線逐點 MoveTo（Delay 10），圈數為外層循環次數（例子 400,300,20,20）。',
    'Lib.網游.圓形漸開線': '命令庫：Lib.網游.圓形漸開線（網游.qml）\n格式：Call Lib.網游.圓形漸開線(中心點x坐標,中心點y坐標,兩點間距離,遞增半徑,圈數)\n解釋：第一圈半徑 30、每圈加遞增半徑，圓形漸開線 MoveTo（例子 400,300,20,20,20）。',
    'Lib.網游.橢圓漸開線': '命令庫：Lib.網游.橢圓漸開線（網游.qml）\n格式：Call Lib.網游.橢圓漸開線(中心點x坐標,中心點y坐標,兩點間距離,橫坐標範圍)\n解釋：橢圓漸開線 SetCursorPos 移動並比較移動前後點色，Goto start 無限重複（打怪動作在 qml 中為註釋）。',
    'Lib.網絡.獲得網頁源文件': '命令庫：Lib.網絡.獲得網頁源文件（網絡.qml）\n格式：變量名=Lib.網絡.獲得網頁源文件(網頁地址)\n解釋：Microsoft.XMLHTTP Get 取 ResponseBody，Adodb.Stream 以 GB2312 轉字串返回；無 http:// 前綴自動補。',
    'Lib.網絡.獲得外網IP地址': '命令庫：Lib.網絡.獲得外網IP地址（網絡.qml）\n格式：變量名=Lib.網絡.獲得外網IP地址()\n解釋：取 http://iframe.ip138.com/ic.asp 內容中 [ ] 之間的 IP 返回。',
    'Lib.網絡.發送郵件': '命令庫：Lib.網絡.發送郵件（網絡.qml）\n格式：變量名=Lib.網絡.發送郵件(你的郵箱帳號,你的郵箱密碼,發送郵件地址,郵件主題,郵件內容,郵件附件)\n解釋：CDO.Message 經 smtp.<帳號網域>:25 認證發送（收件放 CC、附件非空才加）；成功返回 True、Err 時 False。',
    'Lib.網絡.獲取網絡時間': '命令庫：Lib.網絡.獲取網絡時間（網絡.qml）\n格式：變量名=Lib.網絡.獲取網絡時間()\n解釋：向 NIST 時間伺服器 :13 逐台查詢，取回時間 +8/24（東八區）返回；30 秒取不到彈框提示連網。',
    'Lib.鍵盤.鍵盤組合鍵': '命令庫：Lib.鍵盤.鍵盤組合鍵（鍵盤.qml）\n格式：Call Lib.鍵盤.鍵盤組合鍵(鍵盤碼,模擬方式)\n解釋：組合鍵字串如 "Ctrl + Alt + A"；模擬方式 0普通、1硬件、2超級。',
    'Lib.鍵盤.鍵盤按鍵組': '命令庫：Lib.鍵盤.鍵盤按鍵組（鍵盤.qml）\n格式：Call Lib.鍵盤.鍵盤按鍵組(鍵碼組,模擬方式,毫秒延時)\n解釋：逗號分隔鍵碼組如 "A,B,C,SPACE,D,E,F,G" 逐鍵按，鍵間延時毫秒；模擬方式 0/1/2 同上。',
    'Lib.鍵盤.KeyList': '命令庫：Lib.鍵盤.KeyList（鍵盤.qml）\n格式：Call Lib.鍵盤.KeyList(鍵碼組,模擬方式,毫秒延時)\n解釋：逐字元輸入字串（含符號）；輸入引號須寫一對 ""；模擬方式 0普通、1硬件、2超級。',
    'Lib.常用函數.兩點距離': '命令庫：Lib.常用函數.兩點距離（常用函數.qml）\n格式：變量名=Lib.常用函數.兩點距離(x1,y1,x2,y2)\n解釋：返回 Sqr((x2-x1)^2+(y2-y1)^2) 兩點直線距離。',
    'Lib.常用函數.等待顏色': '命令庫：Lib.常用函數.等待顏色（常用函數.qml）\n格式：Call Lib.常用函數.等待顏色(x,y,顏色,超時毫秒)\n解釋：每 50ms 比對 GetPixelColor(x,y)=顏色，相符即返回，超時毫秒到亦返回。',
}

# 清單13：VBS 個別常數說明（131項）。證據：command.xml
# 常數 13 分類節點（清單12 分類說明）+ qm_engine.CONSTANTS
# 逐值核對（pi 無原版證據不列）；原 get_help("vbRed") 等
# 個別常數一律回空字串。值照引擎常數表，中文名依
# VBScript 標準語意【推定】用語。
_CONST_ROWS = (
    ('vbCr', '"\\r"', '字符串常數', '回車字元'),
    ('vbLf', '"\\n"', '字符串常數', '換行字元'),
    ('vbCrLf', '"\\r\\n"', '字符串常數', '回車+換行'),
    ('vbNewLine', '"\\r\\n"', '字符串常數', '平台換行（本引擎同 vbCrLf）'),
    ('vbTab', '"\\t"', '字符串常數', '定位字元'),
    ('vbBack', '"\\b"', '字符串常數', '退格字元'),
    ('vbFormFeed', '"\\f"', '字符串常數', '換頁字元'),
    ('vbVerticalTab', '"\\v"', '字符串常數', '垂直定位字元'),
    ('vbNullChar', '"\\0"', '字符串常數', '空字元'),
    ('vbNullString', '""', '字符串常數', '空字串（原為空字串指標，本引擎為空字串）'),
    ('vbTrue', '-1', '其他常數', '真值'),
    ('vbFalse', '0', '其他常數', '假值'),
    ('vbObjectError', '-2147221504', '其他常數', '自訂錯誤編號基準，Err.Raise vbObjectError+編號'),
    ('vbOKOnly', '0', 'MsgBox 常數', '只顯示確定鈕'),
    ('vbOKCancel', '1', 'MsgBox 常數', '確定/取消鈕'),
    ('vbAbortRetryIgnore', '2', 'MsgBox 常數', '中止/重試/忽略鈕'),
    ('vbYesNoCancel', '3', 'MsgBox 常數', '是/否/取消鈕'),
    ('vbYesNo', '4', 'MsgBox 常數', '是/否鈕'),
    ('vbRetryCancel', '5', 'MsgBox 常數', '重試/取消鈕'),
    ('vbCritical', '16', 'MsgBox 常數', '錯誤圖示'),
    ('vbQuestion', '32', 'MsgBox 常數', '詢問圖示'),
    ('vbExclamation', '48', 'MsgBox 常數', '警告圖示'),
    ('vbInformation', '64', 'MsgBox 常數', '資訊圖示'),
    ('vbDefaultButton1', '0', 'MsgBox 常數', '預設第一鈕'),
    ('vbDefaultButton2', '256', 'MsgBox 常數', '預設第二鈕'),
    ('vbDefaultButton3', '512', 'MsgBox 常數', '預設第三鈕'),
    ('vbDefaultButton4', '768', 'MsgBox 常數', '預設第四鈕'),
    ('vbApplicationModal', '0', 'MsgBox 常數', '應用程式強制回應'),
    ('vbSystemModal', '4096', 'MsgBox 常數', '系統強制回應'),
    ('vbMsgBoxHelpButton', '16384', 'MsgBox 常數', '顯示說明鈕'),
    ('vbMsgBoxSetForeground', '65536', 'MsgBox 常數', '對話框置前'),
    ('vbMsgBoxRight', '524288', 'MsgBox 常數', '文字靠右'),
    ('vbMsgBoxRtlReading', '1048576', 'MsgBox 常數', '由右至左閱讀順序'),
    ('vbOK', '1', 'MsgBox 常數', '返回值：按確定'),
    ('vbCancel', '2', 'MsgBox 常數', '返回值：按取消'),
    ('vbAbort', '3', 'MsgBox 常數', '返回值：按中止'),
    ('vbRetry', '4', 'MsgBox 常數', '返回值：按重試'),
    ('vbIgnore', '5', 'MsgBox 常數', '返回值：按忽略'),
    ('vbYes', '6', 'MsgBox 常數', '返回值：按是'),
    ('vbNo', '7', 'MsgBox 常數', '返回值：按否'),
    ('vbBlack', '0', '顏色常數', '黑色'),
    ('vbRed', '255', '顏色常數', '紅色（BGR）'),
    ('vbGreen', '65280', '顏色常數', '綠色（BGR）'),
    ('vbYellow', '65535', '顏色常數', '黃色（BGR）'),
    ('vbBlue', '16711680', '顏色常數', '藍色（BGR）'),
    ('vbMagenta', '16711935', '顏色常數', '洋紅（BGR）'),
    ('vbCyan', '16776960', '顏色常數', '青色（BGR）'),
    ('vbWhite', '16777215', '顏色常數', '白色'),
    ('vbBinaryCompare', '0', '比較常數', '二進位比較（分大小寫）'),
    ('vbTextCompare', '1', '比較常數', '文字比較（不分大小寫）'),
    ('vbDatabaseCompare', '2', '比較常數', '資料庫比較'),
    ('vbSunday', '1', '日期和時間常數', '星期日'),
    ('vbMonday', '2', '日期和時間常數', '星期一'),
    ('vbTuesday', '3', '日期和時間常數', '星期二'),
    ('vbWednesday', '4', '日期和時間常數', '星期三'),
    ('vbThursday', '5', '日期和時間常數', '星期四'),
    ('vbFriday', '6', '日期和時間常數', '星期五'),
    ('vbSaturday', '7', '日期和時間常數', '星期六'),
    ('vbUseSystem', '0', '日期和時間常數', '使用系統設定'),
    ('vbUseSystemDayOfWeek', '0', '日期和時間常數', '週首日用系統設定'),
    ('vbFirstJan1', '1', '日期和時間常數', '含 1 月 1 日之週為第一週'),
    ('vbFirstFourDays', '2', '日期和時間常數', '至少四天之週為第一週'),
    ('vbFirstFullWeek', '3', '日期和時間常數', '第一個完整週為第一週'),
    ('vbJanuary', '1', '日期和時間常數', '一月'),
    ('vbFebruary', '2', '日期和時間常數', '二月'),
    ('vbMarch', '3', '日期和時間常數', '三月'),
    ('vbApril', '4', '日期和時間常數', '四月'),
    ('vbMay', '5', '日期和時間常數', '五月'),
    ('vbJune', '6', '日期和時間常數', '六月'),
    ('vbJuly', '7', '日期和時間常數', '七月'),
    ('vbAugust', '8', '日期和時間常數', '八月'),
    ('vbSeptember', '9', '日期和時間常數', '九月'),
    ('vbOctober', '10', '日期和時間常數', '十月'),
    ('vbNovember', '11', '日期和時間常數', '十一月'),
    ('vbDecember', '12', '日期和時間常數', '十二月'),
    ('vbGeneralDate', '0', '日期格式常數', '一般日期格式'),
    ('vbLongDate', '1', '日期格式常數', '長日期格式'),
    ('vbShortDate', '2', '日期格式常數', '短日期格式'),
    ('vbLongTime', '3', '日期格式常數', '長時間格式'),
    ('vbShortTime', '4', '日期格式常數', '短時間格式'),
    ('vbEmpty', '0', 'VarType 常數', '未初始化'),
    ('vbNull', '1', 'VarType 常數', 'Null'),
    ('vbInteger', '2', 'VarType 常數', '整數'),
    ('vbLong', '3', 'VarType 常數', '長整數'),
    ('vbSingle', '4', 'VarType 常數', '單精度浮點'),
    ('vbDouble', '5', 'VarType 常數', '雙精度浮點'),
    ('vbCurrency', '6', 'VarType 常數', '貨幣'),
    ('vbDate', '7', 'VarType 常數', '日期'),
    ('vbString', '8', 'VarType 常數', '字串'),
    ('vbObject', '9', 'VarType 常數', '物件'),
    ('vbError', '10', 'VarType 常數', '錯誤'),
    ('vbBoolean', '11', 'VarType 常數', '布林'),
    ('vbVariant', '12', 'VarType 常數', 'Variant'),
    ('vbDataObject', '13', 'VarType 常數', '資料物件'),
    ('vbDecimal', '14', 'VarType 常數', '十進制'),
    ('vbByte', '17', 'VarType 常數', '位元組'),
    ('vbArray', '8192', 'VarType 常數', '陣列（與其他值相加）'),
    ('vbTristateTrue', '-1', 'Tristate 常數', 'True'),
    ('vbTristateFalse', '0', 'Tristate 常數', 'False'),
    ('vbTristateUseDefault', '-2', 'Tristate 常數', '用預設'),
    ('TristateTrue', '-1', 'Tristate 常數', 'True（無 vb 前綴寫法）'),
    ('TristateFalse', '0', 'Tristate 常數', 'False（無 vb 前綴寫法）'),
    ('TristateUseDefault', '-2', 'Tristate 常數', '用預設（無 vb 前綴寫法）'),
    ('ForReading', '1', '文件輸入/輸出常數', '讀取模式'),
    ('ForWriting', '2', '文件輸入/輸出常數', '寫入模式'),
    ('ForAppending', '8', '文件輸入/輸出常數', '附加模式'),
    ('vbReadOnly', '1', 'FileAttributes 常數', '唯讀'),
    ('vbHidden', '2', 'FileAttributes 常數', '隱藏'),
    ('vbSystem', '4', 'FileAttributes 常數', '系統'),
    ('vbVolume', '8', 'FileAttributes 常數', '磁碟標籤'),
    ('vbDirectory', '16', 'FileAttributes 常數', '資料夾'),
    ('vbArchive', '32', 'FileAttributes 常數', '封存'),
    ('vbAlias', '64', 'FileAttributes 常數', '捷徑/別名'),
    ('Normal', '0', 'FileAttributes 常數', '一般檔案'),
    ('ReadOnly', '1', 'FileAttributes 常數', '唯讀'),
    ('Hidden', '2', 'FileAttributes 常數', '隱藏'),
    ('System', '4', 'FileAttributes 常數', '系統'),
    ('Volume', '8', 'FileAttributes 常數', '磁碟標籤'),
    ('Directory', '16', 'FileAttributes 常數', '資料夾'),
    ('Archive', '32', 'FileAttributes 常數', '封存'),
    ('Alias', '64', 'FileAttributes 常數', '捷徑/別名'),
    ('Compressed', '2048', 'FileAttributes 常數', '壓縮'),
    ('WindowsFolder', '0', 'SpecialFolder 常數', 'Windows 資料夾'),
    ('SystemFolder', '1', 'SpecialFolder 常數', '系統資料夾'),
    ('TemporaryFolder', '2', 'SpecialFolder 常數', '暫存資料夾'),
    ('UnknownType', '0', 'DriveType 常數', '未知類型'),
    ('Removable', '1', 'DriveType 常數', '抽取式磁碟'),
    ('Fixed', '2', 'DriveType 常數', '固定磁碟'),
    ('Remote', '3', 'DriveType 常數', '網路磁碟'),
    ('CDRom', '4', 'DriveType 常數', '光碟機'),
    ('RamDisk', '5', 'DriveType 常數', 'RAM 磁碟'),
)
CONST_HELP = {
    _n: "常數：%s（%s）\n值：%s\n解釋：%s" % (_n, _c, _v, _m)
    for _n, _v, _c, _m in _CONST_ROWS}
del _CONST_ROWS

# 清單13：syntax.xml 142 關鍵字中原無說明者（26項：
# 語法 10 + 插件名 16）。證據：doc/syntax.xml Keyword
# 全表逐一查 get_help；插件中文名/方法數依 plugin/*.ini
# （qm_plugins.PLUGIN_UI 182 方法分組計數）。
KEYWORD_HELP = {
    'Private': '語法：Private\n格式：Private 變量名 / Private Sub 過程名()\n解釋：宣告模組/類別私有成員，外部不可存取（syntax.xml 關鍵字）。',
    'Public': '語法：Public\n格式：Public 變量名 / Public Sub 過程名()\n解釋：宣告公開成員（syntax.xml 關鍵字）。',
    'Declare': '語法：Declare\n格式：Declare Function 名稱 Lib "DLL" [Alias "別名"] (參數) As 類型\n解釋：宣告外部 DLL API（API.qml 實例；syntax.xml 關鍵字）。',
    'As': '語法：As\n格式：Dim 變量 As 類型\n解釋：指定宣告類型（syntax.xml 關鍵字）。',
    'Alias': '語法：Alias\n格式：Declare Function 名稱 Lib "DLL" Alias "實際名稱"\n解釋：Declare 時指定 DLL 內實際函數名；同名 FileAttributes 常數 Alias=64 見附加說明（syntax.xml 關鍵字）。',
    'With': '語法：With\n格式：With 物件\n    .屬性=值\nEnd With\n解釋：區塊內以 . 開頭存取同一物件成員（syntax.xml 關鍵字）。',
    'To': '語法：To\n格式：For 變量=起 To 迄 [Step 步進]\n解釋：For 循環終值（syntax.xml 關鍵字）。',
    'Step': '語法：Step\n格式：For 變量=起 To 迄 Step 步進\n解釋：For 循環步進值，可為負（syntax.xml 關鍵字）。',
    'Each': '語法：Each\n格式：For Each 元素 In 集合\n解釋：逐一走訪集合/陣列元素（syntax.xml 關鍵字）。',
    'In': '語法：In\n格式：For Each 元素 In 集合\n解釋：For Each 的集合來源（syntax.xml 關鍵字）。',
    'Color': '插件：Plugin.Color（顏色插件）\n格式：Call Plugin.Color.方法名(參數)\n解釋：顏色插件，共 8 個方法，方法說明查 Plugin.Color.<方法名>。',
    'File': '插件：Plugin.File（文件插件）\n格式：Call Plugin.File.方法名(參數)\n解釋：文件插件，共 24 個方法，方法說明查 Plugin.File.<方法名>。',
    'Sys': '插件：Plugin.Sys（系統插件）\n格式：Call Plugin.Sys.方法名(參數)\n解釋：系統插件，共 12 個方法，方法說明查 Plugin.Sys.<方法名>。',
    'Window': '插件：Plugin.Window（窗口插件）\n格式：Call Plugin.Window.方法名(參數)\n解釋：窗口插件，共 31 個方法，方法說明查 Plugin.Window.<方法名>。',
    'Bkgnd': '插件：Plugin.Bkgnd（後台插件）\n格式：Call Plugin.Bkgnd.方法名(參數)\n解釋：後台插件，共 17 個方法，方法說明查 Plugin.Bkgnd.<方法名>。',
    'BkgndColor': '插件：Plugin.BkgndColor（後台取色找色(兼容老版本，不推薦使用)）\n格式：Call Plugin.BkgndColor.方法名(參數)\n解釋：後台取色找色(兼容老版本，不推薦使用)，共 4 個方法，方法說明查 Plugin.BkgndColor.<方法名>。',
    'Msg': '插件：Plugin.Msg（信息提示插件）\n格式：Call Plugin.Msg.方法名(參數)\n解釋：信息提示插件，共 4 個方法，方法說明查 Plugin.Msg.<方法名>。',
    'Media': '插件：Plugin.Media（多媒體插件）\n格式：Call Plugin.Media.方法名(參數)\n解釋：多媒體插件，共 4 個方法，方法說明查 Plugin.Media.<方法名>。',
    'Encrypt': '插件：Plugin.Encrypt（加解密插件）\n格式：Call Plugin.Encrypt.方法名(參數)\n解釋：加解密插件，共 2 個方法，方法說明查 Plugin.Encrypt.<方法名>。',
    'Console': '插件：Plugin.Console（控制台插件）\n格式：Call Plugin.Console.方法名(參數)\n解釋：控制台插件，共 5 個方法，方法說明查 Plugin.Console.<方法名>。',
    'Pic': '插件：Plugin.Pic（圖像插件）\n格式：Call Plugin.Pic.方法名(參數)\n解釋：圖像插件，共 1 個方法，方法說明查 Plugin.Pic.<方法名>。',
    'Net': '插件：Plugin.Net（網絡插件）\n格式：Call Plugin.Net.方法名(參數)\n解釋：網絡插件，共 3 個方法，方法說明查 Plugin.Net.<方法名>。',
    'Memory': '插件：Plugin.Memory（內存/進程插件）\n格式：Call Plugin.Memory.方法名(參數)\n解釋：內存/進程插件，共 15 個方法，方法說明查 Plugin.Memory.<方法名>。',
    'Office': '插件：Plugin.Office（辦公文檔插件）\n格式：Call Plugin.Office.方法名(參數)\n解釋：辦公文檔插件，共 4 個方法，方法說明查 Plugin.Office.<方法名>。',
    'Web': '插件：Plugin.Web（網頁插件）\n格式：Call Plugin.Web.方法名(參數)\n解釋：網頁插件，共 35 個方法，方法說明查 Plugin.Web.<方法名>。',
    'GetSysInfo': '插件：Plugin.GetSysInfo（獲取系統信息(兼容老版本，不推薦使用)）\n格式：Call Plugin.GetSysInfo.方法名(參數)\n解釋：獲取系統信息(兼容老版本，不推薦使用)，共 7 個方法，方法說明查 Plugin.GetSysInfo.<方法名>。',
}

_LOOKUP = {}
for _name, _text in (list(HELP.items()) + list(PLUGIN_HELP.items())
                     + list(VBS_HELP.items()) + list(LIB_HELP.items())):
    _LOOKUP[_name.lower()] = _text
    if "." not in _name:
        _LOOKUP.setdefault(_name.lower(), _text)
# 清單7：裸插件方法名查詢（如 get_help("GetScRX") 原回空字串）：
# 方法名在全部插件中唯一時才對映（FindColor 等多插件同名不猜，
# 避免給錯說明）；證據 plugin/*.ini 方法名全表。
_METHOD_OWNERS = {}
for _name in PLUGIN_HELP:
    if _name.lower().startswith("plugin."):
        _METHOD_OWNERS.setdefault(_name.rsplit(".", 1)[1].lower(),
                                  []).append(_name)
for _method, _owners in _METHOD_OWNERS.items():
    if len(_owners) == 1 and _method not in _LOOKUP:
        _LOOKUP[_method] = PLUGIN_HELP[_owners[0]]
del _METHOD_OWNERS
# 清單12：方法/屬性/運算符/常數/界面控件裸名接線。與既有
# 說明同名者（CopyFile 等插件方法、Drive 對像、Size 插件、
# MsgBox/VarType 函數、InputBox 函數、DriveType 屬性與常數）
# 不覆蓋原說明，附加於其後，命令樹點選兩種語境都看得到；
# 原說明在前，確保既有查詢結果前段不變；合併須在清單7
# 裸插件方法對映之後，否則插件裸名說明被擋下不出現。
for _name, _text in (list(VBS_METHOD_HELP.items())
                     + list(VBS_PROPERTY_HELP.items())
                     + list(VBS_OPERATOR_HELP.items())
                     + list(VBS_CONSTANT_HELP.items())
                     + list(QUI_HELP.items())
                     + list(CONST_HELP.items())
                     + list(KEYWORD_HELP.items())):
    _key = _name.lower()
    if _key in _LOOKUP:
        if _text not in _LOOKUP[_key]:
            _LOOKUP[_key] = _LOOKUP[_key] + "\n" + _text
    else:
        _LOOKUP[_key] = _text
del _name, _text, _key
# 清單13：Lib 別名接線——「算法.洗牌」兩段式與裸函數名
# （49 名全唯一才對映裸名；撞既有說明者不覆蓋）。
_LIB_BARE = {}
for _name, _text in LIB_HELP.items():
    _parts = _name.split(".")
    _LOOKUP.setdefault((".".join(_parts[1:])).lower(), _text)
    _LIB_BARE.setdefault(_parts[2].lower(), []).append(_text)
for _bare, _texts in _LIB_BARE.items():
    if len(_texts) == 1:
        _LOOKUP.setdefault(_bare, _texts[0])
del _LIB_BARE, _name, _text


def get_help(name):
    """依命令名查詢說明（大小寫不分）；查無回傳空字串。

    接受 "FindPic"、"Plugin.Bkgnd.FindPic"、"Bkgnd.FindPic" 等寫法。
    """
    if not name:
        return ""
    key = str(name).strip().rstrip("()").strip().lower()
    if key in _LOOKUP:
        return _LOOKUP[key]
    if key == "droplist":
        # 清單7：command.ini [UserVar] 下拉型自定義變量
        # DropList{...} 形式，查 DropList 原回空字串
        return _LOOKUP.get("uservar", "")
    if key.startswith("lib."):
        # 清單13：Lib.X.Y 精確查，不以函數名猜命令庫
        return _LOOKUP.get(key, "")
    if key.startswith("plugin."):
        # 清單13：Plugin.Color 等只寫插件名回插件說明
        return _LOOKUP.get(key.split(".", 1)[1], "") \
            if key.count(".") == 1 else ""
    if "." in key:
        # Bkgnd.FindPic 等寫法補 Plugin. 前綴精確查，不以方法名猜插件
        return _LOOKUP.get("plugin." + key, "")
    return _LOOKUP.get(key, "")


def all_commands():
    """回傳所有有說明的命令名清單（排序後，去重）。

    清單12：含 VBS 方法/屬性/運算符/常數與界面控件名；
    同名者（MsgBox/VarType/InputBox/DriveType 等）只列一次。
    """
    return sorted(set(HELP) | set(PLUGIN_HELP) | set(VBS_HELP)
                  | set(VBS_METHOD_HELP) | set(VBS_PROPERTY_HELP)
                  | set(VBS_OPERATOR_HELP) | set(VBS_CONSTANT_HELP)
                  | set(QUI_HELP) | set(LIB_HELP) | set(CONST_HELP)
                  | set(KEYWORD_HELP))


# ---------------------------------------------------------------- 關於/升級說明
# DIALOG 100「關於」195x106：版本/版權/網站/確定鈕位置照模板；
# 版本號照 doc/whatsnew.txt 首條 9.51.11790版 2013.02.26。
ABOUT = {
    "title": "關於",
    "version": "9.51.11790",
    "version_date": "2013.02.26",
    "copyright": "版權所有  (C) 2001-2012  兄弟軟體  保留所有權利",
    "site_label": "按鍵精靈網站：",
    "site": "www.anjian.com",
    "company_label": "兄弟軟體官網：",
    "company_site": "www.vrbrothers.com",
}
# doc/whatsnew.txt 9.51.11790 升級說明原文
WHATSNEW = ("按鍵精靈 : 升級說明\n"
            "=========================================\n"
            "通過全球38家殺毒軟件最頂級嚴格檢測，無病毒無誤報！\n"
            "http://www.anjian.com/viruscheck.htm\n\n"
            "9.51.11790版 2013.02.26\n"
            "\\ 按鍵精靈\n"
            "|-- 優化 自動升級功能")


def build_time_text():
    """建置時間標記（清單17 使用者追加的辨識功能，非原版）。

    打包 exe 執行時讀 exe 本身修改時間（frozen 的 sys.executable），
    py 執行時讀主程式 *9.py 修改時間，讓使用者分辨 exe 是新是舊。
    """
    import glob
    import os
    import sys
    import time
    if getattr(sys, "frozen", False):
        path = os.path.abspath(sys.executable)
        label = "exe 建置時間"
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        mains = sorted(x for x in glob.glob(os.path.join(here, "*9.py"))
                       if not os.path.basename(x).startswith("qm_"))
        path = mains[0] if mains else os.path.abspath(__file__)
        label = "主程式修改時間"
    try:
        stamp = time.strftime("%Y-%m-%d %H:%M:%S",
                              time.localtime(os.path.getmtime(path)))
    except OSError:
        stamp = "未知"
    return "%s：%s（辨識新舊用）" % (label, stamp)


def show_about(parent):
    """關於對話框（DIALOG 100 版面：文字左欄、確定鈕右下 135,79 50x18）。"""
    import tkinter as tk
    from tkinter import ttk
    win = tk.Toplevel(parent)
    win.title(ABOUT["title"])
    win.resizable(False, False)
    win.transient(parent)
    # 195x106 DLU ≈ 293x172 px
    win.geometry("350x205")
    try:
        import qm_icons
        qm_icons.set_window_icon(win, "app")
    except Exception:
        pass
    ttk.Label(win, text="按鍵精靈").place(x=12, y=10)
    ttk.Label(win, text="版本：%s" % ABOUT["version"]).place(x=124, y=50)
    ttk.Label(win, text=ABOUT["copyright"]).place(x=6, y=76)
    ttk.Label(win, text=ABOUT["site_label"]).place(x=6, y=92)
    # Step16B：DIALOG 100 id=1260/1261 網址靜態文字，藍字連結
    # 可點開站為推定（原版是否可點無證據）；Esc/Enter=確定、焦點確定
    import webbrowser
    for _y, _site in ((92, ABOUT["site"]), (108, ABOUT["company_site"])):
        _link = ttk.Label(win, text=_site, foreground="#0645ad",
                          cursor="hand2")
        _link.place(x=96, y=_y)
        _link.bind("<Button-1>",
                   lambda _e, s=_site: webbrowser.open("http://" + s))
    ttk.Label(win, text=ABOUT["company_label"]).place(x=6, y=108)
    # 清單17：建置時間標記（使用者追加辨識功能，非原版 DIALOG 100）
    ttk.Label(win, text=build_time_text()).place(x=6, y=128)
    ok_btn = ttk.Button(win, text="確定", width=12,
                        command=win.destroy)
    ok_btn.place(x=238, y=164)  # DIALOG 100 確定 135,79 DLU 換算
    dialog_keys(win, [ok_btn], focus=ok_btn, on_escape=win.destroy,
                on_return=win.destroy)
    win.grab_set()
    return win


def _qmacro_cfg_path():
    import os
    import sys
    # 清單15：frozen exe 時 __file__ 在 _MEIPASS 暫存目錄，
    # qmacro.ini 須寫 exe 旁（同主視窗 app_base_dir 語意）
    if getattr(sys, "frozen", False):
        return os.path.join(
            os.path.dirname(os.path.abspath(sys.executable)),
            "qmacro.ini")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "qmacro.ini")


def _read_qmacro_value(section, key, fallback=None):
    """讀 qmacro.ini 鍵（先遷移舊 qmacro_py.ini）。"""
    try:
        from qm_script import (load_qmacro_ini, qmacro_get,
                               migrate_legacy_qmacro_py)
        migrate_legacy_qmacro_py(_qmacro_cfg_path())
        value = qmacro_get(load_qmacro_ini(_qmacro_cfg_path()),
                           section, key, None)
        return fallback if value is None else value
    except Exception:
        return fallback


def _write_qmacro_value(section, key, value):
    """寫 qmacro.ini 鍵（保留未知區段/鍵；等於預設修剪，
    全預設不產生檔案，清單18）。"""
    try:
        from qm_script import (load_qmacro_ini, save_qmacro_ini,
                               migrate_legacy_qmacro_py)
        path = _qmacro_cfg_path()
        migrate_legacy_qmacro_py(path)
        data = load_qmacro_ini(path)
        data.setdefault(section, {})[key] = str(value)
        save_qmacro_ini(path, data)
        return True
    except Exception:
        return False


def show_whatsnew(parent):
    """升級說明窗口（doc/whatsnew.txt 9.51.11790 段）。

    DIALOG 1003「啟動時自動檢查升級」勾選，預設勾選照
    qmacro.ini [Upgrade] AutoCheck=1（Step14K D26 改存原版檔，
    舊檔已遷移合併）。
    """
    import configparser
    import os
    import tkinter as tk
    from tkinter import ttk
    win = tk.Toplevel(parent)
    win.title("升級說明")
    win.transient(parent)
    try:
        import qm_icons
        qm_icons.set_window_icon(win, "app")
    except Exception:
        pass
    win.minsize(420, 320)  # Step16B：小視窗不裁勾選/確定鈕
    _frame = ttk.Frame(win)
    _frame.pack(fill="both", expand=True, padx=8, pady=8)
    text = tk.Text(_frame, width=56, height=14, wrap="word")
    text.insert("1.0", WHATSNEW)
    text.configure(state="disabled")
    _scroll = ttk.Scrollbar(_frame, orient="vertical",
                            command=text.yview)
    text.configure(yscrollcommand=_scroll.set)
    _scroll.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)
    auto = tk.BooleanVar(value=str(_read_qmacro_value(
        "Upgrade", "AutoCheck", "1")).strip() not in ("0", "False", "false"))

    def _save_auto():
        _write_qmacro_value("Upgrade", "AutoCheck",
                            "1" if auto.get() else "0")

    auto_check = ttk.Checkbutton(
        win, text="啟動時自動檢查升級", variable=auto,
        command=_save_auto)  # DIALOG 1003 id=1305
    auto_check.pack(anchor="w", padx=8)
    ok_btn = ttk.Button(win, text="確定", width=12,
                        command=win.destroy)
    ok_btn.pack(pady=(4, 8))
    # Step16B：tab 序照 DIALOG 1003（勾選在上、確定在下），
    # Esc/Enter 關閉、焦點確定
    dialog_keys(win, [auto_check, ok_btn], focus=ok_btn,
                on_escape=win.destroy, on_return=win.destroy)
    win.grab_set()
    return win


# ---------------------------------------------------------------- 輔助程式靜態字串
# Step14A：Help.exe / Importer.exe / update.exe / wqm.exe 僅靜態解析
# （strings + PE 資源 STRING/DIALOG/MENU，lang 1028），未執行。
# 以下原文照證據保留（含原版錯字處加註），推定處明標。

# Help.exe：VB 表單 Big5 標題三條 + UTF-16 URL/ini 鍵；
# VS_VERSION CompanyName/LegalCopyright=anjian、FileVersion=1.00。
# 表單含 ShockwaveFlash.ShockwaveFlash 控件（Flash 動畫）與
# LoadMovie/open；本復刻不內嵌 Flash，改以連結開啟（降級，推定對應）。
BEGINNER_HELP = {
    "title": "按鍵精靈-新手幫助",  # 主程式 STRING 62224
    "topics": ("什麼是小精靈？", "官方視頻教程", "按鍵會員有什麼好處？"),
    "urls": {
        "video_manual": "http://zy.anjian.com/videomanual/index.html",
        "my_macro": "http://www.vrbrothers.com/cn/qmacro/mymacro/mymacro.htm",
        "bbs": "http://bbs.vrbrothers.com/viewthread.php?tid=113817",
    },
    "version": "1.00",
    "company": "anjian",
    # qmacro.ini [BeginnerHelpShow] HelpShowState=1 / NewShowState=1；
    # Help.exe UTF-16 含 \\qmacro.ini、BeginnerHelpShow、NewShowState、
    # CQMacroMainFrameLastPos/Left/Top（讀主視窗位置，推定）。
    "ini_section": "BeginnerHelpShow",
    "ini_keys": ("HelpShowState", "NewShowState"),
}


def beginner_help_defaults():
    """新手幫助 ini 預設（qmacro.ini 原值皆 1）。"""
    return {"HelpShowState": True, "NewShowState": True}


# Importer.exe：STRING 101-118（lang 1028）原文。
# STRING 102 原文「按鍵8QMScript」疑為原版錯字（應為按鍵精靈
# QMScript 目錄），證據字典保留原文，顯示用文字另行修正。
IMPORTER_STRINGS = {
    101: "關於 Import(&A)...",
    102: ("/?\t獲取命令列幫助\n"
          "/file:<檔路徑>\t導入指定路徑的檔到按鍵8QMScript目錄下\n"
          "/install\t檢查安裝目錄下的Script資料夾，並將可以導入的檔添加到嚮導中。\n"
          "/import:<檔路徑>\t導入指定的檔到按鍵8QMScript目錄下\n"),
    103: "指令檔(*.txt;*.Q)|*.txt;*.Q|命令庫文件(*.qml)|*.qml||",
    104: "沒有選擇導入的檔！",
    105: "第%d行:不用轉換:%s",
    106: "檔成功導入到：%s\r\n用時%d毫秒，轉換成功%d條，轉換失敗%d條",
    107: "第%d行:%s ==> %s",
    108: "第%d行:轉換失敗:%s",
    109: "轉換出錯:%s",
    110: "開始導入:%s",
    111: "導入完成",
    112: "第%d行:不能識別:%s",
    113: "檔導入成功！",
    114: ("指令檔%s已經存在\n\n如果您想放棄導入腳本，請選擇“中止”\n\n"
          "如果您想換個檔案名導入，請選擇“重試”\n\n"
          "如果您想放棄導入當前腳本，請選擇“忽略”"),
    115: "指令檔%s不存在！",
    116: "%s導入失敗",
    117: "1.可以直接拖進資料夾或檔進行添加。\n2.按兩下檔列表可以直接查看原始檔案。",
    118: "按兩下檔可以查看導入前後改動",
}
# DIALOG 100/130/132/133（400x214 嚮導三步，宋體 9）
IMPORTER_WIZARD = {
    "about_title": "關於 Import",
    "about_version": "Import 1.0 版",       # DIALOG 100
    "about_copyright": "版權所有 (C) 2010",  # DIALOG 100
    "file_version": "1.1.0.9541",            # VS_VERSION
    "description": "QMacro's macro importer.",
    "steps": ("導入工具嚮導-添加腳本", "導入工具嚮導-正在導入",
              "導入工具嚮導-完成"),
    "welcome": ("歡迎使用按鍵精靈腳本導入工具，本工具可以導入.txt、"
                ".Q和.qml格式的按鍵精靈腳本。"),
    "add_label": "添加需要導入的腳本",
    "buttons": ("增加腳本", "增加資料夾", "移除", "全部移除"),
    "importing": "正在導入",
    "done": "導入完成",
    "view_log": "查看日誌檔",
    "extensions": (".txt", ".Q", ".qml"),
    "log_file": "Import.log",               # ASCII 字串
    "progress_format": "%d/%d",             # ASCII 字串（另有 0/%d）
    # ASCII：Syntconv.dll ConvertScriptFile/SetNotifyHwnd（轉換引擎）、
    # RefreshMacroList（通知主程式刷新）、IMPORTERRUNING/VxQMRunning
    # （單例/主程式運行偵測，推定）、TortoiseMerge /base:/theirs:
    # （STRING 118 按兩下看改動的對比工具，推定）。
    "convert_dll": "Syntconv.dll",
    "notify": "RefreshMacroList",
}


def parse_importer_args(argv):
    """Importer 命令列（STRING 102 + ASCII /CURRENTFOLDER）。

    回傳 dict：help/install/current_folder 布林、file/import 路徑或 None。
    大小寫不分（ASCII 字串同時有 /IMPORT、/INSTALL 大寫形）。
    """
    result = {"help": False, "install": False, "current_folder": False,
              "file": None, "import": None}
    for arg in argv or []:
        text = str(arg)
        low = text.lower()
        if low in ("/?", "/help", "-help", "--help"):
            result["help"] = True
        elif low == "/install":
            result["install"] = True
        elif low == "/currentfolder":
            result["current_folder"] = True
        elif low.startswith("/file:"):
            result["file"] = text[6:]
        elif low.startswith("/import:"):
            result["import"] = text[8:]
    return result


def importer_conflict_text(filename):
    """同名衝突提示（STRING 114）。注意與主程式 STRING 61927 不同：
    Importer 的「忽略」=放棄導入當前腳本，主程式的「忽略」=覆蓋。"""
    return IMPORTER_STRINGS[114] % filename


def format_import_log(source, dest, elapsed_ms, ok, fail, lines=()):
    """Import.log 格式（STRING 105-112/110/111 + ASCII 分隔線）。

    lines 為 (行號, 種類, 原文[, 轉換後])，種類：skip/ok/fail/unknown。
    """
    out = [IMPORTER_STRINGS[110] % source]
    for item in lines:
        lineno, kind, text = item[0], item[1], item[2]
        if kind == "skip":
            out.append(IMPORTER_STRINGS[105] % (lineno, text))
        elif kind == "ok":
            out.append(IMPORTER_STRINGS[107] % (lineno, text, item[3]))
        elif kind == "fail":
            out.append(IMPORTER_STRINGS[108] % (lineno, text))
        elif kind == "unknown":
            out.append(IMPORTER_STRINGS[112] % (lineno, text))
    out.append(IMPORTER_STRINGS[106] % (dest, elapsed_ms, ok, fail))
    out.append(IMPORTER_STRINGS[111])
    out.append("-" * 84)  # ASCII 字串分隔線（84 個 '-'）
    return "\r\n".join(out)


# update.exe：STRING 105 唯一中文訊息；ASCII PatchUpgradeProfile.INI、
# update\\ 目錄、.bak、[Files]/MainAppName 鍵、QMRunning（主程式運行
# 偵測，推定）、'"%s%s" -%s'（重啟主程式命令格式，推定）。
# VS_VERSION：QMacro's updater / Updater 1.0.0.1 / (C) 2013。
UPDATER = {
    "error": "發生錯誤，檔更新失敗。",   # STRING 105
    "profile": "PatchUpgradeProfile.INI",
    "staging_dir": "update\\",
    "backup_suffix": ".bak",
    "profile_section": "Files",
    "profile_main_app_key": "MainAppName",
    "version": "1.0.0.1",
    "description": "QMacro's updater",
}
# 主程式 STRING 未用升級訊息（對應 update 流程，推定對應關係）
UPGRADE_MESSAGES = {
    "offline": "網路連接失敗，無法升級，請確定您可以上網，稍後重試。",  # 62104
    "available": "已檢測到新版本，點擊下面的“升級”按鈕開始升級",        # 62105
    "latest": "當前已經是最新版本，不需要升級",                          # 62106
    "bad_package": "#1027：升級檔出錯，請重新啟動軟體升級或訪問官方網站下載最新版本使用。",  # 62107
    "downloaded": "升級檔下載完畢。點擊“確認”按鈕後，將關閉按鍵精靈並安裝最新版本",      # 62117
    "download_error": "下載發生錯誤，請關閉按鍵精靈後重試！",              # 117
}


def upgrade_status_text(state):
    """升級狀態文字；未知狀態回 update.exe STRING 105 錯誤訊息。"""
    return UPGRADE_MESSAGES.get(state, UPDATER["error"])


# wqm.exe（網頁按鍵精靈）：DIALOG 241 關於、MENU 176/190/215/249、
# DIALOG 191/205/216/220/228/266、STRING 103-151/208/61447-61498、
# .rdata UTF-16 URL 與 IPC 名。VS_VERSION Web Quick Macro。
WQM = {
    "about_title": "關於WQM",
    "version": "1.20.691",               # DIALOG 241 版本號：1.20.691
    "version_short": "WQM 1.20",         # STRING 128
    "copyright": ("Copyright (c) 2009-2012 vrBrothers.com 保留所有權利\n"
                  "WQM（網頁按鍵精靈）是按鍵精靈旗下作品"),
    "urls": {
        "index": "http://www.vrbrothers.com/cn/wqm/index.htm",
        "help": "http://www.vrbrothers.com/cn/wqm/help.htm",
        "get_script": "http://www.vrbrothers.com/cn/wqm/getscript.htm",
        "navi": "http://www.vrbrothers.com/cn/wqm/navi.htm",
        "baidu": "http://www.baidu.com/baidu?word=",
        "google": ("http://www.google.cn/search?client=pub-1493862618766358"
                   "&forid=1&ie=&oe=UTF-8&hl=zh-CN&q="),
    },
    "search_labels": ("點這裡用 百度 搜索", "點這裡用 穀歌 搜索"),  # STRING 208/110
    # STRING 149-151；MENU 249 第二項作「調試模式」、MENU 190 作
    # 「開發模式」，兩處原文並存（非筆誤修正對象）。
    "modes": ("瀏覽模式", "開發模式", "運行模式"),
    "tray_modes": ("瀏覽模式", "調試模式", "運行模式"),
    "ini_file": "WQM.ini",
    "picker": "picker.exe",              # MENU 215 抓點抓色（推定啟動 picker）
    "ipc": ("GetMacroList", "RunMacro", "AddMacroContent",
            "RefreshMacroList"),
    # .rdata 模板：WQM 運行腳本前先綁定主程式進程
    "bind_template": ('ProcessID=Plugin.Web.Bind("%s.exe")\n'
                      "Delay 2000\n"
                      "If ProcessID=0 then\n"
                      '  MessageBox "%s"\n'
                      "  EndScript\n"
                      "End If"),
    "messages": {
        "already_running": "WQM正在運行！",          # STRING 127
        "not_running": "網頁按鍵精靈沒有運行",        # STRING 137
        "info_title": "WQM資訊提示",                 # STRING 138
        "script_started": "腳本開始運行",            # STRING 139
        "script_stopped": "腳本停止運行",            # STRING 140
        "download_done": "腳本下載完成",             # STRING 142
        "download_fail": "下載失敗",                 # STRING 143
        "wait_page": "請先耐心等待當前頁面載入完全!",  # STRING 109
        "bind_first": "請先綁定按鍵精靈目錄後再開始錄製",  # STRING 119
        "bind_wrong": "您選擇的不是按鍵精靈目錄，綁定按鍵精靈失敗",  # 61491
        "empty_name": "腳本名不能為空",              # STRING 123
    },
    # DIALOG 216 設置錄製模式
    "record_modes": {
        "web": ("網頁模式",
                "用HTML元素控制的方式來錄製，精確度最高，"
                "但對於帶有FLASH的頁面是無法生效。"),
        "simulate": ("模擬模式",
                     "純粹依靠鍵盤滑鼠的操作來錄製，模擬度最高，"
                     "重播精度不如網頁模式，支援最小化後臺操作。"),
        "options": ("記錄鍵盤操作", "記錄滑鼠點擊", "記錄滑鼠移動軌跡"),  # MENU 159
        "simulate_settings": "模擬模式錄製設定",
    },
}


def wqm_bind_script(exe_name, fail_message):
    """WQM 綁定腳本模板（.rdata UTF-16 原文，%s 為進程名/失敗訊息）。"""
    return WQM["bind_template"] % (exe_name, fail_message)


# 主程式 STRING 未用：幫助主題路徑（62059-62113，::\\ 為原版
# 本機幫助根目錄寫法）與編輯器小技巧（61892，編輯器已用其熱鍵，
# 全文此前未入 qm_help）。
HELP_TOPICS = {
    "intro": "::\\intro-qmacro.htm",                              # 62059
    "mouse_howto": "::\\commandpanel\\mouse\\howtouse9.html",      # 62063
    "mouse_example": "::\\commandpanel\\mouse\\example9.html",    # 62064
    "control_howto": "::\\commandpanel\\control\\howtouse9.html",  # 62065
    "control_example": "::\\commandpanel\\control\\example9.html",  # 62066
    "other_howto": "::\\commandpanel\\other\\howtouse9.html",      # 62067
    "other_example": "::\\commandpanel\\other\\example9.html",    # 62068
    "vbs_howto": "::\\commandpanel\\vbs\\howtouse.html",           # 62069
    "vbs_example": "::\\commandpanel\\vbs\\example.html",          # 62070
    "plugin_howto": "::\\commandpanel\\plugin\\howtouse9.html",    # 62071
    "plugin_example": "::\\commandpanel\\plugin\\example9.html",  # 62072
    "shield": "::\\manual\\maindlg_bar_magicsheild.html",         # 62074
    "setup": "::\\manual\\maindlg_bar_setup9.html",               # 62075
    "flash_tutorial": "::\\manual\\flashjc0002.html",             # 62077
    "attachment": "::\\manual\\attachment9.html",                 # 62078
    "get_position": "::\\manual\\getposition.htm",                # 62079
    "keyboard_howto": "::\\commandpanel\\keyboard\\howtouse9.html",    # 62109
    "keyboard_example": "::\\commandpanel\\keyboard\\example9.html",  # 62110
    "emulation_type": "::\\manual\\emulationtype9.html",          # 62111
    "colorpic_howto": "::\\commandpanel\\colorpic\\howtouse9.html",    # 62112
    "colorpic_example": "::\\commandpanel\\colorpic\\example9.html",  # 62113
    "chm": "qmacro.chm",                                          # STRING 140
}


def show_beginner_help(parent):
    """新手幫助窗口（Help.exe 三主題 + STRING 62224 標題）。

    主題按鈕以系統瀏覽器開原版 URL（原版內嵌 Flash/網頁，降級）；
    勾選存 qmacro.ini [BeginnerHelpShow] 原版鍵（Step14K；
    勾選顯示文字無原版證據，依鍵名推定）。
    """
    import configparser
    import os
    import tkinter as tk
    import webbrowser
    from tkinter import ttk
    win = tk.Toplevel(parent)
    win.title(BEGINNER_HELP["title"])
    win.resizable(False, False)
    win.transient(parent)
    try:
        import qm_icons
        qm_icons.set_window_icon(win, "help")
    except Exception:
        pass
    urls = (BEGINNER_HELP["urls"]["my_macro"],
            BEGINNER_HELP["urls"]["video_manual"],
            BEGINNER_HELP["urls"]["bbs"])
    _order = []
    for topic, url in zip(BEGINNER_HELP["topics"], urls):
        _btn = ttk.Button(win, text=topic, width=32,
                          command=lambda u=url: webbrowser.open(u))
        _btn.pack(padx=16, pady=6)
        _order.append(_btn)
    defaults = beginner_help_defaults()
    labels = {"HelpShowState": "啟動時顯示新手幫助（推定）",
              "NewShowState": "顯示新功能提示（推定）"}
    for key in BEGINNER_HELP["ini_keys"]:
        raw = _read_qmacro_value(BEGINNER_HELP["ini_section"], key,
                                 "1" if defaults[key] else "0")
        var = tk.BooleanVar(value=str(raw).strip()
                            not in ("0", "False", "false"))

        def _save(k=key, v=var):
            _write_qmacro_value(BEGINNER_HELP["ini_section"], k,
                                "1" if v.get() else "0")

        _check = ttk.Checkbutton(win, text=labels[key], variable=var,
                                 command=_save)
        _check.pack(anchor="w", padx=16)
        _order.append(_check)
    # STRING 62005 官方網站連結（原版 Help.exe 內嵌網頁，降級開瀏覽器）
    site = tk.Label(win, text=STRING_MESSAGES[62005], fg="#0645ad",
                    cursor="hand2")
    site.pack(pady=(6, 0))
    site.bind("<Button-1>", lambda _e: webbrowser.open(
        "http://www.anjian.com"))
    ok_btn = ttk.Button(win, text="確定", width=12, command=win.destroy)
    ok_btn.pack(pady=(8, 12))
    # Step16B：tab 序主題→勾選→確定、Esc/Enter 關閉、焦點確定
    dialog_keys(win, _order + [ok_btn], focus=ok_btn,
                on_escape=win.destroy, on_return=win.destroy)
    # Help.exe UTF-16 含 CQMacroMainFrameLastPos/Left：推定新手幫助
    # 依主視窗上次位置定位；無記錄時置於父視窗右下偏移。
    try:
        left = _read_qmacro_value("CQMacroMainFrameLastPos", "Left", None)
        top = _read_qmacro_value("CQMacroMainFrameLastPos", "Top", None)
        if left is not None and top is not None:
            win.geometry("+%d+%d" % (max(0, int(float(left)) + 40),
                                     max(0, int(float(top)) + 40)))
        elif parent is not None:
            win.geometry("+%d+%d" % (parent.winfo_rootx() + 40,
                                     parent.winfo_rooty() + 40))
    except Exception:
        pass
    ok_btn.focus_set()
    win.grab_set()
    return win


def show_wqm_info(parent):
    """網頁按鍵精靈 WQM 資訊窗（Step14K A接線）：關於/模式/錄製模式/
    訊息/綁定模板照 WQM 靜態證據；原版 wqm.exe 本體未復刻，
    連結以系統瀏覽器開啟（降級明說）。"""
    import tkinter as tk
    import webbrowser
    from tkinter import ttk
    win = tk.Toplevel(parent)
    win.title(WQM["about_title"])
    win.transient(parent)
    try:
        import qm_icons
        qm_icons.set_window_icon(win, "app")
    except Exception:
        pass
    ttk.Label(win, text="%s  版本號 %s" % (WQM["version_short"],
                                           WQM["version"])).pack(
        anchor="w", padx=16, pady=(12, 2))
    ttk.Label(win, text=WQM["copyright"], justify="left").pack(
        anchor="w", padx=16, pady=2)
    ttk.Label(win, text="模式：%s（托盤選單作 %s）" % (
        "/".join(WQM["modes"]), "/".join(WQM["tray_modes"])),
        justify="left").pack(anchor="w", padx=16, pady=2)
    for _key in ("web", "simulate"):
        name, desc = WQM["record_modes"][_key]
        ttk.Label(win, text="%s：%s" % (name, desc), wraplength=520,
                  justify="left").pack(anchor="w", padx=16, pady=2)
    ttk.Label(win, text="錄製選項：%s" % "、".join(
        WQM["record_modes"]["options"])).pack(anchor="w", padx=16, pady=2)
    text = tk.Text(win, width=72, height=8, wrap="word")
    text.insert("1.0", "綁定腳本模板（WQM .rdata 原文）：\n"
                + wqm_bind_script("瀏覽器進程名",
                                  WQM["messages"]["bind_wrong"])
                + "\n\n本復刻版未內含 wqm.exe 本體；網頁腳本請用"
                  "Plugin.Web 命令（需 Chrome 除錯埠）。")
    text.configure(state="disabled")
    text.pack(padx=16, pady=8)
    bar = ttk.Frame(win)
    bar.pack(pady=(0, 12))
    buttons = []
    for label, url in (("WQM首頁", WQM["urls"]["index"]),
                       ("WQM幫助", WQM["urls"]["help"]),
                       ("獲取腳本", WQM["urls"]["get_script"])):
        btn = ttk.Button(bar, text=label,
                         command=lambda u=url: webbrowser.open(u))
        btn.pack(side="left", padx=4)
        buttons.append(btn)
    ok_btn = ttk.Button(bar, text="確定", width=12,
                        command=win.destroy)
    ok_btn.pack(side="left", padx=4)
    # Step16B：tab 序照按鈕視覺序、Esc/Enter 關閉、焦點確定
    dialog_keys(win, buttons + [ok_btn], focus=ok_btn,
                on_escape=win.destroy, on_return=win.destroy)
    win.grab_set()
    return win


# ---------------------------------------------------------------- Step15C
# 反編譯查證（前四輪清單未涵蓋）：主 exe ASCII 字串中的 qmacro.ini
# 額外鍵（樣本 qmacro.ini 13 區段 39 鍵之外）、STRING 未用訊息、
# plugin ini 簽名原文差異、MENU 570、Recorder DIALOG 100。
# 原版 exe/DLL 僅靜態解析，未執行、未用 Wine。推定處明標。

# qmacro.ini 額外鍵：(區段, 鍵, settings 欄位, 型別, 證據/推定)
# 證據：按鍵精靈9.exe ASCII 字串 "MacroEditor\\BlankLineAutoDel" 等
# section\\key 形式（與樣本 [MacroEditor] ScriptLineRecomposeTips
# 形式一致）；裸鍵名（HotkeyMode/HotkeyBeep/ProcessPriority 等）
# 區段無直接證據，依字串相鄰區段名推定，已逐項標明。
QMACRO_EXTRA_KEYS = (
    ("MacroEditor", "BlankLineAutoDel", "editor_strip_blank", "int",
     "exe 字串 MacroEditor\\BlankLineAutoDel；DIALOG 238 自動縮進時去除空行"),
    ("MacroEditor", "BlankLineAutoDelTips", "blank_line_auto_del_tips",
     "int", "exe 字串 MacroEditor\\BlankLineAutoDelTips；STRING 62325 提示只顯示一次"),
    ("MacroEditor", "ScriptLineRecomposeOpen", "script_line_recompose_open",
     "int", "exe 裸鍵名 ScriptLineRecomposeOpen，區段推定 MacroEditor（相鄰 ScriptLineRecomposeTips）"),
    ("MacroEditor", "TempBackupMacroFileInterval", "auto_save_interval",
     "int", "exe 裸鍵名，區段推定 MacroEditor；對映自動保存間隔（分鐘）為推定"),
    ("MacroEditor", "ExportCommentsFile", "export_annotation", "int",
     "exe 裸鍵名，區段推定 MacroEditor；DIALOG 238 導出批注檔"),
    ("MacroEditor", "TextViewFont", "editor_font", "font",
     "exe 裸鍵名，區段推定 MacroEditor；值格式無證據，推定 family,size,bold"),
    ("Backup", "CreateBackupMacroFile", "auto_backup_on_save", "int",
     "exe 裸鍵名，區段推定 Backup；DIALOG 238 使用自動備份功能"),
    ("Backup", "MacroBackupFolder", "backup_dir", "str",
     "exe 裸鍵名＋相鄰預設值 script_backup，區段推定 Backup"),
    ("Backup", "MacroBackupTime", "auto_backup_periodic", "int",
     "exe 裸鍵名，區段推定 Backup；對映定期備份四選項序號為推定"),
    ("Backup", "LastMacroBackupTime", "last_backup_date", "str",
     "exe 字串 Backup\\LastMacroBackupTime；相鄰 %Y%m%d/%Y-%m-%d.zip"),
    ("General", "HotkeyMode", "hotkey_mode", "int",
     "exe 裸鍵名（相鄰 \\\\qmacro.ini），區段推定 General；DIALOG 238 熱鍵模式五式"),
    ("General", "HotkeyBeep", "sound_tip", "int",
     "清單15E 證實：GetPrivateProfileIntA(\"General\",\"HotkeyBeep\",預設1)@0x4965EB，區段非推定；DIALOG 238 啟動、暫停、停止腳本時發音提示，Beep 頻率表見 qm_win32.HOTKEY_BEEP_TONES"),
    ("General", "ProcessPriority", "run_priority", "int",
     "exe 裸鍵名，區段推定 General；DIALOG 238 運行優先順序最低..最高"),
    ("General", "SystemLog", "system_log", "int",
     "exe 字串 General\\SystemLog（相鄰 qmacro.log）"),
    ("EditWndStatus", "DisableMacroEditPrompt", "disable_macro_edit_prompt",
     "int", "exe 字串 EditWndStatus\\DisableMacroEditPrompt；STRING 61892 小技巧 command:disable_macro_edit_prompt"),
    ("EditWndStatus", "DisableMacroSourcePrompt",
     "disable_macro_source_prompt", "int",
     "exe 字串 EditWndStatus\\DisableMacroSourcePrompt；STRING 61891 command:disable_macro_source_prompt"),
    ("EditWndStatus", "CurrentViewTab", "editor_current_view_tab", "int",
     "exe 裸鍵名，區段推定 EditWndStatus（相鄰 LeftHelperTab）"),
    ("EditWndStatus", "LeftHelperTab", "editor_left_helper_tab", "int",
     "exe 裸鍵名，區段推定 EditWndStatus"),
    ("EditWndStatus", "MacroInfoAutoHide", "editor_macro_info_auto_hide",
     "int", "exe 裸鍵名，區段推定 EditWndStatus"),
    ("EditWndStatus", "CommandAutoHide", "editor_command_auto_hide", "int",
     "exe 裸鍵名，區段推定 EditWndStatus"),
    ("Debug", "LastWatchVarList", "debug_last_watch_vars", "str",
     "exe 字串 Debug\\LastWatchVarList"),
    # 清單37C 新版（2014）qmacro.ini 新增鍵（證據 newver REPORT
    # §18 與隨附 qmacro.ini 原文；預填值見 qm_script 修剪預設，
    # 沒改不產生 ini）。ProcessPriority/HotkeyMode/HotkeyBeep
    # 已在上方 General 三鍵；EnableAll/DisableAll 在
    # qm_script.qmacro_hotkeys（[SysHokey] 打包值）。
    ("MacroGuide", "IsHideGuide", "macro_guide_hide", "int",
     "新版 qmacro.ini [MacroGuide] IsHideGuide=0"),
    ("PatchUpdate", "PatchCheck", "patch_check", "int",
     "新版 qmacro.ini [PatchUpdate] PatchCheck=0"),
    ("ToolBarPublishActionID", "PublishActionID", "publish_action_id",
     "int", "新版 qmacro.ini [ToolBarPublishActionID] PublishActionID=1"),
)

# 普通視圖代碼顏色：exe 字串 MacroViewSentenceColors +
# SentenceColorType%d，分類照 STRING 62244 十二類順序（推定對映）；
# 值格式無證據，推定 RRGGBB 十六進位（相鄰字串 %06X）。
SENTENCE_COLOR_KEYS = (
    "color_error", "color_comment", "color_uservar", "color_call",
    "color_text", "color_stop", "color_condition", "color_jump",
    "color_label", "color_loop", "color_control", "color_sub",
)
SENTENCE_COLOR_SECTION = "MacroViewSentenceColors"
# 清單37C 新版顏色區段：MacroViewSentenceColors 13 色（多
# SentenceColorType12）、EditScriptViewCodeColors 6 色；新版
# 隨附 ini 值為十進位 COLORREF（BGR，如 255=紅、16711680=藍），
# 讀取時轉 #rrggbb，寫回維持本復刻版 RRGGBB 十六進位。
EDIT_COLOR_KEYS = tuple("edit_color_%d" % i for i in range(6))
EDIT_COLOR_SECTION = "EditScriptViewCodeColors"
_COLOR_SECTIONS = (
    (SENTENCE_COLOR_SECTION, "SentenceColorType",
     SENTENCE_COLOR_KEYS + ("color_sentence_12",)),
    (EDIT_COLOR_SECTION, "EditScriptViewCodeColorType", EDIT_COLOR_KEYS),
)


def _parse_ini_color(raw):
    """ini 顏色值 → #rrggbb；接受 RRGGBB 十六進位（本復刻版）
    與十進位 COLORREF BGR（新版隨附 ini）。無法解析回 None。"""
    text = str(raw).strip().lstrip("#")
    if len(text) == 6:
        try:
            int(text, 16)
            return "#" + text.lower()
        except ValueError:
            pass
    try:
        value = int(float(text))
    except (TypeError, ValueError, OverflowError):
        return None
    if not 0 <= value <= 0xFFFFFF:
        return None
    return "#%02x%02x%02x" % (value & 0xFF, (value >> 8) & 0xFF,
                               (value >> 16) & 0xFF)


def qmacro_extra_apply(data, settings):
    """qmacro.ini dict → settings 就地套用額外鍵（有鍵才覆寫）。

    回傳實際套用的 settings 欄位清單。型別轉換失敗保留原值，
    不編造預設。editor_font 拆為 family/size/bold 三欄。
    """
    applied = []
    if not data:
        return applied
    lowered = {}
    for sec, items in data.items():
        for key, value in (items or {}).items():
            lowered[(str(sec).lower(), str(key).lower())] = value
    for section, key, field, kind, _evidence in QMACRO_EXTRA_KEYS:
        raw = lowered.get((section.lower(), key.lower()))
        if raw is None:
            continue
        if kind == "int":
            try:
                value = int(float(str(raw).strip()))
            except (TypeError, ValueError, OverflowError):
                continue
            # 清單9：熱鍵模式只有 DIALOG 238 五式（0–4）、運行優先
            # 順序最低..最高六級（0–5）、發音提示為勾選（0/1），
            # ini 越界值夾限不讓 UI/監聽器拿到非法模式。
            if field == "hotkey_mode":
                value = max(0, min(4, value))
            elif field == "run_priority":
                value = max(0, min(5, value))
            elif field == "sound_tip":
                value = 1 if value else 0
            settings[field] = value
        elif kind == "font":
            parts = [p.strip() for p in str(raw).split(",")]
            if parts and parts[0]:
                settings["editor_font_family"] = parts[0]
            if len(parts) > 1:
                try:
                    settings["editor_font_size"] = max(
                        8, min(24, int(float(parts[1]))))
                except (TypeError, ValueError):
                    pass
            if len(parts) > 2:
                settings["editor_font_bold"] = \
                    1 if parts[2] in ("1", "True", "true") else 0
        else:
            settings[field] = str(raw)
        applied.append(field)
    for section, prefix, fields in _COLOR_SECTIONS:
        for index, field in enumerate(fields):
            raw = lowered.get((section.lower(),
                               ("%s%d" % (prefix, index)).lower()))
            if raw is None:
                continue
            color = _parse_ini_color(raw)
            if color is None:
                continue
            settings[field] = color
            applied.append(field)
    return applied


def qmacro_extra_extract(settings):
    """settings → qmacro.ini dict 片段（額外鍵寫回用）。"""
    out = {}
    for section, key, field, kind, _evidence in QMACRO_EXTRA_KEYS:
        if kind == "font":
            value = "%s,%s,%s" % (
                settings.get("editor_font_family", "Consolas"),
                settings.get("editor_font_size", 11),
                settings.get("editor_font_bold", 0))
        elif field in settings:
            value = str(settings[field])
        else:
            continue
        out.setdefault(section, {})[key] = value
    for section, prefix, fields in _COLOR_SECTIONS:
        for index, field in enumerate(fields):
            if field in settings:
                out.setdefault(section, {})[
                    "%s%d" % (prefix, index)] = \
                    str(settings[field]).lstrip("#").upper()
    return out


# STRING 未用訊息（主 exe STRING 表原文，%s/%d 為原版格式）
STRING_MESSAGES = {
    61930: "請先選擇一個腳本！",
    61947: "腳本的注釋內容已經修改，要保存嗎？",
    61950: "這個腳本還沒有編寫注釋，建議您編輯這個腳本，填寫自己的注釋",
    61998: "檢查有效視窗",
    62002: "這個資料夾裡面還有腳本，您確定要刪除整個資料夾和裡面的腳本嗎？",
    62005: "點擊這裡訪問按鍵精靈官方網站",
    62020: "保存為點陣圖像",
    62045: "全屏模式",
    62093: "點擊這裡添加",
    62094: "腳本調試",
    62241: "請選擇資料夾",
    62242: "檔已釋放到指定目錄，點擊【確定】會打開釋放檔所在的資料夾。",
    62245: "已有同名檔存在，是否覆蓋？",
    62247: "您選擇了%d個項目",
    62252: "刷新列表",
    62273: "請選擇一個或多個腳本運行。",
    62274: "該資源已存在，是否需要覆蓋？",
    62275: "資源導入失敗。",
    62276: "資源已導入成功。",
    62280: "您確定要中止腳本 %s？",
    62288: "附件資訊",
    62297: "基本設置\n編輯器設置",
    62299: "設置成功",
    62300: "影像檔不存在",
    62308: "您選擇的檔不存在，不能添加，請重新選擇",
    62310: "退出後將會同時關閉軟體，是否確認退出？",
    62325: ("自動縮進支援縮進時去除空行的功能，你是否需要在縮進時去除空行？\n"
            "注意：本提示只顯示一次，亦可在【設置】->【腳本格式】中設置。"),
    62327: "已有同名附件檔存在，是否覆蓋？",
    # Step16B：前五輪未接線 STRING（原文照 main_dialogs.txt）
    32765: "查找...",
    32766: "查找並替換...",
    61908: "目前執行到第%d條語句",
    61909: "腳本已經停止執行",
    62030: "#1001：沒有選擇腳本檔案！",
    62038: "恭喜您，小精靈製作成功！\n%s\n是否打開生成小精靈所在的資料夾？",
    62049: "已暫停到第%d行的中斷點上",
    62142: "#1024：你所保存的路徑不在按鍵精靈的QMScript目錄下，請確認路徑！",
    62159: "您的腳本存在錯誤，無法正常運行。\n\n您需要現在就打開腳本編輯器查看錯誤嗎？",
    62160: "出現問題，加密不成功。",
    62161: "加密已成功完成。",
    62162: ("腳本 \"%s\" 存在錯誤，不能加入小精靈。\n"
            "您 <確定> 要忽略這個腳本，繼續用其他腳本製作小精靈？\n"
            "還是 <取消> 製作小精靈並查看錯誤情況？"),
    62221: "已有同名命令庫檔存在,是否覆蓋?",
    62222: "刪除所選中命令庫,您確認嗎?",
    62302: "請選擇.OCX文件！",
    62305: ("點擊確定將直接設置界面，是否繼續？ \n"
            "或者您可以通過腳本屬性->其他->設置界面來進行設置。"),
    62314: "控件命名不合法或者存在重名，請重新命名。",
    62323: ("#1017：導出命令庫出錯！您可以在按鍵精靈QMScript目錄下的"
            "Lib目錄中直接複製.qml檔進行導出。"),
    62324: "導出命令庫成功！命令庫名是%s\n點擊[確定]會打開導出命令庫所在的資料夾。",
    61936: "點擊這裡瀏覽按鍵精靈腳本網\n可以直接從網站下載腳本",
    62028: "免費按鍵精靈腳本",
    33020: "按鍵精靈學習資料\n學習中心",
    # 清單7：main_dialogs.txt STRING 原文未入表者（接線見
    # qm_tools 附件/錄製、qm_runner 中止熱鍵、qm_designer 新建腳本）
    61926: "#1015：沒有找到腳本檔案！",
    61963: "腳本暫停，按任意鍵繼續",
    61964: "檢測上次按過的鍵",
    61965: "腳本暫停，按任意滑鼠鍵繼續",
    61966: "檢測上次按過的滑鼠鍵",
    61984: "#1025：為了腳本的安全性，可執行程式不能作為腳本附件！",
    62032: "#1028：沒有指定中止熱鍵！",
    62053: "當前腳本檔案已經改變，是否將更改保存到 %s?",
    62248: ("腳本檔案名已存在或者命名不合法，請重新命名。\r\n"
            "命名不能包含下列任何字元之一：\r\n\\ / : * ? \" < > |"),
    62253: "沒有找到 %s",
    62254: "%s 不存在，或者是無效目錄。",
    62307: "是否保存錄製的腳本資訊？",
}

# STRING 檔案篩選原文（MFC 格式，顯示名|*.ext|...||）
STRING_FILE_FILTERS = {
    62085: "ActiveX控件(*.ocx)|*.ocx|所有檔(*.*)|*.*||",
    62136: "腳本檔案(*.Q)|*.Q||",
    62279: "BMP影像檔|*.bmp|GIF影像檔|*.gif|JPG影像檔|*.jpg;*.jpeg|所有檔|*.*||",
    62337: "加密腳本檔案(*.QME)|*.QME||",
}


def tk_filetypes(string_id):
    """STRING 篩選原文 → tkinter filetypes [(顯示名, 模式), ...]。"""
    # 清單7：未知 STRING 篩選 id 原 KeyError 崩潰，改回空清單
    # 清單9：非數字 id 亦回空清單不崩潰
    try:
        string_id = int(string_id)
    except (TypeError, ValueError):
        return []
    raw = STRING_FILE_FILTERS.get(string_id, "")
    parts = [p for p in raw.split("|")]
    out = []
    for i in range(0, len(parts) - 1, 2):
        label, pattern = parts[i].strip(), parts[i + 1].strip()
        if label and pattern:
            out.append((label, pattern.replace(";", " ")))
    return out


# STRING 61952 模擬方式 / 62009 啟動顯示 / 62013 熱鍵功能 /
# 62016 抓取模式 / 62244 代碼顏色分類（原文順序）
SIM_MODES = ("普通模擬方式", "超級模擬方式", "硬體模擬方式(不支援USB介面)")
STARTUP_VISIBILITY = ("啟動時顯示按鍵精靈視窗", "啟動時隱藏按鍵精靈視窗")
HOTKEY_FUNCTIONS = ("中止全部腳本運行", "全部腳本有效", "全部腳本無效",
                    "單步調試熱鍵", "步過調試熱鍵")
PICKER_CAPTURE_MODES = ("抓坐標和顏色", "只抓坐標", "只抓顏色")
SENTENCE_COLOR_CATEGORIES = (
    "語句錯誤", "注釋", "自定義變數", "調用/滑鼠/鍵盤", "標準文本",
    "腳本停止/VBS執行塊", "判斷", "跳轉", "標記", "循環",
    "其它控制", "副程式/函數")

# MENU 570（小精靈腳本清單右鍵，推定歸屬）：查看腳本/粘帖/全選
PACKAGE_LIST_MENU = ("查看腳本", "粘帖", "全選")

# Step16B：主視窗腳本屬性面板欄位說明（STRING 61991/61992/61994/
# 61997/62007/62024/62040/62084 原文；原版截圖右下灰框為說明區，
# 欄位對映依標籤同名推定）。鍵為主視窗 _prop_state 欄位名。
PROP_DESCRIPTIONS = {
    "begin": "定義腳本的啟動熱鍵。當按下這個熱鍵的時候，按鍵精靈將會啟動這個腳本",      # 61991
    "pause": "定義腳本的暫停/繼續熱鍵。在腳本運行的時候按下這個熱鍵，可以暫停腳本的運行。再次按下，可以繼續暫停的腳本",  # 61992
    "stop": "定義當前腳本的中止熱鍵。當按下這個腳本的時候，如果這個腳本正在運行，則運行會中止",  # 62007（原文「按下這個腳本」照錄）
    "all_stop": "定義所有腳本的中止熱鍵。當按下這個熱鍵的時候，所有正在運行的腳本都會中止",  # 61994
    "run_once": "選中此項，在一個腳本還沒有運行結束之前，將暫時禁止這個腳本再次啟動",  # 61997
    "repeat_type": "可以指定腳本反復執行、執行一定的次數或者執行一定的時間",  # 62024
    "repeat_num": "可以指定腳本反復執行、執行一定的次數或者執行一定的時間",  # 62024
    "auto": "選中此項，腳本在載入後會自動運行，不需要按啟動熱鍵",  # 62040
    "uservar": ("腳本在運行之前出現的界面，由腳本使用者操作並配置腳本運行參數。"
                "可以用按鍵精靈製作界面，也可以按照範本用VB製作ActiveX控件作為界面"),  # 62084
}

# Step16B：設計器工具列提示（STRING 33021-33035/33067/33068 原文，
# 格式「短提示\n狀態列說明」）。第一組置中鈕對映 33068 居中對齊/
# 33067 中間對齊、第二組對映 33028 水準居中/33029 垂直居中，
# 依 STRING 編號群組與工具列順序推定。
DESIGNER_ALIGN_TIPS = {
    "left": "左對齊\n所有選中的控件左對齊",          # 33021
    "right": "右對齊\n所有選中的控件右對齊",          # 33022
    "top": "頂端對齊\n所有選中的控件頂端對齊",        # 33023
    "bottom": "底部對齊\n所有選中的控件底部對齊",      # 33024
    "eqw": "同樣寬度\n所有選中的控件設為同樣的寬度",   # 33025
    "eqh": "同樣高度\n所有選中的控件設為同樣的高度",   # 33026
    "eqboth": "同樣寬度和高度\n所有選中的控件設為同樣的寬度和高度",  # 33027
    "hcenter2": "水準居中\n所有選中的控件水準居中放置",  # 33028
    "vcenter2": "垂直居中\n所有選中的控件垂直居中放置",  # 33029
    "hspace": "水準等距放置\n水準等間距放置所有選中的控件",  # 33030
    "vspace": "垂直等距放置\n垂直等間距放置所有選中的控件",  # 33031
    "preview": "預覽\n預覽",                          # 33032
    "setup": "將當前正在編輯的界面設為腳本的設置界面\n將當前正在編輯的界面設為腳本的設置界面",  # 33033
    "delete": "刪除\n刪除選中的控件（Delete鍵）",      # 33035
    "vcenter": "中間對齊\n所有選中的控件垂直居中對齊",  # 33067
    "hcenter": "居中對齊\n所有選中的控件水準居中對齊",  # 33068
}


def dialog_keys(win, widgets=(), focus=None, on_escape=None,
                on_return=None):
    """對話框鍵盤接線（Step16B）：tab 順序照 widgets（DIALOG 模板
    控件順序）、Esc 取消、Enter 預設鈕、初始焦點 focus。

    與主視窗/編輯器 _dialog_keys 同語意，供 qm_help/qm_tools/
    qm_designer 對話框共用；widgets 內 None 自動略過。"""
    order = [w for w in widgets if w is not None]
    for index, widget in enumerate(order):
        def _tab(_event, i=index, step=1):
            order[(i + step) % len(order)].focus_set()
            return "break"
        widget.bind("<Tab>", lambda e, i=index: _tab(e, i, 1))
        widget.bind("<Shift-Tab>", lambda e, i=index: _tab(e, i, -1))
        widget.bind("<ISO_Left_Tab>", lambda e, i=index: _tab(e, i, -1))
    if on_escape is not None:
        win.bind("<Escape>", lambda _e: (on_escape(), "break")[1])
    if on_return is not None:
        win.bind("<Return>", lambda _e: (on_return(), "break")[1])
    target = focus if focus is not None else (order[0] if order else None)
    if target is not None:
        win.after_idle(target.focus_set)
    return win
# Recorder.exe DIALOG 100 / STRING 101（簡體原文，顯示轉繁體）
RECORDER_ABOUT = {
    "menu": "關於 Recorder(&A)...",
    "title": "關於 Recorder",
    "version": "Recorder，1.0 版",
    "copyright": "Copyright (C) 2011",
}

# Web.dll 字串別名說明（對映推定，見 qm_plugins.PLUGIN_METHOD_ALIASES）
for _alias, _target in (("GoBack", "Back"), ("GoForward", "Forward"),
                        ("NewTab", "TabNew"), ("GotoTab", "TabGoto"),
                        ("CloseTab", "TabClose")):
    _text = PLUGIN_HELP.get("Plugin.Web.%s" % _target, "")
    if _text:
        PLUGIN_HELP["Plugin.Web.%s" % _alias] = \
            _text + "\n（Web.dll 字串別名，對映 Plugin.Web.%s 為推定）" % _target
        _LOOKUP["plugin.web.%s" % _alias.lower()] = \
            PLUGIN_HELP["Plugin.Web.%s" % _alias]


def show_update_reminder(parent, on_confirm=None):
    """提醒更新對話框（DIALOG 1000「提醒更新..」180x167）。

    標籤照模板：請選擇需要更新安裝的專案:/清單/說明:/確 定。
    本復刻不連線檢查新版，清單只列本機版本與降級說明，
    不假裝有新版；確定鈕回呼由主視窗開官網（推定）。
    """
    import tkinter as tk
    from tkinter import ttk
    win = tk.Toplevel(parent)
    win.title("提醒更新..")
    win.resizable(False, False)
    win.transient(parent)
    ttk.Label(win, text="請選擇需要更新安裝的專案:").pack(
        anchor="w", padx=11, pady=(7, 2))
    lst = tk.Listbox(win, height=3, width=34)
    lst.insert("end", "按鍵精靈 9.51.11790（本復刻版）")
    lst.selection_set(0)
    lst.pack(padx=11, pady=2)
    ttk.Label(win, text="說明:").pack(anchor="w", padx=11, pady=(6, 0))
    ttk.Label(win, wraplength=240, justify="left",
              text="本復刻版不連線檢查新版；點「確 定」前往官網查看。").pack(
                  anchor="w", padx=11, pady=2)
    bar = ttk.Frame(win)
    bar.pack(pady=(6, 10))

    def _ok():
        win.destroy()
        if on_confirm is not None:
            on_confirm()
    ok_btn = ttk.Button(bar, text="確 定", width=12, command=_ok)
    ok_btn.pack(side="left", padx=4)
    cancel_btn = ttk.Button(bar, text="取消", width=12,
                            command=win.destroy)
    cancel_btn.pack(side="left", padx=4)
    # Step16B：tab 序清單→確 定→取消（DIALOG 1000 控件序）、
    # Enter/清單雙擊=確 定（雙擊為推定）、Esc=取消、焦點清單
    lst.bind("<Double-1>", lambda _e: _ok())
    dialog_keys(win, [lst, ok_btn, cancel_btn], focus=lst,
                on_escape=win.destroy, on_return=_ok)
    win.grab_set()
    return win


# ============================================================ 清單32A
# DIALOG 13 無對應（evidence31_dialogs_online.md §1/§3、analyze27_out
# 逐控件 dump；原版僅靜態分析未執行）。376/572/594/1003/193/471 做
# 本機降級對話框：原版標題/文字/DU 座標照模板換算（x 1DU=1.5px、
# y 1DU=1.625px，MS Sans Serif 8pt/96DPI 基準，實際 px 隨字體/DPI
# 變屬推定），WebBrowser 區明標本機降級、不連原版伺服器、不假裝
# 載入/下載/檢測；本復刻版免費開源，本機功能直接可用。
# 129/216/475（推定廣告條/WebBrowser 子窗格）與 163/1005
# （用途未解）只留證據常數，不做假 UI。清單33C：229 證實為
# 自定義界面宿主空窗格、593 證實為升級檢查等待窗（GIF 596），
# 593 做本機降級窗（不連線檢測、不下載 ver10.xml）。
DIALOG_DU_X = 1.5
DIALOG_DU_Y = 1.625


def dialog_du_rect(x, y, w=None, h=None):
    """DIALOG 模板 DU 座標 → px (x, y, w, h)；w/h None 時回 None。"""
    return (round(x * DIALOG_DU_X), round(y * DIALOG_DU_Y),
            None if w is None else round(w * DIALOG_DU_X),
            None if h is None else round(h * DIALOG_DU_Y))


# 13 缺全表：status 證實/推定/未解；implemented=False 者不做假 UI。
DIALOG_32A_EVIDENCE = {
    129: {"size_du": (1920, 20), "title": "", "implemented": False,
          "status": "推定：主視窗頂部 WebBrowser 廣告/公告條"
                    "（id1182 全寬、id1103 按鈕、id1314 小瀏覽器，全隱藏）；"
                    "確切用途/觸發未解，不做假 UI"},
    163: {"size_du": (354, 28), "title": "", "implemented": False,
          "status": "未解：TabControl id1102 隱藏＋ComboBox id1215＋分隔線，"
                    "無標題無文字；清單33C 掃 .text 無 CDialog ctor/"
                    "Create(163) 引用（push 163 皆非模板建立）；"
                    "清單35D MFC message map 全掃 id1215 無 handler、"
                    "全表無 TCN_SELCHANGE/SELCHANGING handler、"
                    "id1102 兩 handler 分屬 DIALOG 597/149，"
                    "疑舊版殘留模板（推定），不做假 UI"},
    193: {"size_du": (398, 305), "title": "瀏覽按鍵精靈網",
          "implemented": True,
          "status": "證實：後退/前進/停止/刷新/首頁 47x18DU＋"
                    "WebBrowser id1141 (0,237,398,68)DU；本機降級不連線"},
    216: {"size_du": (534, 20), "title": "", "implemented": False,
          "status": "推定：工具列 WebBrowser 條（id1103 按鈕＋"
                    "id1254 WebBrowser 隱藏）；確切用途未解，不做假 UI"},
    229: {"size_du": (16, 2), "title": "", "implemented": False,
          "status": "證實：自定義界面宿主空窗格——主框架建立後"
                    "MoveWindow(17,17,605,246)（0x43e120 Create(229)、"
                    "0x43e146），605x246 與 DIALOG 266 群組句"
                    "「界面最佳尺寸支援605X246像素」一致；現版設計器"
                    "面板已承載此區，不另做假 UI"},
    376: {"size_du": (187, 46), "title": "", "implemented": True,
          "status": "證實：「正在編譯腳本，請耐心等候...」(13,9)DU＋"
                    "ProgressBar id1273 (13,25,161,14)DU"},
    471: {"size_du": (400, 267), "title": "按鍵精靈", "implemented": True,
          "status": "證實：通用 WebBrowser id1155 (0,0,318,214)DU，"
                    "神盾/購買/會員功能/退出四模式（evidence30 §2.3）；"
                    "本機降級不連線"},
    475: {"size_du": (206, 114), "title": "", "implemented": False,
          "status": "推定：WebBrowser 子窗格（id1310＋隱藏 id1314）；"
                    "用途未解，不做假 UI"},
    572: {"size_du": (187, 46), "title": "", "implemented": True,
          "status": "證實：「正在下載，請耐心等候...」(7,9)DU＋"
                    "ProgressBar id1231 (7,25,173,14)DU；"
                    "本機降級僅供本機工作進度，不連網下載"},
    593: {"size_du": (187, 96), "title": "", "implemented": True,
          "status": "證實：升級檢查等待窗——ctor 0x4796f0 push 593、"
                    "控件 id1334 載入 GIF 資源 596（416x21）並依圖"
                    "尺寸縮窗、SetTimer 1000ms、執行緒下載 "
                    "ver10.xml 至 tmpver10.xml 後 PostMessage "
                    "0x473/0x474（0x479870/0x479b30）；本機降級"
                    "不連線檢測、不下載"},
    594: {"size_du": (315, 185), "title": "自動升級", "implemented": True,
          "status": "證實：已檢測到新版本句 id1005＋說明 Edit id1004＋"
                    "下載進度/ProgressBar id1231＋取消 id1335；"
                    "本機降級不檢測不下載"},
    1003: {"size_du": (312, 193), "title": "軟體升級", "implemented": True,
           "status": "證實：正在檢測句 id1005＋啟動時自動檢查升級 id1305＋"
                     "說明 Edit id1004，升 級/下載進度初始隱藏、退 出 id2；"
                     "本機降級不連線檢測"},
    1005: {"size_du": (60, 42), "title": "", "implemented": False,
           "status": "未解：空彈窗（0 控件，style 0x96c800c0）；"
                     "清單33C 掃 .text push 1005 皆為控件 id1005 的"
                     "DDX_Control（DIALOG 1000/594/1003 說明句），"
                     "無模板建立引用；清單35D message map id1005 "
                     "無 handler，不做假 UI"},
}

# 清單35D 廣告 schema 完整化（evidence35 §3；模板 .mt9 靜態分析，
# 原版只靜態分析未執行）。第一階段分類元素名經 Blowfish 加密
# 字串靜態解密證實（key "password"，解密 0x41f610）；根元素名
# 程式不檢查（只遍歷子元素按分類名比對）。begintime/endtime
# 兩端皆含已證實（now>endtime 或 now<begintime 才跳過，
# 0x401e17-0x401e4d）；任一為空保留該筆。XML 編碼/日期格式
# 未解。本復刻版不連線、不抓 adurl，僅本機降級呈現；
# 清單44 已併入 qm_runner：只認根子元素六分類、逐類選筆/
# 本機降級呈現、有效期狀態分開記錄（evidence44_ad_message）。
AD_SCHEMA_35D = {
    "source_url": "http://ad.vrbrothers.com/qmacro/v9/cht/ad-mymacro.xml",
    "local_dir": "adcon\\",
    "root_element_checked": False,
    "categories": (
        {"type": 0, "element": "pop", "attrs": ("url",),
         "pick": "random", "use": "彈出廣告視窗"},
        {"type": 1, "element": "banner", "attrs": ("url",),
         "pick": "random", "use": "橫幅廣告下載/顯示"},
        {"type": 2, "element": "bro_ads", "attrs": ("desc", "clickurl"),
         "pick": "sequential", "use": "文字條廣告"},
        {"type": 3, "element": "newswndad",
         "attrs": ("newswndurl", "title"), "pick": "random",
         "use": "新聞視窗廣告（title 作視窗名）"},
        {"type": 4, "element": "othersoft",
         "attrs": ("downloadurl", "title", "ver"), "pick": "first",
         "use": "其他軟體/更新下載（ver atoi 比對）"},
        {"type": 5, "element": "staticad", "attrs": ("adurl",),
         "pick": "first", "use": "第二階段 XML 來源"},
    ),
    "common_attrs": ("begintime", "endtime"),
    "validity": "begintime<=now<=endtime（兩端皆含，證實）；"
                "任一為空保留（證實）；日期格式/無法解析行為未解",
    "stage2": {"parent": "ads", "item": "ad",
               "child_text": {"title": "desc", "curl": "clickurl"},
               "note": "ad/title、ad/curl 子元素文字轉寫為 bro_ads "
                       "的 desc/clickurl 屬性後顯示（模板專屬）"},
    "encoding": "未解（模板無 encoding 字串）",
    "local_downgrade": "不連線、不抓 adurl；本機 XML 降級呈現明標",
    "implemented_list44": "qm_runner parse_ad_xml/select_ad_items/"
                          "ad_time_status/load_ad_items 已實作六分類",
}

# 清單35D 留言 schema（evidence35 §4）：主程式 ShowMessagePage
# 方案鍵預設 0；模板 DIALOG 154「留言」僅 WebBrowser id1059，
# 成員 +0x90 空→彈 STRING 62055「請先註冊本軟體再使用！」，
# 非空→Navigate 留言頁（無 query），載入後把成員值寫入頁面
# 元素 arg 的 value 屬性。成員填入端/語意（推定小精靈編號/
# 註冊身分）未證實。本版不連線，本機留言降級明標。
MESSAGE_SCHEMA_35D = {
    "scheme_key": "ShowMessagePage",
    "scheme_default": 0,
    "dialog": 154,
    "url": "http://c.nishuoa.com/vrb/leaveword.aspx",
    "arg_element": "arg",
    "arg_attribute": "value",
    "register_text": "請先註冊本軟體再使用！",
    "member": "+0x90 CString（ctor 初始化空字串；填入端未解）",
    "local_downgrade": "不連線；本機留言降級明標",
    "register_gate_list44": "無編號/註冊身分時頁內明標 62055 與"
                            "原版不載入差異，不阻擋本機留言",
}

# 線上服務原版 STRING 原文（evidence31 §3.1/§3.2；tooltip\n短名）。
ONLINE_ORIGINAL_TEXTS = {
    32815: "學習中心\n學習中心",
    32818: "註冊用戶可以查看會員專區，大量豐富的內容等著您！\n會員",
    32841: "到網上購買你需要的腳本\n買腳本",
    32974: "賣腳本\n賣腳本",
    33020: "按鍵精靈學習資料\n學習中心",
    33047: "資源庫\n資源庫",
    33050: "會員增值服務功能，提供精品插件、命令庫等資源下載\n資源庫",
    61936: "點擊這裡瀏覽按鍵精靈腳本網\n可以直接從網站下載腳本",
    61945: "會員專區",
    62028: "免費按鍵精靈腳本",
}

# DIALOG 471 四模式原版 URL（evidence30 §2.3）：僅作證據記錄，
# 本復刻版絕不自動連線/載入；local 為本機降級說明（復刻追加）。
WEBBROWSER_471_MODES = (
    {"mode": 0, "name": "神盾",
     "original_url": "http://zy.anjian.com/soft/anjian/"
                     "anjianshieldV1-cht.php",
     "local": "原版此窗載入神盾選型網頁。本復刻版神盾改為本機"
              "用戶態降級（主視窗「神盾」選單選型），不連原版伺服器。"},
    {"mode": 1, "name": "購買",
     "original_url": "http://zy.anjian.com/soft/anjian/"
                     "anjiannotice-cht.php?page=purchase",
     "local": "原版此窗載入購買頁面。本復刻版為免費開源復刻，"
              "無需購買、不連原版伺服器，所有本機功能直接可用。"},
    {"mode": 2, "name": "會員功能",
     "original_url": "http://zy.anjian.com/soft/anjian/"
                     "anjiannotice-cht.php?page=function",
     "local": "原版此窗載入會員功能頁面（會員專區）。本復刻版"
              "免費開源、無會員限制，不連原版伺服器，"
              "所有本機功能直接可用。"},
    {"mode": 3, "name": "退出",
     "original_url": "http://zy.anjian.com/soft/anjian/"
                     "anjianquit-cht.php",
     "local": "原版退出時此窗載入退出頁面。本復刻版不連原版"
              "伺服器；關閉此窗即可，不影響本機功能。"},
)

_DIALOG_FONT = ("微軟正黑體", 9)   # 原版 MS Sans Serif 8pt 對應字級（推定）


def _dialog_window(parent, title, size_du):
    import tkinter as tk
    win = tk.Toplevel(parent)
    win.title(title)
    win.resizable(False, False)
    win.transient(parent)
    width, height = dialog_du_rect(*size_du)[:2]
    win.geometry("%dx%d" % (width, height))
    win._qm_widgets = {}
    return win


def _dialog_place(widget, rect_du):
    px, py, pw, ph = dialog_du_rect(*rect_du)
    widget.place(x=px, y=py, width=pw, height=ph)
    return widget


class ProgressDialogHandle:
    """376/572/594 進度窗把手：進度由呼叫端真實工作回報，
    本把手不自動遞增、不假裝編譯/下載。"""

    def __init__(self, win, bar, label=None, value_label=None):
        self.win = win
        self.bar = bar
        self.label = label
        self.value_label = value_label

    def set_progress(self, value):
        value = max(0, min(100, float(value)))
        self.bar.configure(value=value)
        if self.value_label is not None:
            # 值格式原版無證據（id1336 動態填），百分比為推定
            self.value_label.configure(text="%d%%" % round(value))
        return value

    def set_text(self, text):
        if self.label is not None:
            self.label.configure(text=text)

    def close(self):
        try:
            self.win.destroy()
        except Exception:
            pass


def _show_progress_dialog(parent, dialog_id, text, label_rect, bar_rect):
    import tkinter as tk
    from tkinter import ttk
    info = DIALOG_32A_EVIDENCE[dialog_id]
    win = _dialog_window(parent, info["title"], info["size_du"])
    label = tk.Label(win, text=text, font=_DIALOG_FONT, anchor="w")
    _dialog_place(label, label_rect)
    bar = ttk.Progressbar(win, orient="horizontal", mode="determinate",
                          maximum=100, value=0)
    _dialog_place(bar, bar_rect)
    win._qm_widgets.update({"label": label, "bar": bar})
    win.bind("<Escape>", lambda _e: win.destroy())
    return ProgressDialogHandle(win, bar, label)


def show_compile_progress(parent):
    """DIALOG 376 編譯進度（187x46DU，無標題）：原版文字/座標照
    模板；進度須由呼叫端以 handle.set_progress(0-100) 真實回報，
    完成後 handle.close()，不自動假裝編譯。"""
    return _show_progress_dialog(
        parent, 376, "正在編譯腳本，請耐心等候...",
        (13, 9, 161, 8), (13, 25, 161, 14))


def show_download_progress(parent):
    """DIALOG 572 下載進度（187x46DU，無標題）：本機降級僅供
    本機工作（如本機檔案處理）進度顯示，不連網下載、不假裝下載；
    進度由呼叫端真實回報。原版下載失敗句 STRING 62349
    「網路連接失敗，無法下載，請確定您可以上網，稍後重試。」
    本復刻版不連線故不觸發。"""
    return _show_progress_dialog(
        parent, 572, "正在下載，請耐心等候...",
        (7, 9, 173, 8), (7, 25, 173, 14))


def show_auto_upgrade_dialog(parent, on_cancel=None):
    """DIALOG 594 自動升級（315x185DU）：原版標題/文字/座標照
    模板；本機降級明標未連線檢測、未下載補丁，不假裝已檢測到
    新版本（首句為原版模板原文）。取消鈕關窗並回呼 on_cancel。"""
    import tkinter as tk
    from tkinter import ttk
    win = _dialog_window(parent, "自動升級", (315, 185))
    head = tk.Label(win, font=_DIALOG_FONT, anchor="w",
                    text="已檢測到新版本，開始下載補丁並升級到最新版本。")
    _dialog_place(head, (7, 5, 194, 9))
    note = tk.Text(win, font=_DIALOG_FONT, wrap="word",
                   relief="sunken", borderwidth=1)
    note.insert("1.0",
                "本機降級：本復刻版未連線檢測新版本、未下載任何補丁，"
                "上方為原版 DIALOG 594 模板原文，僅還原版面。\n"
                "本復刻版為免費開源的本機復刻，不連原版伺服器、"
                "不自動升級；如需查看原版資訊，請自行前往官網。")
    note.configure(state="disabled")
    _dialog_place(note, (7, 16, 301, 133))
    prog_label = tk.Label(win, text="下載進度：", font=_DIALOG_FONT,
                          anchor="w")
    _dialog_place(prog_label, (7, 153, 44, 8))
    value_label = tk.Label(win, text="", font=_DIALOG_FONT, anchor="w")
    _dialog_place(value_label, (47, 153, 87, 9))
    bar = ttk.Progressbar(win, orient="horizontal", mode="determinate",
                          maximum=100, value=0)
    _dialog_place(bar, (7, 167, 149, 8))

    def _cancel():
        win.destroy()
        if on_cancel is not None:
            on_cancel()
    cancel_btn = tk.Button(win, text="取消", font=_DIALOG_FONT,
                           command=_cancel)
    _dialog_place(cancel_btn, (243, 160, 56, 15))
    win._qm_widgets.update({"head": head, "note": note, "bar": bar,
                            "value_label": value_label,
                            "cancel": cancel_btn})
    dialog_keys(win, [cancel_btn], focus=cancel_btn, on_escape=_cancel)
    return ProgressDialogHandle(win, bar, head, value_label)


def show_software_upgrade_dialog(parent, auto_check=True,
                                 on_auto_check=None, on_official=None):
    """DIALOG 1003 軟體升級（312x193DU）：原版標題/文字/座標照
    模板，升 級 id1232 與下載進度/ProgressBar 初始隱藏照模板
    （本機降級永不顯示，因未連線檢測、不假裝有新版）。
    啟動時自動檢查升級勾選回呼 on_auto_check(bool) 存設定；
    官網鈕為本機降級追加（原版無此鈕），點擊才回呼 on_official。"""
    import tkinter as tk
    from tkinter import ttk
    win = _dialog_window(parent, "軟體升級", (312, 193))
    head = tk.Label(win, font=_DIALOG_FONT, anchor="w",
                    text="正在檢測最新版本，請稍候...")
    _dialog_place(head, (8, 7, 194, 9))
    auto_var = tk.BooleanVar(value=bool(auto_check))

    def _toggle():
        if on_auto_check is not None:
            on_auto_check(bool(auto_var.get()))
    auto_check_btn = tk.Checkbutton(
        win, text="啟動時自動檢查升級", font=_DIALOG_FONT,
        variable=auto_var, command=_toggle, anchor="w", bd=0,
        highlightthickness=0)
    _dialog_place(auto_check_btn, (219, 6, 88, 10))
    note = tk.Text(win, font=_DIALOG_FONT, wrap="word",
                   relief="sunken", borderwidth=1)
    note.insert("1.0",
                "本機降級：本復刻版不連線檢測最新版本、不下載升級檔，"
                "上方為原版 DIALOG 1003 模板原文，僅還原版面。\n"
                "本復刻版為免費開源的本機復刻，不連原版伺服器；"
                "「啟動時自動檢查升級」僅保存設定，不實際連線檢查。\n"
                "如需查看原版資訊，請點「官網」自行前往。")
    note.configure(state="disabled")
    _dialog_place(note, (8, 19, 295, 138))
    # 初始隱藏控件照模板建立但不 place（原版檢測到新版才顯示）
    upgrade_btn = tk.Button(win, text="升 級", font=_DIALOG_FONT,
                            state="disabled")
    prog_label = tk.Label(win, text="下載進度：", font=_DIALOG_FONT)
    value_label = tk.Label(win, text="", font=_DIALOG_FONT)
    bar = ttk.Progressbar(win, orient="horizontal", mode="determinate",
                          maximum=100, value=0)
    official_btn = tk.Button(
        win, text="官網", font=_DIALOG_FONT,
        command=lambda: on_official() if on_official else None,
        state="normal" if on_official else "disabled")
    _dialog_place(official_btn, (182, 168, 56, 18))
    exit_btn = tk.Button(win, text="退 出", font=_DIALOG_FONT,
                         command=win.destroy)
    _dialog_place(exit_btn, (247, 168, 56, 18))
    win._qm_widgets.update({
        "head": head, "auto_check": auto_check_btn, "note": note,
        "upgrade_hidden": upgrade_btn, "prog_label_hidden": prog_label,
        "value_label_hidden": value_label, "bar_hidden": bar,
        "official": official_btn, "exit": exit_btn})
    dialog_keys(win, [auto_check_btn, official_btn, exit_btn],
                focus=exit_btn, on_escape=win.destroy)
    return win


def show_upgrade_wait_dialog(parent):
    """DIALOG 593 升級檢查等待窗（187x96DU，無標題，單一
    Static id1334 (16,27,21,11)DU）：原版載入 GIF 596 動畫
    （416x21px）並依圖縮窗、背景下載 ver10.xml 檢測升級。
    本機降級明標不連線檢測、不下載、不假裝等待結果；動畫區
    以文字佔位（不內嵌原版 GIF 資源）。"""
    import tkinter as tk
    win = _dialog_window(parent, "", (187, 96))
    label = tk.Label(win, font=_DIALOG_FONT, anchor="w",
                     text="本機降級：原版此窗顯示升級檢查動畫並連線"
                          "檢測新版本。\n本復刻版不連原版伺服器、"
                          "不下載升級資訊，\n所有本機功能直接可用。",
                     justify="left")
    _dialog_place(label, (7, 7, 173, 48))
    close_btn = tk.Button(win, text="關閉", font=_DIALOG_FONT,
                          command=win.destroy)
    _dialog_place(close_btn, (68, 68, 50, 18))   # 降級追加，原版無此鈕
    win._qm_widgets.update({"label": label, "close": close_btn})
    dialog_keys(win, [close_btn], focus=close_btn, on_escape=win.destroy)
    return win


def _webbrowser_degrade_panel(parent, rect_du, text):
    """WebBrowser 區本機降級面板：明標不連線、不載入原版頁面。"""
    import tkinter as tk
    panel = tk.Frame(parent, bg="white", relief="sunken", borderwidth=1)
    _dialog_place(panel, rect_du)
    tk.Label(panel, text=text, font=_DIALOG_FONT, bg="white",
             wraplength=max(200, dialog_du_rect(0, 0, rect_du[2])[2] - 24),
             justify="left", anchor="nw").pack(
                 anchor="nw", padx=12, pady=12)
    return panel


def show_browse_qmacro_dialog(parent, on_official=None):
    """DIALOG 193 瀏覽按鍵精靈網（398x305DU）：工具列五鈕照模板
    座標（後退1/前進49/停止97/刷新145/首頁193，47x18DU）；
    WebBrowser id1141 模板 (0,237,398,68)DU，推定原版執行期
    動態撐滿工具列下方，本機降級面板比照撐滿並明標不連線。
    後退/前進/停止/刷新無內嵌瀏覽器故停用；首頁回降級說明；
    官網鈕為降級追加，點擊才回呼 on_official 開系統瀏覽器。"""
    import tkinter as tk
    win = _dialog_window(parent, "瀏覽按鍵精靈網", (398, 305))
    buttons = {}
    for label, x in (("後退", 1), ("前進", 49), ("停止", 97),
                     ("刷新", 145), ("首頁", 193)):
        btn = tk.Button(win, text=label, font=_DIALOG_FONT,
                        state="normal" if label == "首頁" else "disabled")
        _dialog_place(btn, (x, 1, 47, 18))
        buttons[label] = btn
    panel = _webbrowser_degrade_panel(
        win, (0, 21, 398, 284),
        "本機降級：原版此區為內嵌 WebBrowser 瀏覽按鍵精靈網。\n"
        "本復刻版不內嵌瀏覽器、不連原版伺服器、不假裝載入網頁；"
        "後退/前進/停止/刷新因此停用。\n"
        "本復刻版為免費開源的本機復刻，本機功能直接可用；"
        "如需瀏覽官網，請點下方按鈕以系統瀏覽器開啟。")
    official_btn = tk.Button(
        panel, text="以系統瀏覽器開啟官網", font=_DIALOG_FONT,
        command=lambda: on_official() if on_official else None,
        state="normal" if on_official else "disabled")
    official_btn.pack(anchor="w", padx=12)
    close_btn = tk.Button(win, text="關閉", font=_DIALOG_FONT,
                          command=win.destroy)
    _dialog_place(close_btn, (341, 1, 47, 18))   # 降級追加，原版無此鈕
    win._qm_widgets.update({"buttons": buttons, "panel": panel,
                            "official": official_btn, "close": close_btn})
    dialog_keys(win, [buttons["首頁"], official_btn, close_btn],
                focus=close_btn, on_escape=win.destroy)
    return win


def show_webbrowser_dialog(parent, mode=0):
    """DIALOG 471 通用 WebBrowser（400x267DU，標題「按鍵精靈」）
    四模式：0神盾/1購買/2會員功能/3退出（evidence30 §2.3）。
    WebBrowser id1155 模板 (0,0,318,214)DU，推定原版執行期
    動態撐滿，本機降級面板比照撐滿並明標不連線、不載入原版
    URL（URL 僅存 WEBBROWSER_471_MODES 證據常數）。"""
    import tkinter as tk
    if mode not in (0, 1, 2, 3):
        raise ValueError("DIALOG 471 模式須為 0-3：%r" % (mode,))
    info = WEBBROWSER_471_MODES[mode]
    win = _dialog_window(parent, "按鍵精靈", (400, 267))
    panel = _webbrowser_degrade_panel(
        win, (0, 0, 400, 238),
        "本機降級（%s）：%s" % (info["name"], info["local"]))
    close_btn = tk.Button(win, text="關閉", font=_DIALOG_FONT,
                          command=win.destroy)
    _dialog_place(close_btn, (343, 242, 50, 18))  # 降級追加，原版無此鈕
    win._qm_widgets.update({"panel": panel, "close": close_btn,
                            "mode": mode, "mode_name": info["name"]})
    dialog_keys(win, [close_btn], focus=close_btn, on_escape=win.destroy)
    return win


# ---------------------------------------------------------------- 命令庫 HTML 幫助
# 清單37C：新版 lib 新增 9 支 .html 幫助檔（REPORT §5）；本復刻版
# 不複製原版 html，改由現有 lib/*.qml 即時產生繁體 HTML 幫助頁
# （函數名/參數/前方 // 註解/[Comment] 說明），寫到本機暫存後以
# 系統瀏覽器開啟。加密命令庫（自有格式）經 decode_text 解密後
# 同樣列函數；密碼模式未給密碼者只列檔名並明標無法解析。

def _default_lib_dir():
    import os
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib")


def collect_lib_help(lib_dir=None):
    """掃 lib 目錄 .qml → [{name,path,comment,encrypted,error,
    functions:[{kind,name,params,doc}]}]（依檔名排序）。"""
    import os
    import re
    try:
        from qm_script import decode_text, is_encrypted_qml
    except Exception:
        decode_text = is_encrypted_qml = None
    folder = lib_dir or _default_lib_dir()
    libs = []
    if not os.path.isdir(folder):
        return libs
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".qml"):
            continue
        path = os.path.join(folder, name)
        entry = {"name": os.path.splitext(name)[0], "file": name,
                 "path": path, "comment": "", "encrypted": False,
                 "error": "", "functions": []}
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            entry["error"] = "讀取失敗：%s" % exc
            libs.append(entry)
            continue
        if is_encrypted_qml is not None:
            entry["encrypted"] = bool(is_encrypted_qml(raw))
        try:
            text = decode_text(raw) if decode_text else \
                raw.decode("utf-8", "replace")
        except Exception as exc:
            entry["error"] = str(exc)
            libs.append(entry)
            continue
        comment = re.search(r"(?is)\[Comment\](.*?)(?=\n\[|\Z)", text)
        if comment:
            entry["comment"] = "\n".join(
                line.strip() for line in
                comment.group(1).strip().splitlines() if line.strip())
        body = text.split("[Script]", 1)[1] if "[Script]" in text else text
        pending_doc = []
        for line in body.splitlines():
            stripped = line.strip()
            if stripped.startswith("//"):
                pending_doc.append(stripped[2:].strip())
                continue
            match = re.match(
                r"(?i)(?:Public\s+|Private\s+)?(Sub|Function)\s+"
                r"([^\s(]+)\s*(?:\(([^)]*)\))?", stripped)
            if match:
                entry["functions"].append({
                    "kind": match.group(1).capitalize(),
                    "name": match.group(2),
                    "params": (match.group(3) or "").strip(),
                    "doc": "\n".join(d for d in pending_doc if d)})
            if stripped:
                pending_doc = []
        libs.append(entry)
    return libs


def build_lib_html_help(lib_dir=None):
    """由現有 lib 命令庫產生 HTML 幫助頁文字（繁體、自產內容，
    非原版 html）。含目錄錨點與即時搜尋框。"""
    import html as _html
    libs = collect_lib_help(lib_dir)
    total = sum(len(lib["functions"]) for lib in libs)
    parts = [
        "<!DOCTYPE html><html lang=\"zh-Hant\"><head><meta charset="
        "\"utf-8\"><title>命令庫幫助</title><style>"
        "body{font-family:'Microsoft JhengHei',sans-serif;margin:24px;"
        "color:#222}h1{font-size:20px}h2{font-size:16px;margin-top:28px;"
        "border-bottom:2px solid #2e9be6;padding-bottom:4px}"
        ".func{margin:10px 0 10px 16px}.sig{font-family:Consolas,"
        "monospace;background:#f1f6fb;padding:4px 8px;border-radius:4px}"
        ".doc{white-space:pre-wrap;color:#444;margin:4px 0 0 8px;"
        "font-size:13px}.note{color:#666;font-size:13px}"
        ".err{color:#b00020}input{padding:6px;width:320px}</style>"
        "</head><body>",
        "<h1>命令庫幫助</h1>",
        "<p class=\"note\">本頁由本復刻版依現有 lib 命令庫（.qml）"
        "即時產生，非原版 HTML 幫助檔。共 %d 個命令庫、%d 個函數。"
        "在腳本中以 Import \"lib/命令庫.qml\" 載入，或以 "
        "Lib.命令庫.函數(...) 呼叫。</p>" % (len(libs), total),
        "<input id=\"q\" placeholder=\"搜尋函數…\" oninput=\""
        "var q=this.value.toLowerCase();document.querySelectorAll"
        "('.func').forEach(function(e){e.style.display="
        "e.textContent.toLowerCase().includes(q)?'':'none'})\">",
        "<ul>"]
    for lib in libs:
        parts.append("<li><a href=\"#lib-%s\">%s</a>（%d 個函數）</li>"
                     % (_html.escape(lib["name"], quote=True),
                        _html.escape(lib["file"]),
                        len(lib["functions"])))
    parts.append("</ul>")
    for lib in libs:
        parts.append("<h2 id=\"lib-%s\">%s%s</h2>" % (
            _html.escape(lib["name"], quote=True),
            _html.escape(lib["file"]),
            "（加密命令庫）" if lib["encrypted"] else ""))
        if lib["error"]:
            parts.append("<p class=\"err\">無法解析：%s</p>"
                         % _html.escape(lib["error"]))
        if lib["comment"]:
            parts.append("<p class=\"doc\">%s</p>"
                         % _html.escape(lib["comment"]))
        for func in lib["functions"]:
            sig = "Lib.%s.%s(%s)" % (lib["name"], func["name"],
                                     func["params"])
            parts.append("<div class=\"func\"><div class=\"sig\">%s"
                         "</div>" % _html.escape(sig))
            if func["doc"]:
                parts.append("<p class=\"doc\">%s</p>"
                             % _html.escape(func["doc"]))
            parts.append("</div>")
        if not lib["functions"] and not lib["error"]:
            parts.append("<p class=\"note\">（無 Sub/Function）</p>")
    parts.append("</body></html>")
    return "\n".join(parts)


def open_lib_html_help(lib_dir=None, out_path=None, opener=None):
    """產生命令庫 HTML 幫助並以系統瀏覽器本機開啟，回傳檔案路徑。
    out_path 未給寫系統暫存目錄；opener 可注入（測試用），
    預設 webbrowser.open。"""
    import os
    import tempfile
    import webbrowser
    path = out_path or os.path.join(tempfile.gettempdir(),
                                     "qm9_lib_help.html")
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build_lib_html_help(lib_dir))
    (opener or webbrowser.open)("file:///" +
                                 os.path.abspath(path).replace("\\", "/"))
    return path
