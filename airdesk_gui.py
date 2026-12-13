import sys
import math
import time
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QFrame,
    QHBoxLayout, QVBoxLayout, QGridLayout, QScrollArea, QDialog,
    QLineEdit, QTextEdit, QMessageBox, QProgressBar, QStackedWidget,
    QSpinBox, QFormLayout
)
from database import (initialize_database, get_tasks, add_task, edit_task,
                      delete_task, update_status, update_position)

PLUM = '#633C48'
CHAMPAGNE = '#F2D8B8'
ROSE = '#C99482'
OLIVE = '#676449'
CREAM = '#FAF3E9'
WHITE = '#FFF8EE'
INK = '#432630'
MUTED = '#876F65'
MAX_TASKS = 6

STYLE = f'''
QWidget {{ font-family: "Segoe UI"; color: {INK}; font-size: 14px; }}
QMainWindow, QDialog, QWidget#page {{ background: {CREAM}; }}
QLabel {{ background: transparent; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: #E8DCD0; width: 10px; margin: 0; border-radius: 5px; }}
QScrollBar::handle:vertical {{ background: {ROSE}; min-height: 28px; border-radius: 5px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QLineEdit, QTextEdit, QSpinBox {{ background: {WHITE}; border: 1px solid {ROSE}; border-radius: 8px; padding: 9px; }}
QProgressBar {{ background: {ROSE}; border: none; border-radius: 4px; }}
QProgressBar::chunk {{ background: {CHAMPAGNE}; border-radius: 4px; }}
'''

def label(text, size=14, color=INK, bold=False):
    w = QLabel(str(text))
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setStyleSheet(f'color: {color}; font-size: {size}px; font-weight: {700 if bold else 400}; background: transparent;')
    return w

def button(text, callback, bg=PLUM, fg=WHITE, compact=False):
    w = QPushButton(text)
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    w.setStyleSheet(f'''QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {fg}; border-radius: 8px; padding: {'6px 9px' if compact else '11px 16px'}; font-weight: 600; }}
    QPushButton:hover {{ border: 1px solid {ROSE}; }}
    QPushButton:focus {{ border: 1px solid {INK}; }}
    QPushButton:pressed {{ background: {ROSE}; color: {INK}; }}''')
    w.clicked.connect(callback)
    return w

def panel(color):
    w = QFrame()
    w.setObjectName('card')
    w.setStyleSheet(f'QFrame#card {{ background: {color}; border-radius: 14px; }}')
    return w

def clear(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
        elif item.layout():
            clear(item.layout())

def scroll_area(layout_type=QVBoxLayout):
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    content = QWidget()
    content.setStyleSheet('background: transparent;')
    layout = layout_type(content)
    layout.setContentsMargins(4, 4, 8, 4)
    layout.setSpacing(12)
    layout.setAlignment(Qt.AlignmentFlag.AlignTop)
    scroll.setWidget(content)
    return scroll, layout

class TaskDialog(QDialog):
    def __init__(self, parent, task=None):
        super().__init__(parent)
        self.setWindowTitle('Edit task' if task else 'Add task')
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.addWidget(label('Task title', 15, PLUM, True))
        self.title = QLineEdit()
        self.title.setPlaceholderText('Enter a title')
        layout.addWidget(self.title)
        layout.addWidget(label('Description', 15, PLUM, True))
        self.description = QTextEdit()
        self.description.setFixedHeight(110)
        layout.addWidget(self.description)
        if task:
            self.title.setText(task['title'])
            self.description.setPlainText(task['description'] or '')
        row = QHBoxLayout()
        row.addWidget(button('Cancel', self.reject, CHAMPAGNE, INK))
        row.addWidget(button('Save task', self.validate))
        layout.addLayout(row)

    def validate(self):
        if not self.title.text().strip():
            QMessageBox.warning(self, 'AirDesk', 'Please enter a task title.')
            return
        self.accept()

    def values(self):
        return self.title.text().strip(), self.description.toPlainText().strip()

class TimerRing(QWidget):
    def __init__(self):
        super().__init__()
        self.remaining = 1500
        self.duration = 1500
        self.status = 'READY'
        self.setMinimumSize(240, 240)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height(), 380) - 32
        rect = QRectF((self.width()-side)/2, (self.height()-side)/2, side, side)
        pen = QPen(QColor(CHAMPAGNE), 14)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawEllipse(rect)
        pen.setColor(QColor(PLUM))
        painter.setPen(pen)
        painter.drawArc(rect, 90*16, -int(360*16*self.remaining/self.duration))
        painter.setPen(QColor(PLUM))
        painter.setFont(QFont('Segoe UI', 36, QFont.Weight.Bold))
        m, s = divmod(math.ceil(self.remaining), 60)
        painter.drawText(rect.adjusted(0, -24, 0, -24), Qt.AlignmentFlag.AlignCenter, f'{m:02d}:{s:02d}')
        painter.setFont(QFont('Segoe UI', 12))
        painter.drawText(rect.adjusted(0, 48, 0, 48), Qt.AlignmentFlag.AlignCenter, self.status)

class AirDesk(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('AirDesk 4.0 - Vintage Silk')
        self.resize(1200, 760)
        self.setMinimumSize(950, 650)
        initialize_database()
        self.tasks = []
        self.filter = 'All'
        self.duration = 25 * 60
        self.remaining = self.duration
        self.running = False
        self.timer_state = 'READY'
        self.last_update = time.monotonic()
        self.build_ui()
        self.refresh_tasks()
        self.show_page(0)
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.update_timer)
        self.clock.start(150)
        self.shortcuts = []
        for key, callback in [('Ctrl+N', self.create_task), ('Ctrl+1', lambda: self.show_page(0)), ('Ctrl+2', lambda: self.show_page(1)), ('Ctrl+3', lambda: self.show_page(2)), ('Ctrl+4', lambda: self.show_page(3)), ('Ctrl+Q', self.close)]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)

    def page(self, title, subtitle):
        w = QWidget()
        w.setObjectName('page')
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(14)
        layout.addWidget(label(subtitle, 12, MUTED))
        layout.addWidget(label(title, 29, PLUM, True))
        self.pages.addWidget(w)
        return layout

    def build_ui(self):
        central = QWidget()
        central.setStyleSheet(STYLE)
        self.setCentralWidget(central)
        main = QHBoxLayout(central)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        sidebar = panel(PLUM)
        sidebar.setFixedWidth(205)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(18, 24, 18, 20)
        nav.setSpacing(14)
        nav.addWidget(label('AirDesk', 32, WHITE, True))
        nav.addWidget(label('PRODUCTIVITY STUDIO', 10, CHAMPAGNE))
        nav.addSpacing(20)
        self.nav_buttons = []
        for i, name in enumerate(['Overview', 'My Tasks', 'Focus Timer', 'Settings']):
            b = QPushButton(name)
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(f'QPushButton {{ background: {PLUM}; color: {WHITE}; border: 1px solid transparent; border-radius: 9px; padding: 12px; }} QPushButton:checked {{ background: {ROSE}; color: {INK}; font-weight: bold; }} QPushButton:hover {{ border-color: {CHAMPAGNE}; }}')
            b.clicked.connect(lambda checked=False, index=i: self.show_page(index))
            self.nav_buttons.append(b)
            nav.addWidget(b)
        nav.addStretch()
        nav.addWidget(label('Camera: not connected', 12, CHAMPAGNE))
        nav.addWidget(label('Local SQLite storage', 12, CHAMPAGNE))
        nav.addWidget(label('Version 4.0', 11, CHAMPAGNE))
        main.addWidget(sidebar)
        right = QWidget()
        right.setObjectName('page')
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 8)
        self.pages = QStackedWidget()
        right_layout.addWidget(self.pages, 1)
        self.notice = label('Your tasks are saved locally.', 12, OLIVE)
        self.notice.setContentsMargins(24, 0, 24, 0)
        right_layout.addWidget(self.notice)
        main.addWidget(right, 1)
        self.build_overview()
        self.build_tasks()
        self.build_focus()
        self.build_settings()

    def build_overview(self):
        layout = self.page('My productivity dashboard', 'YOUR PERSONAL WORKSPACE')
        stats = QHBoxLayout()
        self.stat_labels = []
        for name, bg, fg in [('Total tasks', CHAMPAGNE, PLUM), ('Pending', ROSE, INK), ('Completed', OLIVE, WHITE)]:
            card = panel(bg)
            col = QVBoxLayout(card)
            col.setContentsMargins(18, 12, 18, 12)
            col.addWidget(label(name, 15, fg))
            value = label('0', 36, fg, True)
            self.stat_labels.append(value)
            col.addWidget(value)
            stats.addWidget(card, 1)
        layout.addLayout(stats)
        workspace = QHBoxLayout()
        left = QVBoxLayout()
        heading = QHBoxLayout()
        heading.addWidget(label('My workspace', 20, PLUM, True))
        heading.addStretch()
        heading.addWidget(button('+ Add task', self.create_task))
        left.addLayout(heading)
        scroll, self.notes_grid = scroll_area(QGridLayout)
        self.notes_grid.setColumnStretch(0, 1)
        self.notes_grid.setColumnStretch(1, 1)
        left.addWidget(scroll, 1)
        workspace.addLayout(left, 3)
        done = panel('#E3E2D2')
        done.setMinimumWidth(200)
        done_layout = QVBoxLayout(done)
        done_layout.addWidget(label('Completed', 20, OLIVE, True))
        scroll, self.done_list = scroll_area()
        done_layout.addWidget(scroll)
        workspace.addWidget(done, 1)
        layout.addLayout(workspace, 1)
        timer = panel(PLUM)
        col = QVBoxLayout(timer)
        col.setContentsMargins(18, 12, 18, 12)
        col.addWidget(label('FOCUS TIMER', 13, CHAMPAGNE, True))
        row = QHBoxLayout()
        self.timer_label = label('25:00', 40, WHITE, True)
        row.addWidget(self.timer_label)
        row.addStretch()
        self.overview_status = label('READY', 12, CHAMPAGNE)
        row.addWidget(self.overview_status)
        self.timer_buttons(row)
        col.addLayout(row)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(7)
        col.addWidget(self.progress)
        layout.addWidget(timer)

    def build_tasks(self):
        layout = self.page('My Tasks', 'ORGANIZE YOUR DAY')
        row = QHBoxLayout()
        self.filter_buttons = {}
        for name in ['All', 'Pending', 'Completed']:
            b = button(name, lambda checked=False, n=name: self.set_filter(n), CHAMPAGNE, PLUM)
            b.setCheckable(True)
            b.setStyleSheet(b.styleSheet() + f'QPushButton:checked {{ background: {PLUM}; color: {WHITE}; }}')
            self.filter_buttons[name] = b
            row.addWidget(b)
        row.addStretch()
        row.addWidget(button('+ Add task', self.create_task))
        layout.addLayout(row)
        scroll, self.task_list = scroll_area()
        layout.addWidget(scroll, 1)

    def build_focus(self):
        layout = self.page('Focus Timer', 'ONE TASK AT A TIME')
        layout.addStretch()
        self.ring = TimerRing()
        layout.addWidget(self.ring, 5)
        row = QHBoxLayout()
        row.addStretch()
        self.timer_buttons(row)
        row.addStretch()
        layout.addLayout(row)
        layout.addStretch()
        hint = label('Your countdown continues when you switch pages.', 14, MUTED)
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)

    def build_settings(self):
        layout = self.page('Settings', 'MAKE AIRDESK YOUR OWN')
        for title, detail in [('Appearance', 'Vintage Silk - Plum, champagne, dusty rose and olive'), ('Data storage', 'Local SQLite database; maximum 6 tasks'), ('Camera and privacy', 'Camera is currently off. Gesture and camera privacy controls will be added in the next stage.')]:
            card = panel(CHAMPAGNE)
            col = QVBoxLayout(card)
            col.setContentsMargins(16, 14, 16, 14)
            col.addWidget(label(title, 18, PLUM, True))
            detail_label = label(detail, 14, INK)
            detail_label.setWordWrap(True)
            col.addWidget(detail_label)
            layout.addWidget(card)
        card = panel('#E3E2D2')
        col = QVBoxLayout(card)
        col.addWidget(label('Focus preferences', 18, OLIVE, True))
        form = QFormLayout()
        self.minutes = QSpinBox()
        self.minutes.setRange(1, 120)
        self.minutes.setValue(25)
        self.minutes.setSuffix(' min')
        form.addRow('Session duration:', self.minutes)
        col.addLayout(form)
        col.addWidget(button('Apply duration (resets timer)', self.apply_duration, OLIVE))
        layout.addWidget(card)
        layout.addWidget(label('Shortcuts: Ctrl+1 to Ctrl+4 for pages, Ctrl+N to add, Ctrl+Q to exit.', 13, MUTED))
        layout.addStretch()

    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        for i, b in enumerate(self.nav_buttons):
            b.setChecked(i == index)
        if index in (0, 1):
            self.refresh_tasks()

    def set_filter(self, name):
        self.filter = name
        self.render_task_list()

    def task_card(self, task, compact=False):
        colors = [(ROSE, INK), (CHAMPAGNE, PLUM), (PLUM, WHITE), (OLIVE, WHITE), ('#DFC0B5', INK), ('#D6CCAF', INK)]
        bg, fg = (OLIVE, WHITE) if task['completed'] else colors[(task['id']-1)%len(colors)]
        card = panel(bg)
        col = QVBoxLayout(card)
        col.setContentsMargins(12, 10, 12, 10)
        title = label(task['title'], 17, fg, True)
        title.setWordWrap(True)
        col.addWidget(title)
        if not compact:
            desc = label(task['description'] or '', 13, fg)
            desc.setWordWrap(True)
            col.addWidget(desc)
            col.addWidget(label('COMPLETED' if task['completed'] else 'PENDING', 10, fg))
        col.addStretch()
        actions = QVBoxLayout() if compact else QHBoxLayout()
        tid = task['id']
        actions.addWidget(button('Restore' if task['completed'] else 'Done', lambda checked=False, t=tid, done=bool(task['completed']): self.change_status(t, not done), WHITE, OLIVE, True))
        actions.addWidget(button('Edit', lambda checked=False, t=task: self.modify_task(t), CHAMPAGNE, INK, True))
        actions.addWidget(button('Delete', lambda checked=False, t=task: self.remove_task(t), WHITE, PLUM, True))
        col.addLayout(actions)
        return card

    def refresh_tasks(self):
        self.tasks = get_tasks()
        pending = [t for t in self.tasks if not t['completed']]
        done = [t for t in self.tasks if t['completed']]
        for w, count in zip(self.stat_labels, [len(self.tasks), len(pending), len(done)]):
            w.setText(str(count))
        clear(self.notes_grid)
        clear(self.done_list)
        for i, task in enumerate(pending):
            card = self.task_card(task)
            card.setMinimumHeight(140)
            self.notes_grid.addWidget(card, i//2, i%2)
        if not pending:
            self.notes_grid.addWidget(label('Your workspace is clear!', 16, PLUM), 0, 0)
        for task in done:
            self.done_list.addWidget(self.task_card(task, True))
        if not done:
            self.done_list.addWidget(label('No completed tasks', 13, OLIVE))
        self.render_task_list()

    def render_task_list(self):
        clear(self.task_list)
        counts = {'All': len(self.tasks), 'Pending': sum(not t['completed'] for t in self.tasks), 'Completed': sum(bool(t['completed']) for t in self.tasks)}
        for name, b in self.filter_buttons.items():
            b.setText(f'{name} ({counts[name]})')
            b.setChecked(name == self.filter)
        visible = [t for t in self.tasks if self.filter == 'All' or bool(t['completed']) == (self.filter == 'Completed')]
        for task in visible:
            self.task_list.addWidget(self.task_card(task))
        if not visible:
            self.task_list.addWidget(label('No tasks in this view.', 16, PLUM))

    def create_task(self):
        before = get_tasks()
        if len(before) >= MAX_TASKS:
            QMessageBox.information(self, 'AirDesk', 'Maximum 6 tasks. Delete a task before adding another.')
            return
        dialog = TaskDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        add_task(*dialog.values())
        old_ids = {t['id'] for t in before}
        new = next((t for t in get_tasks() if t['id'] not in old_ids), None)
        if new:
            positions = [(x, y) for y in (250, 390) for x in (30, 260, 490)]
            occupied = [t for t in before if not t['completed']]
            pos = next(((x,y) for x,y in positions if not any(x < t['x']+200 and x+200 > t['x'] and y < t['y']+100 and y+100 > t['y'] for t in occupied)), None)
            if pos is not None:
                update_position(new['id'], *pos)
        self.refresh_tasks()
        self.notice.setText('New task added.')

    def modify_task(self, task):
        dialog = TaskDialog(self, task)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            edit_task(task['id'], *dialog.values())
            self.refresh_tasks()
            self.notice.setText('Task updated.')

    def remove_task(self, task):
        answer = QMessageBox.question(self, 'Delete task', f"Delete '{task['title']}'?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            delete_task(task['id'])
            self.refresh_tasks()
            self.notice.setText('Task deleted.')

    def change_status(self, task_id, completed):
        update_status(task_id, completed)
        self.refresh_tasks()
        self.notice.setText('Task completed!' if completed else 'Task restored.')

    def timer_buttons(self, row):
        for text, fn, bg, fg in [('Start', self.start_timer, OLIVE, WHITE), ('Pause', self.pause_timer, CHAMPAGNE, PLUM), ('Reset', self.reset_timer, ROSE, INK)]:
            row.addWidget(button(text, fn, bg, fg))

    def start_timer(self):
        if self.remaining > 0 and not self.running:
            self.last_update = time.monotonic()
            self.running = True
            self.timer_state = 'RUNNING'
            self.display_time()

    def pause_timer(self):
        self.update_timer()
        self.running = False
        if self.remaining > 0:
            self.timer_state = 'PAUSED'
        self.display_time()

    def reset_timer(self):
        self.running = False
        self.remaining = self.duration
        self.last_update = time.monotonic()
        self.timer_state = 'READY'
        self.display_time()

    def apply_duration(self):
        self.duration = self.minutes.value()*60
        self.reset_timer()
        self.notice.setText('Focus duration updated for this session.')

    def update_timer(self):
        now = time.monotonic()
        if self.running:
            self.remaining = max(0, self.remaining - (now-self.last_update))
            if self.remaining <= 0:
                self.running = False
                self.timer_state = 'FINISHED'
                self.notice.setText('Focus session complete! Enjoy a break.')
                QApplication.beep()
        self.last_update = now
        self.display_time()

    def display_time(self):
        m, s = divmod(math.ceil(self.remaining), 60)
        self.timer_label.setText(f'{m:02d}:{s:02d}')
        self.overview_status.setText(self.timer_state)
        self.progress.setRange(0, self.duration)
        self.progress.setValue(math.ceil(self.remaining))
        self.ring.remaining = self.remaining
        self.ring.duration = self.duration
        self.ring.status = self.timer_state
        self.ring.update()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = AirDesk()
    window.show()
    sys.exit(app.exec())
