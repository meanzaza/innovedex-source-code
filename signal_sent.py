import cv2
import zmq
import torch
from ultralytics import YOLO
import time

# ─────────── Load YOLO Model ───────────

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
model = YOLO(r"C:\Users\panis\runs\detect\train3\weights\best.pt")
model.to(device)
model.eval()

# ─────────── ZMQ REP Socket ───────────

context = zmq.Context()
socket = context.socket(zmq.REP)
socket.bind("tcp://*:5551")
print('🔌 Camera detection server started on port 5551')

# ─────────── Camera ───────────

cap = cv2.VideoCapture(1)
if not cap.isOpened():
    print('❌ Cannot open camera')
    exit()



class_mapping = {
'red': 'red',
'green': 'green',
'blue': 'blue'
}

cv2.namedWindow('Camera POV”, cv2.WINDOW_NORMAL')

def detect_color_once():
    #ตรวจจับสีครั้งเดียวเมื่อมีการร้องขอ
    ret, frame = cap.read()
    if not ret:
        print('❌ Cannot read frame')
        return 'none'

    frame_resized = cv2.resize(frame, (640, 640))

    # Run YOLO detection
    results = model(frame_resized, conf=0.6)[0]
    detected_color = "none"

    for box in results.boxes:
        cls_id = int(box.cls.item())
        class_name = model.names[cls_id]
        conf = float(box.conf.item())
        
        if class_name in class_mapping:
            detected_color = class_mapping[class_name]
            print(f"📸 Detected: {class_name} (confidence: {conf:.2f})")
            
            # Draw detection boxes
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            color_map = {"red": (0, 0, 255), "green": (0, 255, 0), "blue": (255, 0, 0)}
            box_color = color_map.get(class_name, (255, 255, 255))
            cv2.rectangle(frame_resized, (x1, y1), (x2, y2), box_color, 2)
            cv2.putText(frame_resized, f"{class_name} {conf:.2f}",
                        (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, box_color, 2)
            break  # หยุดที่การตรวจจับแรก

    # แสดงภาพ
    cv2.imshow("Camera POV", frame_resized)
    cv2.waitKey(1)

    return detected_color


try:
    detect_color_once()
    print('🤖 Waiting for robot requests…')
    while True:
    # รอคำขอจากหุ่นยนต์
        try:
            request = socket.recv_string()
            print(f'📥 Robot requested: {request}')
            # ให้เวลากล้องอัพเดทภาพ
            time.sleep(0.5)
        
            # ตรวจจับสีใหม่
            color = detect_color_once()
            print(f"📤 Sending back: {color}")
            
            # ส่งกลับให้หุ่นยนต์
            socket.send_string(color)
        
        except Exception as e:
            print(f"❌ Error: {e}")
            socket.send_string("none")

except KeyboardInterrupt:
    print('\n⛔ Keyboard interrupt detected. Shutting down…')

finally:
    cap.release()
    cv2.destroyAllWindows()
    socket.close()
    context.term()
    print('✅ Camera detection system stopped.')