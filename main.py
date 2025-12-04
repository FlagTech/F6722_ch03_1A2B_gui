"""
1A2B 猜數字遊戲 GUI 版本
"""
import sys
import json
import random
from pathlib import Path
from datetime import datetime, timedelta
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont


class GameLogic:
    """1A2B 遊戲邏輯"""
    
    def __init__(self):
        self.answer = []
        self.attempts = []
        self.max_attempts = 10
        self.is_game_over = False
        self.generate_answer()
    
    def generate_answer(self):
        """生成4位不重複數字答案"""
        digits = list(range(10))
        random.shuffle(digits)
        self.answer = digits[:4]
        self.attempts = []
        self.is_game_over = False
    
    def validate_guess(self, guess_str):
        """驗證輸入的猜測"""
        # 檢查長度
        if len(guess_str) != 4:
            return False, "請輸入4位數字"
        
        # 檢查是否都是數字
        if not guess_str.isdigit():
            return False, "請輸入數字"
        
        # 檢查是否有重複
        if len(set(guess_str)) != 4:
            return False, "數字不能重複"
        
        return True, ""
    
    def calculate_result(self, guess):
        """計算幾A幾B"""
        a_count = 0
        b_count = 0
        
        for i, digit in enumerate(guess):
            if digit == self.answer[i]:
                a_count += 1
            elif digit in self.answer:
                b_count += 1
        
        return a_count, b_count
    
    def make_guess(self, guess_str):
        """進行猜測"""
        # 驗證輸入
        is_valid, error_msg = self.validate_guess(guess_str)
        if not is_valid:
            return False, error_msg, 0, 0
        
        if self.is_game_over:
            return False, "遊戲已結束", 0, 0
        
        # 轉換為數字列表
        guess = [int(d) for d in guess_str]
        
        # 計算結果
        a_count, b_count = self.calculate_result(guess)
        
        # 記錄猜測
        self.attempts.append({
            'guess': guess_str,
            'a': a_count,
            'b': b_count
        })
        
        # 檢查遊戲是否結束
        if a_count == 4:
            self.is_game_over = True
            return True, "恭喜猜對！", a_count, b_count
        
        if len(self.attempts) >= self.max_attempts:
            self.is_game_over = True
            answer_str = ''.join(map(str, self.answer))
            return True, f"很遺憾，已達最大猜測次數。答案是 {answer_str}", a_count, b_count
        
        return True, "", a_count, b_count
    
    def get_attempts_count(self):
        """取得目前猜測次數"""
        return len(self.attempts)
    
    def get_remaining_attempts(self):
        """取得剩餘猜測次數"""
        return self.max_attempts - len(self.attempts)


class ScoreManager:
    """成績管理"""
    
    def __init__(self, score_file="scores.json"):
        self.score_file = Path(score_file)
        self.best_attempts = None
        self.best_time = None
        self.load_scores()
    
    def load_scores(self):
        """從 JSON 載入成績"""
        if self.score_file.exists():
            try:
                with open(self.score_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.best_attempts = data.get('best_attempts')
                    self.best_time = data.get('best_time')
            except Exception as e:
                print(f"載入成績失敗: {e}")
    
    def save_scores(self):
        """儲存成績到 JSON"""
        try:
            data = {
                'best_attempts': self.best_attempts,
                'best_time': self.best_time
            }
            with open(self.score_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"儲存成績失敗: {e}")
    
    def update_score(self, attempts, time_seconds):
        """更新成績"""
        updated = False
        
        # 更新最少次數
        if self.best_attempts is None or attempts < self.best_attempts:
            self.best_attempts = attempts
            updated = True
        
        # 更新最快時間
        if self.best_time is None or time_seconds < self.best_time:
            self.best_time = time_seconds
            updated = True
        
        if updated:
            self.save_scores()
        
        return updated
    
    def get_best_attempts_str(self):
        """取得最少次數的字串"""
        if self.best_attempts is None:
            return "---"
        return f"{self.best_attempts} 次"
    
    def get_best_time_str(self):
        """取得最快時間的字串"""
        if self.best_time is None:
            return "---"
        minutes = int(self.best_time // 60)
        seconds = int(self.best_time % 60)
        return f"{minutes:02d}:{seconds:02d}"


class MainWindow(QMainWindow):
    """主視窗"""
    
    # 日本秋天楓葉色調配色
    COLORS = {
        'bg_main': '#FFF8F0',        # 淺米色背景
        'bg_panel': '#FFE4CC',       # 淺橘色面板
        'accent_red': '#D32F2F',     # 楓葉紅
        'accent_orange': '#FF6F00',  # 橘色
        'accent_yellow': '#FFA000',  # 金黃
        'text_dark': '#5D4037',      # 深褐色文字
        'text_light': '#8D6E63',     # 淺褐色文字
        'border': '#BCAAA4',         # 邊框色
    }
    
    def __init__(self):
        super().__init__()
        self.game = GameLogic()
        self.score_manager = ScoreManager()
        self.start_time = None
        self.elapsed_seconds = 0
        
        # 計時器
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_timer)
        
        self.init_ui()
        self.start_new_game()
    
    def init_ui(self):
        """初始化使用者介面"""
        self.setWindowTitle('1A2B 猜數字遊戲')
        self.setFixedSize(500, 750)
        self.setStyleSheet(f"background-color: {self.COLORS['bg_main']};")
        
        # 主容器
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(30, 20, 30, 20)
        
        # 標題
        title_label = QLabel('1A2B 猜數字遊戲')
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setFont(QFont('Microsoft YaHei', 24, QFont.Bold))
        title_label.setStyleSheet(f"color: {self.COLORS['accent_red']}; margin: 10px;")
        main_layout.addWidget(title_label)
        
        # 計時區和成績區的水平佈局
        info_layout = QHBoxLayout()
        info_layout.setSpacing(15)
        
        # 計時區
        timer_frame = QFrame()
        timer_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {self.COLORS['bg_panel']};
                border: 2px solid {self.COLORS['border']};
                border-radius: 10px;
                padding: 15px;
            }}
        """)
        timer_layout = QVBoxLayout(timer_frame)
        timer_layout.setSpacing(5)
        
        timer_title = QLabel('計時區')
        timer_title.setAlignment(Qt.AlignCenter)
        timer_title.setFont(QFont('Microsoft YaHei', 12, QFont.Bold))
        timer_title.setStyleSheet(f"color: {self.COLORS['text_dark']}; border: none; padding: 0;")
        timer_layout.addWidget(timer_title)
        
        self.timer_label = QLabel('00:00')
        self.timer_label.setAlignment(Qt.AlignCenter)
        self.timer_label.setFont(QFont('Arial', 28, QFont.Bold))
        self.timer_label.setStyleSheet(f"color: {self.COLORS['accent_orange']}; border: none; padding: 0;")
        timer_layout.addWidget(self.timer_label)
        
        info_layout.addWidget(timer_frame)
        
        # 成績區
        score_frame = QFrame()
        score_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {self.COLORS['bg_panel']};
                border: 2px solid {self.COLORS['border']};
                border-radius: 10px;
                padding: 15px;
            }}
        """)
        score_layout = QVBoxLayout(score_frame)
        score_layout.setSpacing(5)
        
        score_title = QLabel('成績區')
        score_title.setAlignment(Qt.AlignCenter)
        score_title.setFont(QFont('Microsoft YaHei', 12, QFont.Bold))
        score_title.setStyleSheet(f"color: {self.COLORS['text_dark']}; border: none; padding: 0;")
        score_layout.addWidget(score_title)
        
        self.best_attempts_label = QLabel(f'最少次數: {self.score_manager.get_best_attempts_str()}')
        self.best_attempts_label.setFont(QFont('Microsoft YaHei', 11))
        self.best_attempts_label.setStyleSheet(f"color: {self.COLORS['text_dark']}; border: none; padding: 0;")
        
        self.best_time_label = QLabel(f'最快時間: {self.score_manager.get_best_time_str()}')
        self.best_time_label.setFont(QFont('Microsoft YaHei', 11))
        self.best_time_label.setStyleSheet(f"color: {self.COLORS['text_dark']}; border: none; padding: 0;")
        
        score_layout.addWidget(self.best_attempts_label)
        score_layout.addWidget(self.best_time_label)
        info_layout.addWidget(score_frame)
        
        main_layout.addLayout(info_layout)
        
        # 輸入區
        input_layout = QHBoxLayout()
        input_layout.setSpacing(10)
        input_layout.setAlignment(Qt.AlignCenter)
        
        self.input_boxes = []
        for i in range(4):
            input_box = QLineEdit()
            input_box.setMaxLength(1)
            input_box.setAlignment(Qt.AlignCenter)
            input_box.setFont(QFont('Arial', 36, QFont.Bold))
            input_box.setFixedSize(80, 80)
            input_box.setStyleSheet(f"""
                QLineEdit {{
                    background-color: white;
                    border: 3px solid {self.COLORS['border']};
                    border-radius: 10px;
                    color: {self.COLORS['text_dark']};
                }}
                QLineEdit:focus {{
                    border: 3px solid {self.COLORS['accent_red']};
                }}
            """)
            input_box.textChanged.connect(lambda text, idx=i: self.on_input_changed(idx, text))
            self.input_boxes.append(input_box)
            input_layout.addWidget(input_box)
        
        # 為第一個輸入框設置焦點
        self.input_boxes[0].setFocus()
        
        main_layout.addLayout(input_layout)
        
        # 歷史區
        history_label = QLabel('猜測歷史')
        history_label.setFont(QFont('Microsoft YaHei', 14, QFont.Bold))
        history_label.setStyleSheet(f"color: {self.COLORS['text_dark']};")
        main_layout.addWidget(history_label)
        
        self.history_text = QTextEdit()
        self.history_text.setReadOnly(True)
        self.history_text.setFont(QFont('Consolas', 12))
        self.history_text.setFixedHeight(280)
        self.history_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: white;
                border: 2px solid {self.COLORS['border']};
                border-radius: 10px;
                padding: 10px;
                color: {self.COLORS['text_dark']};
            }}
            QScrollBar:vertical {{
                background-color: #F5F5F5;
                width: 12px;
                border: none;
                border-radius: 6px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {self.COLORS['border']};
                border-radius: 6px;
                min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: {self.COLORS['accent_orange']};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: none;
            }}
        """)
        main_layout.addWidget(self.history_text)
        
        # 新遊戲按鈕
        new_game_btn = QPushButton('開始新遊戲')
        new_game_btn.setFont(QFont('Microsoft YaHei', 14, QFont.Bold))
        new_game_btn.setFixedHeight(50)
        new_game_btn.setCursor(Qt.PointingHandCursor)
        new_game_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.COLORS['accent_red']};
                color: white;
                border: none;
                border-radius: 25px;
                padding: 10px 30px;
            }}
            QPushButton:hover {{
                background-color: {self.COLORS['accent_orange']};
            }}
            QPushButton:pressed {{
                background-color: {self.COLORS['accent_yellow']};
            }}
        """)
        new_game_btn.clicked.connect(self.start_new_game)
        main_layout.addWidget(new_game_btn)
        
        # 安裝事件過濾器來處理 Enter 鍵
        for input_box in self.input_boxes:
            input_box.installEventFilter(self)
    
    def on_input_changed(self, index, text):
        """當輸入框內容改變時"""
        if text and text.isdigit():
            # 自動跳到下一個輸入框
            if index < 3:
                self.input_boxes[index + 1].setFocus()
                self.input_boxes[index + 1].selectAll()
    
    def eventFilter(self, obj, event):
        """事件過濾器，處理 Enter 鍵"""
        if obj in self.input_boxes and event.type() == event.Type.KeyPress:
            if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
                self.submit_guess()
                return True
            elif event.key() == Qt.Key_Backspace:
                # 如果當前輸入框為空，返回上一個輸入框
                current_index = self.input_boxes.index(obj)
                if not obj.text() and current_index > 0:
                    self.input_boxes[current_index - 1].setFocus()
                    self.input_boxes[current_index - 1].selectAll()
                    return True
        return super().eventFilter(obj, event)
    
    def submit_guess(self):
        """送出猜測"""
        # 收集輸入
        guess = ''.join([box.text() for box in self.input_boxes])
        
        # 檢查是否輸入完整
        if len(guess) != 4:
            return
        
        # 進行猜測
        success, message, a_count, b_count = self.game.make_guess(guess)
        
        if not success and message:
            # 顯示錯誤訊息
            self.show_message(message)
            return
        
        # 更新歷史記錄
        self.update_history()
        
        # 清空輸入框
        for box in self.input_boxes:
            box.clear()
        self.input_boxes[0].setFocus()
        
        # 檢查遊戲是否結束
        if self.game.is_game_over:
            self.timer.stop()
            
            # 如果猜對了，更新成績
            if a_count == 4:
                attempts = self.game.get_attempts_count()
                updated = self.score_manager.update_score(attempts, self.elapsed_seconds)
                if updated:
                    self.update_score_display()
                    message += "\n\n🎉 恭喜創下新紀錄！"
            
            self.show_message(message, is_game_over=True)
    
    def update_history(self):
        """更新歷史記錄"""
        html_parts = ['<div style="font-family: Consolas, monospace;">']
        
        for i, attempt in enumerate(self.game.attempts, 1):
            guess = attempt['guess']
            a = attempt['a']
            b = attempt['b']
            
            # 使用不同顏色顯示 A 和 B
            html_parts.append(
                f'<p style="margin: 5px 0;">'
                f'第 {i:2d} 次: <b>{guess}</b> → '
                f'<span style="color: {self.COLORS["accent_red"]}; font-weight: bold;">{a}A</span> '
                f'<span style="color: {self.COLORS["accent_yellow"]}; font-weight: bold;">{b}B</span>'
                f'</p>'
            )
        
        html_parts.append('</div>')
        self.history_text.setHtml(''.join(html_parts))
        
        # 自動捲動到底部
        cursor = self.history_text.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.history_text.setTextCursor(cursor)
    
    def start_new_game(self):
        """開始新遊戲"""
        self.game.generate_answer()
        self.elapsed_seconds = 0
        self.start_time = datetime.now()
        
        # 清空輸入框
        for box in self.input_boxes:
            box.clear()
            box.setEnabled(True)
        self.input_boxes[0].setFocus()
        
        # 清空歷史記錄
        self.history_text.clear()
        
        # 重置計時器
        self.timer_label.setText('00:00')
        self.timer.start(1000)  # 每秒更新一次
    
    def update_timer(self):
        """更新計時器"""
        if self.start_time:
            elapsed = datetime.now() - self.start_time
            self.elapsed_seconds = elapsed.total_seconds()
            minutes = int(self.elapsed_seconds // 60)
            seconds = int(self.elapsed_seconds % 60)
            self.timer_label.setText(f'{minutes:02d}:{seconds:02d}')
    
    def update_score_display(self):
        """更新成績顯示"""
        self.best_attempts_label.setText(f'最少次數: {self.score_manager.get_best_attempts_str()}')
        self.best_time_label.setText(f'最快時間: {self.score_manager.get_best_time_str()}')
    
    def show_message(self, message, is_game_over=False):
        """顯示訊息視窗"""
        msg_box = QMessageBox(self)
        
        if is_game_over:
            # 遊戲結束訊息
            if "恭喜猜對" in message or "恭喜創下新紀錄" in message:
                msg_box.setIcon(QMessageBox.Information)
                msg_box.setWindowTitle("🎉 恭喜！")
            else:
                msg_box.setIcon(QMessageBox.Information)
                msg_box.setWindowTitle("遊戲結束")
        else:
            # 錯誤訊息
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setWindowTitle("提示")
        
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.Ok)
        
        # 設置對話框樣式
        msg_box.setStyleSheet(f"""
            QMessageBox {{
                background-color: {self.COLORS['bg_main']};
            }}
            QMessageBox QLabel {{
                color: {self.COLORS['text_dark']};
                font-size: 14px;
            }}
            QPushButton {{
                background-color: {self.COLORS['accent_red']};
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                font-size: 12px;
                min-width: 80px;
            }}
            QPushButton:hover {{
                background-color: {self.COLORS['accent_orange']};
            }}
        """)
        
        # 調整訊息框寬度，讓文字顯示更緊湊美觀
        msg_box.setMinimumWidth(200)
        msg_box.setMaximumWidth(300)
        
        # 調整內部標籤大小
        label = msg_box.findChild(QLabel)
        if label:
            label.setMinimumWidth(180)
            label.setMaximumWidth(280)
            label.setWordWrap(True)
        
        msg_box.exec()


def main():
    """主程式"""
    app = QApplication(sys.argv)
    
    # 設定應用程式字型
    app.setFont(QFont('Microsoft YaHei', 10))
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
