import cv2
import mediapipe as mp
import math
import time

from pathlib import Path
from PySide6.QtCore import QThread, Signal


MODEL_PATH = Path(__file__).with_name(
    "hand_landmarker.task"
)


class GestureEngine(QThread):

    gesture_updated = Signal(object)
    camera_status = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.was_pinching = False
        self.smooth_cursor = None

    def run(self):

        cap = None
        detector = None

        try:

            options = mp.tasks.vision.HandLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(
                    model_asset_path=str(MODEL_PATH)
                ),
                running_mode=mp.tasks.vision.RunningMode.VIDEO,
                num_hands=1,
                min_hand_detection_confidence=0.5,
                min_hand_presence_confidence=0.5,
                min_tracking_confidence=0.5
            )

            detector = (
                mp.tasks.vision.HandLandmarker
                .create_from_options(options)
            )

            cap = cv2.VideoCapture(0)

            if not cap.isOpened():
                self.camera_status.emit("Camera unavailable")
                return

            self.camera_status.emit("Camera active")

            last_timestamp = -1

            while not self.isInterruptionRequested():

                success, frame = cap.read()

                if not success:
                    self.camera_status.emit(
                        "Unable to read camera"
                    )
                    break

                frame = cv2.flip(frame, 1)

                rgb = cv2.cvtColor(
                    frame, cv2.COLOR_BGR2RGB
                )

                image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb
                )

                timestamp = max(
                    last_timestamp + 1,
                    time.monotonic_ns() // 1000000
                )

                last_timestamp = timestamp

                result = detector.detect_for_video(
                    image, timestamp
                )

                if result.hand_landmarks:

                    hand = result.hand_landmarks[0]

                    height, width = frame.shape[:2]

                    thumb = hand[4]
                    index = hand[8]
                    wrist = hand[0]
                    middle = hand[9]

                    distance = math.hypot(
                        (thumb.x - index.x) * width,
                        (thumb.y - index.y) * height
                    )

                    palm_size = max(
                        math.hypot(
                            (middle.x - wrist.x) * width,
                            (middle.y - wrist.y) * height
                        ),
                        1
                    )

                    ratio = distance / palm_size

                    threshold = (
                        0.45 if self.was_pinching
                        else 0.30
                    )

                    pinching = ratio < threshold

                    x = (thumb.x + index.x) / 2
                    y = (thumb.y + index.y) / 2

                    if self.smooth_cursor is None:

                        self.smooth_cursor = (x, y)

                    else:

                        old_x, old_y = self.smooth_cursor

                        self.smooth_cursor = (
                            0.55 * x + 0.45 * old_x,
                            0.55 * y + 0.45 * old_y
                        )

                    self.gesture_updated.emit({
                        "detected": True,
                        "x": self.smooth_cursor[0],
                        "y": self.smooth_cursor[1],
                        "pinching": pinching,
                        "pinch_started": (
                            pinching
                            and not self.was_pinching
                        ),
                        "pinch_released": (
                            not pinching
                            and self.was_pinching
                        ),
                        "ratio": ratio,
                        "landmarks": [
                            (point.x, point.y)
                            for point in hand
                        ]
                    })

                    self.was_pinching = pinching

                else:

                    self.smooth_cursor = None
                    self.was_pinching = False

                    self.gesture_updated.emit({
                        "detected": False,
                        "pinching": False,
                        "pinch_started": False,
                        "pinch_released": False
                    })

                self.msleep(15)

        except Exception as error:

            self.camera_status.emit(
                f"Error: {error}"
            )

        finally:

            if cap is not None:
                cap.release()

            if detector is not None:
                detector.close()

            self.camera_status.emit("Camera stopped")

    def stop(self):

        self.requestInterruption()