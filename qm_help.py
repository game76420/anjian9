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

_LOOKUP = {}
for _name, _text in list(HELP.items()) + list(PLUGIN_HELP.items()):
    _LOOKUP[_name.lower()] = _text
    if "." not in _name:
        _LOOKUP.setdefault(_name.lower(), _text)


def get_help(name):
    """依命令名查詢說明（大小寫不分）；查無回傳空字串。

    接受 "FindPic"、"Plugin.Bkgnd.FindPic"、"Bkgnd.FindPic" 等寫法。
    """
    if not name:
        return ""
    key = str(name).strip().rstrip("()").strip().lower()
    if key in _LOOKUP:
        return _LOOKUP[key]
    if key.startswith("plugin."):
        return ""
    if "." in key:
        # Bkgnd.FindPic 等寫法補 Plugin. 前綴精確查，不以方法名猜插件
        return _LOOKUP.get("plugin." + key, "")
    return _LOOKUP.get(key, "")


def all_commands():
    """回傳所有有說明的命令名清單（排序後）。"""
    return sorted(list(HELP) + list(PLUGIN_HELP))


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


def show_about(parent):
    """關於對話框（DIALOG 100 版面：文字左欄、確定鈕右下 135,79 50x18）。"""
    import tkinter as tk
    from tkinter import ttk
    win = tk.Toplevel(parent)
    win.title(ABOUT["title"])
    win.resizable(False, False)
    win.transient(parent)
    # 195x106 DLU ≈ 293x172 px
    win.geometry("350x180")
    try:
        import qm_icons
        qm_icons.set_window_icon(win, "app")
    except Exception:
        pass
    ttk.Label(win, text="按鍵精靈").place(x=12, y=10)
    ttk.Label(win, text="版本：%s" % ABOUT["version"]).place(x=124, y=50)
    ttk.Label(win, text=ABOUT["copyright"]).place(x=6, y=76)
    ttk.Label(win, text=ABOUT["site_label"]).place(x=6, y=92)
    ttk.Label(win, text=ABOUT["site"],
              foreground="#0645ad").place(x=96, y=92)
    ttk.Label(win, text=ABOUT["company_label"]).place(x=6, y=108)
    ttk.Label(win, text=ABOUT["company_site"],
              foreground="#0645ad").place(x=96, y=108)
    ttk.Button(win, text="確定", width=12,
               command=win.destroy).place(x=238, y=140)  # DIALOG 100 確定 135,79 DLU 換算
    win.grab_set()
    return win


def show_whatsnew(parent):
    """升級說明窗口（doc/whatsnew.txt 9.51.11790 段）。

    DIALOG 1003「啟動時自動檢查升級」勾選，預設勾選照
    qmacro.ini [Upgrade] AutoCheck=1，存 qmacro_py.ini 同區段同鍵。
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
    text = tk.Text(win, width=56, height=14, wrap="word")
    text.insert("1.0", WHATSNEW)
    text.configure(state="disabled")
    text.pack(padx=8, pady=8)
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "qmacro_py.ini")
    parser = configparser.ConfigParser()
    parser.optionxform = str
    try:
        parser.read(cfg_path, encoding="utf-8")
    except Exception:
        pass
    auto = tk.BooleanVar(value=parser.getboolean(
        "Upgrade", "AutoCheck", fallback=True))

    def _save_auto():
        if not parser.has_section("Upgrade"):
            parser.add_section("Upgrade")
        parser.set("Upgrade", "AutoCheck", "1" if auto.get() else "0")
        try:
            with open(cfg_path, "w", encoding="utf-8") as fh:
                parser.write(fh)
        except OSError:
            pass

    ttk.Checkbutton(win, text="啟動時自動檢查升級", variable=auto,
                    command=_save_auto).pack(anchor="w", padx=8)
    ttk.Button(win, text="確定", width=12,
               command=win.destroy).pack(pady=(4, 8))
    win.grab_set()
    return win
