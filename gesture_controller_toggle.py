import sys
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget, QPushButton, QToolBar, QLabel, QFrame, QVBoxLayout
from airdesk_gui import AirDesk
from gesture_engine import GestureEngine

PLUM = '#633C48'
OLIVE = '#676449'
CREAM = '#FAF3E9'

class VirtualCursor(QWidget):
    CONNECTIONS = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
                   (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),
                   (15,16),(13,17),(17,18),(18,19),(19,20),(0,17)]

    def __init__(self, parent):
        super().__init__(parent)
        self.setGeometry(parent.rect())
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet('background: transparent; border: none;')
        self.pinching = False
        self.points = []
        self.show_skeleton = True
        self.position = QPointF()
        self.hide()

    def set_hand(self, data, x, y):
        self.setGeometry(self.parentWidget().rect())
        self.points = [QPointF(px * self.width(), py * self.height())
                       for px, py in data.get('landmarks', [])]
        self.position = QPointF(x, y)
        self.pinching = data.get('pinching', False)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor(OLIVE if self.pinching else PLUM)
        if self.show_skeleton and len(self.points) == 21:
            for a, b in self.CONNECTIONS:
                p.setPen(QPen(QColor(CREAM), 5))
                p.drawLine(self.points[a], self.points[b])
                p.setPen(QPen(color, 2.5))
                p.drawLine(self.points[a], self.points[b])
            for i, point in enumerate(self.points):
                p.setPen(QPen(QColor(CREAM), 1.5))
                p.setBrush(QColor('#C99482') if i in (4, 8) else color)
                p.drawEllipse(point, 5, 5)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(CREAM), 5))
        p.drawEllipse(self.position, 15, 15)
        p.setPen(QPen(color, 3))
        p.drawEllipse(self.position, 13, 13)
        p.setBrush(color)
        p.drawEllipse(self.position, 4, 4)

class GestureAirDesk(AirDesk):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('AirDesk 4.0 - AI Gesture Workspace')
        self.engine = GestureEngine(self)
        self.engine.gesture_updated.connect(self.handle_gesture)
        self.engine.camera_status.connect(self.update_camera_status)
        self.engine.finished.connect(self.camera_finished)
        self.cursor = VirtualCursor(self)
        self.camera_enabled = False
        self.gesture_ready = False
        self.drag_task = None
        self.drag_page = None
        self.last_point = None
        self.ghost = QFrame(self)
        self.ghost.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.ghost.setFixedSize(220, 100)
        self.ghost.setStyleSheet('QFrame {background:#C99482;border:2px solid #633C48;border-radius:12px;} QLabel {background:transparent;border:none;color:#432630;}')
        layout = QVBoxLayout(self.ghost)
        self.ghost_title = QLabel()
        self.ghost_title.setTextFormat(Qt.TextFormat.PlainText)
        self.ghost_title.setWordWrap(True)
        self.ghost_title.setStyleSheet('font-size:16px;font-weight:bold;')
        layout.addWidget(self.ghost_title)
        layout.addWidget(QLabel('Moving task...'))
        self.ghost.hide()
        self.pending_target = self.notes_grid.parentWidget().parentWidget().parentWidget()
        self.done_target = self.done_list.parentWidget().parentWidget().parentWidget()
        self.pages.currentChanged.connect(self.cancel_drag)
        self.build_gesture_toolbar()
        for w in self.findChildren(QLabel):
            if w.text() == 'Camera: not connected':
                self.sidebar_camera = w
            elif w.text().startswith('Camera is currently off.'):
                w.setText('Use the top toolbar to start or stop private hand tracking. Use Show Hand to switch between the skeleton and cursor-only view. Webcam footage is not displayed or saved.')

    def task_card(self, task, compact=False):
        card = super().task_card(task, compact)
        card.setProperty('airdesk_task_id', task['id'])
        return card

    def build_gesture_toolbar(self):
        bar = QToolBar('Gesture Controls')
        bar.setMovable(False)
        bar.setFloatable(False)
        bar.setStyleSheet('QToolBar {background:#F2D8B8;border:none;padding:6px;spacing:12px;} QLabel {color:#633C48;font-size:13px;} QPushButton {background:#633C48;color:#FFF8EE;border-radius:8px;padding:9px 15px;font-weight:bold;}')
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        self.camera_button = QPushButton('Enable Gestures')
        self.camera_button.clicked.connect(self.toggle_camera)
        bar.addWidget(self.camera_button)
        self.hand_button = QPushButton('Show Hand: ON')
        self.hand_button.setCheckable(True)
        self.hand_button.setChecked(True)
        self.hand_button.toggled.connect(self.toggle_hand)
        bar.addWidget(self.hand_button)
        self.camera_state = QLabel('Camera: OFF')
        bar.addWidget(self.camera_state)
        self.gesture_state = QLabel('Gesture: Inactive')
        bar.addWidget(self.gesture_state)
        bar.addWidget(QLabel('Pinch card to drag | Pinch button to click'))

    def toggle_hand(self, enabled):
        self.cursor.show_skeleton = enabled
        self.hand_button.setText('Show Hand: ON' if enabled else 'Show Hand: OFF')
        self.cursor.update()

    def toggle_camera(self):
        if self.engine.isRunning():
            self.camera_enabled = False
            self.gesture_ready = False
            self.cancel_drag()
            self.cursor.hide()
            self.engine.stop()
            self.camera_button.setEnabled(False)
            self.camera_state.setText('Camera: Stopping...')
        else:
            self.camera_enabled = True
            self.gesture_ready = False
            self.engine.was_pinching = False
            self.engine.smooth_cursor = None
            self.camera_button.setText('Disable Gestures')
            self.camera_state.setText('Camera: Starting...')
            self.engine.start()

    def update_camera_status(self, message):
        print(message)
        self.camera_state.setText(message)
        if hasattr(self, 'sidebar_camera'):
            self.sidebar_camera.setText(message)

    def camera_finished(self):
        self.camera_enabled = False
        self.gesture_ready = False
        self.cancel_drag()
        self.cursor.hide()
        self.camera_button.setText('Enable Gestures')
        self.camera_button.setEnabled(True)
        self.gesture_state.setText('Gesture: Inactive')

    def cancel_drag(self, *args):
        self.drag_task = None
        self.drag_page = None
        self.last_point = None
        self.ghost.hide()

    def hit_widget(self, point):
        self.cursor.hide()
        return self.childAt(point)

    def start_action(self, point):
        widget = self.hit_widget(point)
        while widget is not None:
            if isinstance(widget, QPushButton):
                if widget.isEnabled() and widget.isVisible():
                    widget.click()
                return
            tid = widget.property('airdesk_task_id')
            if tid is not None and self.pages.currentIndex() == 0:
                task = next((t for t in self.tasks if t['id'] == tid), None)
                if task is not None:
                    self.drag_task = dict(task)
                    self.drag_page = 0
                    self.ghost_title.setText(str(task['title'])[:80])
                    self.move_ghost(point)
                return
            widget = widget.parentWidget()

    def move_ghost(self, point):
        self.last_point = QPoint(point)
        x = max(0, min(point.x() - self.ghost.width() // 2, self.width() - self.ghost.width()))
        y = max(0, min(point.y() - 30, self.height() - self.ghost.height()))
        self.ghost.move(x, y)
        self.ghost.show()
        self.ghost.raise_()

    def over(self, widget, point):
        return widget.isVisible() and widget.rect().contains(widget.mapFrom(self, point))

    def drop_task(self, point):
        task = self.drag_task
        self.cancel_drag()
        if task is None or self.pages.currentIndex() != 0:
            return
        if not task['completed'] and self.over(self.done_target, point):
            self.change_status(task['id'], True)
        elif task['completed'] and self.over(self.pending_target, point):
            self.change_status(task['id'], False)
        else:
            self.notice.setText('Task returned to its original position.')

    def handle_gesture(self, data):
        if not self.camera_enabled or not self.isActiveWindow() or QApplication.activeModalWidget() is not None or not data.get('detected'):
            self.cancel_drag()
            self.cursor.hide()
            self.gesture_ready = False
            if self.camera_enabled:
                self.gesture_state.setText('Gesture: Waiting for hand')
            return
        x = max(0, min(int(data['x'] * self.width()), self.width() - 1))
        y = max(0, min(int(data['y'] * self.height()), self.height() - 1))
        point = QPoint(x, y)
        pinching = data.get('pinching', False)
        if not pinching:
            if self.drag_task is not None:
                # Use last held position: opening fingers can shift midpoint.
                self.drop_task(self.last_point if self.last_point is not None else point)
            self.gesture_ready = True
        elif data.get('pinch_started') and self.gesture_ready:
            self.gesture_ready = False
            self.start_action(point)
        if self.drag_task is not None and pinching:
            self.move_ghost(point)
        if not self.camera_enabled or QApplication.activeModalWidget() is not None or not self.isActiveWindow():
            self.cursor.hide()
            self.gesture_ready = False
            return
        self.gesture_state.setText('Gesture: DRAGGING' if self.drag_task else 'Gesture: GRAB' if pinching else 'Gesture: RELEASE')
        self.cursor.set_hand(data, x, y)
        self.cursor.show()
        self.cursor.raise_()
        self.cursor.update()

    def closeEvent(self, event):
        self.camera_enabled = False
        self.cancel_drag()
        self.cursor.hide()
        if self.engine.isRunning():
            self.engine.stop()
            if not self.engine.wait(3000):
                self.camera_state.setText('Camera stopping. Try closing again.')
                event.ignore()
                return
        super().closeEvent(event)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = GestureAirDesk()
    window.show()
    sys.exit(app.exec())
