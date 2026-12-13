
# AirDesk

### AI-Powered Touchless Productivity Workspace

AirDesk is an interactive desktop productivity application that uses
real-time AI hand tracking to enable touchless interaction with a
digital workspace.

Users can manage tasks, drag and drop virtual sticky notes, navigate
between pages, and control focus sessions using hand gestures.

## Features

- Real-time hand landmark detection
- Adaptive pinch and release recognition
- Gesture-controlled virtual cursor
- Interactive sticky note drag-and-drop
- Gesture-based task completion and restoration
- Optional hand skeleton visualization
- Camera enable and disable controls
- Task creation, editing and deletion
- Persistent local SQLite storage
- Customizable focus timer
- Four dedicated navigation pages
- Vintage Silk user interface
- Traditional mouse and keyboard support

## Application Screenshots

### Overview Dashboard
![Overview Dashboard](screenshots/overview.png)

### My Tasks
![Task Management](screenshots/my_tasks.png)

### Focus Timer
![Focus Timer](screenshots/focus_timer.png)

### Settings
![Settings](screenshots/settings.png)

### Real-Time AI Hand Tracking
![Hand Tracking](screenshots/hand_tracking.png)

### Gesture-Controlled Drag and Drop
![Drag and Drop](screenshots/drag_and_drop.png)


## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Application development |
| MediaPipe | AI-based hand tracking |
| OpenCV | Real-time webcam processing |
| PySide6 | Desktop graphical interface |
| SQLite | Local task storage |
| NumPy | Numerical operations |
| QThread | Background camera processing |

## Application Architecture

The application follows a modular architecture:

- `gesture_controller_toggle.py` - Main application launcher,
  gesture interaction and drag-and-drop.
- `airdesk_gui.py` - Desktop interface and navigation.
- `gesture_engine.py` - Hand tracking and gesture recognition.
- `database.py` - Task storage and database operations.
- `hand_landmarker.task` - Pretrained hand landmark model.

## How It Works

1. OpenCV captures webcam frames.
2. MediaPipe detects 21 hand landmarks.
3. The distance between the thumb and index finger is
   calculated relative to palm size.
4. Adaptive thresholds identify pinch and release gestures.
5. Smoothed hand coordinates control a virtual cursor.
6. Gesture events trigger actions within the PySide6 interface.
7. Task changes are stored in the local SQLite database.

Camera processing runs in a separate thread to keep the
user interface responsive.

## Installation

Requirements:

- Python 3.12
- Webcam
- Windows (development and testing platform)

Create a virtual environment:

    python -m venv .venv

Activate the environment on Windows:

    .venv\Scripts\activate

Install the dependencies:

    pip install -r requirements.txt


### Download the AI Model

Download the pretrained Hand Landmarker model from the
[official MediaPipe documentation](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker).

Save the downloaded model as `hand_landmarker.task`
in the AirDesk project directory.

The pretrained model is provided by Google MediaPipe
and is not included in this repository.


Run the application:

    python gesture_controller_toggle.py

## Gesture Controls

| Gesture | Action |
|---------|--------|
| Move hand | Move virtual cursor |
| Pinch a button | Activate button |
| Pinch a task card | Grab task |
| Hold pinch and move | Drag task |
| Release in Completed | Complete task |
| Drag completed task back | Restore task |
| Remove hand | Cancel dragging |

## Application Pages

### Overview
Productivity dashboard with task statistics, sticky notes,
completed tasks and focus timer.

### My Tasks
Dedicated task management page with status filters.

### Focus Timer
Circular countdown with start, pause and reset controls.

### Settings
Application information and focus session preferences.

## Privacy

Webcam processing takes place locally.
Hand visualization can be disabled without stopping
gesture recognition.

Tasks are stored locally using SQLite.
The application does not intentionally record or upload
webcam footage.

## Development Journey

AirDesk was developed incrementally, starting with basic
webcam processing and progressing through:

- Hand landmark detection
- Gesture recognition
- Interactive OpenCV prototypes
- Database integration
- PySide6 interface development
- Multithreaded AI integration
- Gesture-controlled drag-and-drop

## Learning Outcomes

Through this project, I gained practical experience in:

- Computer vision
- Pretrained AI model integration
- Gesture recognition algorithms
- Object-oriented programming
- Multithreading
- Desktop application development
- Database integration
- Debugging and incremental testing

AI-assisted development tools were used for implementation
guidance, code generation and debugging. I carried out
local environment setup, integration and functional testing.

## Current Limitations

- Supports one tracked hand at a time.
- Gesture accuracy depends on lighting and camera quality.
- Supports a maximum of six tasks.
- Drag-and-drop is available on the Overview page.
- Currently tested on Windows.
- The application is a functional prototype.

## Future Enhancements

- Customizable gesture sensitivity
- Additional gesture recognition
- Free-position sticky note arrangement
- Accessibility improvements
- Cross-platform support

## Author

**Dhanalakshmi M R**

B.E. Computer Science and Engineering (AI & ML)

Sethu Institute of Technology
