# 🎯 Pose Landmarker - Virtual Try-On

A real-time pose detection system using **FastAPI** backend with **MediaPipe's Vision API** (modern non-deprecated implementation) and an interactive HTML5 frontend with WebSocket streaming.

## 🚀 Features

- **Real-time Video Streaming**: WebSocket-based bidirectional video stream from browser to backend
- **MediaPipe Vision API**: Uses the latest `mediapipe.tasks.vision.PoseLandmarker` (not the deprecated `mp.solutions`)
- **33 Pose Landmarks**: Full body pose detection including joints, angles, and skeleton visualization
- **Low Latency**: Optimized for ~15 FPS streaming with JPEG compression
- **Responsive UI**: Beautiful modern interface with status monitoring and FPS counter
- **CORS Enabled**: Support for cross-origin requests

## 📋 System Requirements

- Python 3.8+
- Webcam/Camera
- Modern web browser (Chrome, Firefox, Edge, Safari)
- Windows/macOS/Linux

## 🔧 Setup & Installation

### 1. Create Virtual Environment (Already Done)

The project includes a pre-configured virtual environment in the `venv/` directory.

### 2. Install Dependencies

```bash
cd "e:\Downloads\Kimi_Agent_FastAPI PoseLandmarker Virtual Try-On"
.\venv\Scripts\activate
pip install -r requirements.txt
```

Or use the provided batch file on Windows:

```bash
run.bat
```

## ▶️ Running the Application

### Option 1: Direct Python Execution

```bash
.\venv\Scripts\python.exe main.py
```

### Option 2: Using Uvicorn

```bash
.\venv\Scripts\uvicorn.exe main:app --reload --host 0.0.0.0 --port 8000
```

### Option 3: Using the Batch Script (Windows)

```bash
run.bat
```

## 🌐 Accessing the Application

Once the server is running, open your browser and navigate to:

```
http://localhost:8000
```

## 🎬 How to Use

1. **Click "Start Stream"** - Grants webcam access and begins video streaming
2. **Allow Webcam** - Browser will request camera permission
3. **View Real-time Detection** - Left canvas shows webcam input, right canvas shows pose-detected output
4. **Monitor Performance** - Check FPS counter and latency in the status section
5. **Click "Stop Stream"** - Ends the streaming session

## 📊 Status Metrics

- **Connection Status**: WebSocket connection state (Connected/Disconnected)
- **Frames Processed**: Total number of frames processed
- **Frame Rate (FPS)**: Real-time frames per second
- **Latency**: Network round-trip time in milliseconds

## 🏗️ Architecture

### Backend (FastAPI)

- **main.py**: FastAPI application with WebSocket endpoint
- Uses `mediapipe.tasks.vision.PoseLandmarker` for pose detection
- Auto-downloads the required pose landmarker model on first run
- Draws pose skeleton and landmarks on frames
- Returns annotated frames as JPEG base64

### Frontend (HTML5 + JavaScript)

- **index.html**: Single-page application with embedded JavaScript
- Captures webcam frames using `getUserMedia` API
- Sends frames to backend via WebSocket
- Renders pose-detected frames on canvas
- Real-time performance monitoring

## 🔄 Data Flow

```
Browser Webcam
    ↓
Capture Frame (JPEG)
    ↓
Encode to Base64
    ↓
Send via WebSocket
    ↓
Backend: Decode Frame
    ↓
MediaPipe: Detect 33 Pose Landmarks
    ↓
Draw Skeleton & Landmarks
    ↓
Encode to JPEG
    ↓
Send Back via WebSocket
    ↓
Browser: Display on Canvas
```

## 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| fastapi | ≥0.104.0 | Web framework |
| uvicorn | ≥0.24.0 | ASGI server |
| websockets | ≥12.0 | WebSocket support |
| mediapipe | ≥0.10.30 | Pose detection (Vision API) |
| opencv-python | ≥4.8.0 | Image processing |
| numpy | ≥1.24.0 | Numerical operations |
| pillow | ≥10.0.0 | Image handling |

## 🎯 Pose Landmarks (33 Total)

The MediaPipe Pose Landmark detector identifies 33 key points:

**Head (1-10)**
- Nose, L/R Eyes, L/R Ears, etc.

**Arms (11-16)**
- L/R Shoulders, Elbows, Wrists

**Torso (17-28)**
- L/R Hips, Spine points

**Legs (29-33)**
- L/R Knees, Ankles, Heels

## ⚙️ Configuration

### Adjust Frame Rate

Edit `index.html`, line with `setTimeout`:

```javascript
setTimeout(() => {
    requestAnimationFrame(captureAndSend);
}, 66); // Change 66ms to adjust FPS (66 = 15 FPS, 33 = 30 FPS)
```

### Change JPEG Quality

Edit `main.py`, in `process_frame()` function:

```python
_, buffer = cv2.imencode('.jpg', image_with_landmarks, [cv2.IMWRITE_JPEG_QUALITY, 80])
# Adjust 80 to 50-100 for quality (lower = faster, higher = better)
```

### Modify Pose Confidence Threshold

Edit `main.py`, in `draw_landmarks_on_image()`:

```python
if landmark.presence > 0.5:  # Change 0.5 (0-1 scale) for detection confidence
```

## 🐛 Troubleshooting

### "Cannot import 'PoseLandmarker'"
- Ensure MediaPipe ≥0.10.30 is installed
- Use `pip install --upgrade mediapipe`

### WebSocket Connection Fails
- Check firewall allows localhost:8000
- Ensure CORS is enabled (already configured in main.py)
- Browser console (F12) will show connection errors

### Slow Performance
- Reduce frame rate (increase setTimeout value)
- Lower JPEG quality setting
- Reduce video resolution in `getUserMedia`

### Model Download Fails
- Check internet connection
- Manual download: https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task
- Place in project root as `pose_landmarker_full.task`

## 📚 API Endpoints

### GET `/`
Returns the HTML frontend

**Response**: HTML page

### GET `/health`
Health check endpoint

**Response**: `{"status": "healthy"}`

### WebSocket `/ws/pose`
Bidirectional pose detection stream

**Client sends**:
```json
{
  "frame": "base64_encoded_jpeg"
}
```

**Server responds**:
```json
{
  "frame": "base64_encoded_annotated_jpeg",
  "status": "success"
}
```

## 🔐 Security Notes

- CORS is enabled for all origins (modify `CORSMiddleware` for production)
- No authentication required (add for production use)
- Frames are processed in memory (no persistent storage)
- WebSocket connection is unencrypted (use WSS for production)

## 🚀 Performance Optimization Tips

1. **Reduce Resolution**: Modify canvas size in HTML
2. **Increase Latency Budget**: Send frames less frequently
3. **Client-side Rendering**: Send only landmark data, render on frontend
4. **Model Optimization**: Use pose_landmarker_lite.task for faster inference
5. **Batch Processing**: Queue multiple frames for processing

## 📝 Project Structure

```
Kimi_Agent_FastAPI PoseLandmarker Virtual Try-On/
├── main.py                    # FastAPI backend
├── index.html                 # Frontend UI
├── requirements.txt           # Python dependencies
├── run.bat                    # Windows launcher
├── venv/                      # Virtual environment
├── pose_landmarker_full.task  # Model (auto-downloaded)
└── README.md                  # This file
```

## 🤝 Contributing

To extend this project:

1. Add multi-pose detection for multiple people
2. Implement pose classification (standing, sitting, jumping)
3. Add pose angle calculation
4. Create mobile app version
5. Add data recording/export functionality
6. Implement pose comparison features

## 📄 License

This project uses MediaPipe which is under Apache 2.0 license.

## 🔗 Resources

- [MediaPipe Documentation](https://developers.google.com/mediapipe/solutions/vision/pose_landmarker)
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [WebSocket in FastAPI](https://fastapi.tiangolo.com/advanced/websockets/)
- [MediaPipe Vision API](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker)

## 📞 Support

For issues or questions:
1. Check the Troubleshooting section
2. Review browser console (F12) for frontend errors
3. Check terminal output for backend errors
4. Ensure all dependencies are correctly installed

---

**Version**: 1.0.0  
**Last Updated**: January 29, 2026  
**Status**: Production Ready ✅
