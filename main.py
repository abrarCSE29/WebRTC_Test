import asyncio
import base64
import cv2
import numpy as np
from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import os

# Global pose landmarker instance
pose_landmarker = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global pose_landmarker
    print("Loading MediaPipe Pose Landmarker...")
    
    # Download the model if needed
    model_path = "pose_landmarker_full.task"
    if not os.path.exists(model_path):
        import urllib.request
        print(f"Downloading pose landmarker model...")
        urllib.request.urlretrieve(
            "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task",
            model_path
        )
    
    # Create the pose landmarker
    base_options = python.BaseOptions(model_asset_path=model_path)
    options = vision.PoseLandmarkerOptions(
        base_options=base_options,
        output_segmentation_masks=False
    )
    pose_landmarker = vision.PoseLandmarker.create_from_options(options)
    print("Pose Landmarker loaded successfully!")
    
    yield
    
    # Shutdown
    print("Shutting down...")

app = FastAPI(title="Pose Landmarker Stream", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MediaPipe Pose (33 landmarks) canonical connections
# Indices follow MediaPipe's 33-landmark format: nose=0, left_eye_inner=1, left_eye=2, left_eye_outer=3,
# right_eye_inner=4, right_eye=5, right_eye_outer=6, left_ear=7, right_ear=8, mouth_left=9, mouth_right=10,
# left_shoulder=11, right_shoulder=12, left_elbow=13, right_elbow=14, left_wrist=15, right_wrist=16,
# left_pinky=17, right_pinky=18, left_index=19, right_index=20, left_thumb=21, right_thumb=22,
# left_hip=23, right_hip=24, left_knee=25, right_knee=26, left_ankle=27, right_ankle=28,
# left_heel=29, right_heel=30, left_foot_index=31, right_foot_index=32
POSE_CONNECTIONS = [
    # Face/Head
    (0, 1), (1, 2), (2, 3), (3, 7), (0, 4), (4, 5), (5, 6), (6, 8), (9, 10),

    # Shoulders / Torso
    (11, 12), (11, 23), (12, 24), (23, 24), (0, 11), (0, 12),

    # Left arm
    (11, 13), (13, 15), (15, 17), (17, 19), (15, 21),

    # Right arm
    (12, 14), (14, 16), (16, 18), (18, 20), (16, 22),

    # Left leg
    (23, 25), (25, 27), (27, 29), (29, 31),

    # Right leg
    (24, 26), (26, 28), (28, 30), (30, 32),

    # Cross connections
    (11, 24), (12, 23)
]

def draw_landmarks_on_image(image_np, detection_result):
    """
    Draw pose landmarks and connections on the image.
    Handles the MediaPipe Vision API return format.
    """
    if not detection_result.pose_landmarks:
        return image_np
    
    h, w, _ = image_np.shape
    
    # Get landmarks from first detection (first person)
    pose_landmarks = detection_result.pose_landmarks
    if not pose_landmarks or len(pose_landmarks) == 0:
        return image_np
    
    # Get landmarks for the first person
    landmarks = pose_landmarks[0]
    
    # Draw connections first (so they appear behind landmarks)
    for start_idx, end_idx in POSE_CONNECTIONS:
        if start_idx < len(landmarks) and end_idx < len(landmarks):
            start = landmarks[start_idx]
            end = landmarks[end_idx]
            
            # Get presence safely - default to 1.0 if not present
            start_presence = getattr(start, 'presence', 1.0)
            end_presence = getattr(end, 'presence', 1.0)
            
            # Only draw if confidence is high enough
            if start_presence > 0.5 and end_presence > 0.5:
                try:
                    start_pos = (int(start.x * w), int(start.y * h))
                    end_pos = (int(end.x * w), int(end.y * h))
                    cv2.line(image_np, start_pos, end_pos, (0, 255, 0), 2)
                except Exception:
                    pass
    
    # Draw landmarks
    for landmark in landmarks:
        landmark_presence = getattr(landmark, 'presence', 1.0)
        if landmark_presence > 0.5:  # Only draw if confident
            try:
                x = int(landmark.x * w)
                y = int(landmark.y * h)
                cv2.circle(image_np, (x, y), 5, (0, 0, 255), -1)
            except Exception:
                pass
    
    return image_np

def process_frame(frame_base64: str):
    """
    Decode base64 frame, process with pose landmarker, and return annotated frame.
    """
    global pose_landmarker
    
    try:
        # Decode base64 frame
        frame_data = base64.b64decode(frame_base64)
        nparr = np.frombuffer(frame_data, np.uint8)
        image_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image_np is None:
            return None
        
        # Convert BGR to RGB for MediaPipe
        image_rgb = cv2.cvtColor(image_np, cv2.COLOR_BGR2RGB)
        
        # Create MediaPipe Image
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
        
        # Detect pose landmarks
        detection_result = pose_landmarker.detect(mp_image)
        
        # Draw landmarks on the frame
        image_with_landmarks = draw_landmarks_on_image(image_np, detection_result)
        
        # Encode back to base64
        _, buffer = cv2.imencode('.jpg', image_with_landmarks, [cv2.IMWRITE_JPEG_QUALITY, 80])
        frame_base64_output = base64.b64encode(buffer).decode('utf-8')
        
        return frame_base64_output
    
    except Exception as e:
        print(f"Error processing frame: {e}")
        return None

@app.websocket("/ws/pose")
async def websocket_pose(websocket: WebSocket):
    """
    WebSocket endpoint for receiving video frames and streaming pose-detected frames.
    """
    await websocket.accept()
    print("Client connected to pose detection stream")
    
    try:
        while True:
            # Receive frame from client
            data = await websocket.receive_json()
            frame_base64 = data.get('frame')
            
            if not frame_base64:
                continue
            
            # Process frame
            result_frame = process_frame(frame_base64)
            
            # Send back the result
            if result_frame:
                try:
                    await websocket.send_json({
                        'frame': result_frame,
                        'status': 'success'
                    })
                except Exception as e:
                    print(f"Error sending frame: {e}")
                    break
            else:
                try:
                    await websocket.send_json({
                        'status': 'error',
                        'message': 'Failed to process frame'
                    })
                except Exception as e:
                    print(f"Error sending error message: {e}")
                    break
    
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        try:
            await websocket.close()
        except Exception:
            pass
        print("Client disconnected from pose detection stream")

@app.get("/")
async def get_index():
    """
    Serve the HTML frontend.
    """
    return FileResponse("index.html", media_type="text/html")

@app.get("/health")
async def health():
    """
    Health check endpoint.
    """
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
