"""
Fall Detection module using YOLOv8 Pose.
Processes video frames with skeleton keypoints annotation:
  - Green skeleton/boxes = person standing (safe)
  - Red skeleton/boxes = person fallen
  - Detects fall by analyzing spine angle (mid-shoulder to mid-hip).
  - Sends preview frames as base64 via SSE for live preview
  - Saves processed output video to disk
"""

import cv2
import time
import json
import base64
import os
import math
import numpy as np
import torch
from datetime import datetime
from ultralytics import YOLO
from config import Config

# Lazy-loaded model singleton
_model = None

def get_model():
    """Lazy-load the YOLOv8 Pose model (downloads yolov8n-pose.pt on first run)."""
    global _model
    if _model is None:
        print(f"[DETECTION] Loading YOLOv8 Pose model ({Config.YOLO_MODEL})...")
        try:
            # PyTorch 2.6+ defaults weights_only=True which blocks custom globals
            # Override torch.load to use weights_only=False for model compatibility
            _original_load = torch.load
            torch.load = lambda path, *args, **kwargs: _original_load(path, *args, weights_only=False, **kwargs)
            _model = YOLO(Config.YOLO_MODEL)
            torch.load = _original_load  # Restore original
        except Exception as e:
            print(f"[DETECTION] Model load failed: {e}")
            raise
        print("[DETECTION] Model loaded.")
    return _model

# ── Colours & fonts ────────────────────────────────────────────────────────────
COLOR_SAFE   = (72, 199, 116)   # green  – person standing
COLOR_FALLEN = (60,  60, 255)   # red    – person fallen
COLOR_WARN   = (0, 165, 255)    # orange – consecutive-frame counter rising

FONT       = cv2.FONT_HERSHEY_DUPLEX
FONT_SCALE = 0.65
THICKNESS  = 2

# ── Overlay constants ──────────────────────────────────────────────────────────
PREVIEW_MAX_W = 800   # resize preview frames to this max width before encoding
PREVIEW_JPEG_QUALITY = 70  # JPEG quality (0-100) for SSE base64 frames

# Skeleton edges for COCO keypoints (0-16)
SKELETON_EDGES = [
    (0, 1), (0, 2), (1, 3), (2, 4),           # Head
    (5, 6),                                   # Shoulders
    (5, 7), (7, 9), (6, 8), (8, 10),          # Arms
    (11, 12),                                 # Hips
    (5, 11), (6, 12),                         # Torso
    (11, 13), (13, 15), (12, 14), (14, 16)    # Legs
]

def analyze_posture(keypoints, bbox):
    """
    Returns fall analysis for a single person's keypoints.
    Fall is determined primarily by the spine's angle to the horizontal.
    
    keypoints: array of shape (17, 2) or (17, 3). [x, y, conf]
    bbox: [x1, y1, x2, y2]
    """
    if keypoints is None or len(keypoints) == 0:
        # Fallback to bbox if keypoints are somehow missing
        x1, y1, x2, y2 = bbox
        w = abs(x2 - x1)
        h = abs(y2 - y1)
        if h == 0: return {'is_fallen': False, 'angle': 90.0, 'w': w, 'h': h}
        ratio = w / h
        return {
            'is_fallen': ratio > 1.3,
            'angle': 0.0 if ratio > 1.3 else 90.0,
            'w': int(w), 'h': int(h)
        }

    # Extract keypoints (assuming they are [x, y] or [x, y, conf])
    # COCO format: 5: L_shoulder, 6: R_shoulder, 11: L_hip, 12: R_hip
    def get_pt(idx):
        pt = keypoints[idx]
        if len(pt) == 3 and pt[2] < 0.3: # low confidence
            return None
        return (pt[0], pt[1])

    ls = get_pt(5)
    rs = get_pt(6)
    lh = get_pt(11)
    rh = get_pt(12)

    # Calculate mid-shoulder
    if ls and rs:
        mid_shoulder = ((ls[0] + rs[0]) / 2, (ls[1] + rs[1]) / 2)
    elif ls:
        mid_shoulder = ls
    elif rs:
        mid_shoulder = rs
    else:
        mid_shoulder = None

    # Calculate mid-hip
    if lh and rh:
        mid_hip = ((lh[0] + rh[0]) / 2, (lh[1] + rh[1]) / 2)
    elif lh:
        mid_hip = lh
    elif rh:
        mid_hip = rh
    else:
        mid_hip = None

    x1, y1, x2, y2 = bbox
    w = abs(x2 - x1)
    h = abs(y2 - y1)
    bbox_ratio = w / h if h > 0 else 0

    is_fallen = False
    angle = 90.0 # Default upright

    if mid_shoulder and mid_hip:
        # Calculate angle to horizontal ground
        dx = mid_hip[0] - mid_shoulder[0]
        dy = mid_hip[1] - mid_shoulder[1]
        
        # arctan2(y, x) where y=dy and x=dx. Angle 0 is horizontal, 90 is vertical.
        angle = math.degrees(math.atan2(abs(dy), abs(dx)))
        
        # If angle drops below our threshold, it's a fall
        if angle < Config.FALL_ANGLE_THRESHOLD:
            is_fallen = True

    # If keypoints claim it's upright (e.g. falling towards camera in 2D), but the 
    # bounding box shows they are completely compressed or spread out (ratio > 0.8),
    # or if keypoints just missed the fall, we fallback to bbox.
    # Standing ratio is ~0.3-0.4. When falling towards camera, it goes up to >0.8
    if bbox_ratio > 0.8:
        is_fallen = True
        
    return {
        'is_fallen': is_fallen,
        'angle': round(angle, 1),
        'w': int(w), 
        'h': int(h)
    }


def draw_frame_annotations(frame, detections, fall_confirmed, frame_number,
                            fps, fall_count, consecutive_frames):
    """
    Draw bounding boxes, poses (skeletons), and HUD overlay on a frame.
    """
    out = frame.copy()
    h_f, w_f = out.shape[:2]

    # Dark semi-transparent top bar
    overlay = out.copy()
    cv2.rectangle(overlay, (0, 0), (w_f, 52), (20, 20, 30), -1)
    cv2.addWeighted(overlay, 0.6, out, 0.4, 0, out)

    time_str = f"{frame_number / fps:.1f}s  |  Frame {frame_number}"
    cv2.putText(out, "FallGuard AI (Pose)", (10, 32),
                FONT, 0.75, (255, 255, 255), 2)
    cv2.putText(out, time_str, (w_f - 270, 32),
                FONT, 0.6, (180, 180, 180), 1)

    # Bottom HUD bar
    bar_y = h_f - 52
    overlay2 = out.copy()
    cv2.rectangle(overlay2, (0, bar_y), (w_f, h_f), (20, 20, 30), -1)
    cv2.addWeighted(overlay2, 0.6, out, 0.4, 0, out)

    falls_lbl = f"Falls detected: {fall_count}"
    conf_lbl  = f"Consecutive fall frames: {consecutive_frames}/{Config.FALL_CONFIRMATION_FRAMES}"
    cv2.putText(out, falls_lbl, (10, h_f - 22), FONT, 0.55, (72, 199, 116), 1)
    cv2.putText(out, conf_lbl,  (10, h_f - 4),  FONT, 0.45, (180, 180, 180), 1)

    # Active alert flash
    if fall_confirmed:
        border_thick = 8
        cv2.rectangle(out, (border_thick, border_thick),
                      (w_f - border_thick, h_f - border_thick),
                      COLOR_FALLEN, border_thick)
        alert_text = "!! FALL DETECTED !!"
        (tw, th), _ = cv2.getTextSize(alert_text, FONT, 1.1, 3)
        tx = (w_f - tw) // 2
        ty = h_f // 2
        cv2.putText(out, alert_text, (tx + 2, ty + 2), FONT, 1.1, (0, 0, 0), 4)
        cv2.putText(out, alert_text, (tx, ty), FONT, 1.1, (60, 60, 255), 3)

    # Draw each detected person's skeleton and bounding box
    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det['bbox']]
        posture = det['posture']
        conf    = det['confidence']
        kpts    = det.get('keypoints')

        color = COLOR_FALLEN if posture['is_fallen'] else COLOR_SAFE
        label = (f"FALLEN (Ang: {posture['angle']}) conf:{conf:.0%}"
                 if posture['is_fallen']
                 else f"Person (Ang: {posture['angle']}) conf:{conf:.0%}")

        # Label background
        (lw, lh), bl = cv2.getTextSize(label, FONT, FONT_SCALE, THICKNESS)
        cv2.rectangle(out, (x1, y1 - lh - bl - 6), (x1 + lw + 6, y1), color, -1)
        cv2.putText(out, label, (x1 + 3, y1 - bl - 3), FONT, FONT_SCALE,
                    (255, 255, 255), THICKNESS)

        # Bounding box
        box_thick = 3 if posture['is_fallen'] else 2
        cv2.rectangle(out, (x1, y1), (x2, y2), color, box_thick)

        # Draw Skeleton Lines
        if kpts is not None and len(kpts) > 0:
            # Draw edges
            for edge in SKELETON_EDGES:
                p1 = kpts[edge[0]]
                p2 = kpts[edge[1]]
                
                # Check confidence if available (usually index 2)
                conf1 = p1[2] if len(p1) > 2 else 1.0
                conf2 = p2[2] if len(p2) > 2 else 1.0
                
                if conf1 > 0.3 and conf2 > 0.3: # Only draw relatively confident edges
                    pt1 = (int(p1[0]), int(p1[1]))
                    pt2 = (int(p2[0]), int(p2[1]))
                    cv2.line(out, pt1, pt2, color, 3)
            
            # Draw nodes
            for p in kpts:
                pconf = p[2] if len(p) > 2 else 1.0
                if pconf > 0.3:
                    cv2.circle(out, (int(p[0]), int(p[1])), 4, (255, 255, 255), -1)

    return out


def frame_to_base64(frame):
    """Resize frame for preview and encode as base64 JPEG string."""
    h, w = frame.shape[:2]
    if w > PREVIEW_MAX_W:
        scale = PREVIEW_MAX_W / w
        frame = cv2.resize(frame, (PREVIEW_MAX_W, int(h * scale)),
                           interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode('.jpg', frame,
                           [cv2.IMWRITE_JPEG_QUALITY, PREVIEW_JPEG_QUALITY])
    if not ok:
        return ''
    return base64.b64encode(buf.tobytes()).decode('utf-8')


def process_video(video_path, user_id):
    """
    Generator — yields SSE-formatted strings.
    """
    from modules.database import log_fall_event, update_fall_event
    from modules.alerts import trigger_alerts

    model = get_model()
    cap   = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        yield _sse({'type': 'error', 'message': 'Cannot open video file.'})
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps          = cap.get(cv2.CAP_PROP_FPS) or 30.0
    orig_w       = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    orig_h       = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    video_filename = os.path.basename(video_path)

    base, ext = os.path.splitext(video_filename)
    out_filename = f"{base}_output.webm"
    upload_dir   = os.path.dirname(video_path)
    out_path     = os.path.join(upload_dir, out_filename)

    WORKING_MAX_W = 800
    if orig_w > WORKING_MAX_W:
        scale_factor = WORKING_MAX_W / float(orig_w)
        working_w = WORKING_MAX_W
        working_h = int(orig_h * scale_factor)
    else:
        working_w = orig_w
        working_h = orig_h

    frame_skip = max(1, int(fps / 10))
    writer_fps = fps / frame_skip

    # Use VP80 codec and .webm format. This avoids the missing OpenH264 DLL error 
    # on Windows, and WebM natively plays in all modern browsers out of the box.
    fourcc = cv2.VideoWriter_fourcc(*'VP80')
    writer = cv2.VideoWriter(out_path, fourcc, writer_fps, (working_w, working_h))

    yield _sse({
        'type':         'init',
        'total_frames': total_frames,
        'fps':          fps,
        'width':        orig_w,
        'height':       orig_h,
        'filename':     video_filename,
        'out_filename': out_filename,
        'message':      f'Processing {video_filename} — {total_frames} frames @ {fps:.0f} FPS'
    })

    # State tracking
    consecutive_fall_frames = 0
    last_alert_time         = 0.0
    fall_detected_count     = 0
    frame_number            = 0
    persons_detected_total  = 0

    frame_skip      = max(1, int(fps / 10)) 
    preview_every   = 3

    processed_count = 0
    fall_confirmed_flag = False

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Apply our fast resize to drop huge 1080p/4k payloads instantly
        if orig_w > WORKING_MAX_W:
            frame = cv2.resize(frame, (working_w, working_h), interpolation=cv2.INTER_AREA)

        frame_number += 1

        if frame_number % frame_skip != 0:
            continue

        processed_count += 1

        # YOLO inference (pose estimation)
        results = model(frame, conf=Config.DETECTION_CONFIDENCE, verbose=False)

        detections    = []
        fall_in_frame = False

        for result in results:
            if result.boxes is None:
                continue
            
            boxes = result.boxes.xyxy.cpu().numpy()
            confs = result.boxes.conf.cpu().numpy()
            
            # Keypoints are only available if using a -pose model
            keypoints_data = None
            if hasattr(result, 'keypoints') and result.keypoints is not None:
                # Get the points (shape usually [num_persons, 17, 2 or 3])
                # We'll use .data or .xy
                if hasattr(result.keypoints, 'data'):
                    keypoints_data = result.keypoints.data.cpu().numpy()
                elif hasattr(result.keypoints, 'xy'):
                    keypoints_data = result.keypoints.xy.cpu().numpy()

            for i in range(len(boxes)):
                bbox = boxes[i]
                confidence = float(confs[i])
                
                # Extract keypoints for this person
                person_kpts = None
                if keypoints_data is not None and len(keypoints_data) > i:
                    person_kpts = keypoints_data[i]
                
                posture = analyze_posture(person_kpts, bbox)

                detections.append({
                    'bbox':       bbox,
                    'confidence': confidence,
                    'posture':    posture,
                    'keypoints':  person_kpts
                })
                
                persons_detected_total += 1
                if posture['is_fallen']:
                    fall_in_frame = True

        # Multi-frame confirmation
        if fall_in_frame:
            consecutive_fall_frames += 1
        else:
            consecutive_fall_frames = max(0, consecutive_fall_frames - 2)

        fall_confirmed_flag = False
        current_time = time.time()

        if consecutive_fall_frames >= Config.FALL_CONFIRMATION_FRAMES:
            if (current_time - last_alert_time) > Config.FALL_COOLDOWN_SECONDS:
                fall_detected_count += 1
                last_alert_time = current_time
                consecutive_fall_frames = 0
                fall_confirmed_flag = True

                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                event_id = log_fall_event(
                    user_id=user_id,
                    status='confirmed',
                    video_filename=video_filename,
                    frame_number=frame_number,
                    notes=f'Fall at frame {frame_number} ({frame_number/fps:.1f}s)'
                )

                alert_success = False
                try:
                    alert_success = trigger_alerts(user_id, timestamp)
                    if alert_success:
                        update_fall_event(event_id, alert_sent=1)
                except Exception as e:
                    print(f"[DETECTION] Alert error: {e}")

                yield _sse({
                    'type':          'fall_detected',
                    'frame':         frame_number,
                    'time_in_video': f'{frame_number / fps:.1f}s',
                    'timestamp':     timestamp,
                    'event_id':      event_id,
                    'alert_sent':    alert_success,
                    'fall_count':    fall_detected_count,
                    'message':       f'FALL DETECTED at {frame_number/fps:.1f}s'
                })

        # Draw annotations
        display_frame = draw_frame_annotations(
            frame, detections, fall_confirmed_flag,
            frame_number, fps, fall_detected_count, consecutive_fall_frames
        )

        writer.write(display_frame)

        # Send preview
        progress = round(frame_number / total_frames * 100, 1)

        if processed_count % preview_every == 0:
            b64 = frame_to_base64(display_frame)
            yield _sse({
                'type':            'frame',
                'frame':           frame_number,
                'progress':        progress,
                'persons':         len(detections),
                'fall_in_frame':   fall_in_frame,
                'consecutive':     consecutive_fall_frames,
                'fall_count':      fall_detected_count,
                'frame_b64':       b64,
                'message':         f'Frame {frame_number} / {total_frames} ({progress}%)'
            })
        else:
            yield _sse({
                'type':      'progress',
                'frame':     frame_number,
                'progress':  progress,
                'persons':   len(detections),
                'fall_count': fall_detected_count,
                'message':   f'Frame {frame_number} / {total_frames} ({progress}%)'
            })

    cap.release()
    writer.release()

    yield _sse({
        'type':                  'complete',
        'total_frames_processed': frame_number,
        'falls_detected':        fall_detected_count,
        'persons_detected':      persons_detected_total,
        'out_filename':          out_filename,
        'message': f'Done. {fall_detected_count} fall(s) detected. Output video ready.'
    })

def _sse(data):
    """Format a dict as a Server-Sent Event string."""
    return f"data: {json.dumps(data)}\n\n"

format_sse = _sse
