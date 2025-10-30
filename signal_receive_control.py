import zmq
import time
from pyfirmata2 import Arduino
import threading
import tkinter as tk

# Connect to Arduino
board = Arduino('COM4')  # Update this to your port
servo_pin_right = board.get_pin('d:2:s')
servo_pin_left = board.get_pin('d:13:s')
servo_pin_base = board.get_pin('d:10:s')
servo_pin_grip = board.get_pin('d:9:s')

# Initial angles
angle_left = 90
angle_right = 90
angle_base = 90
angle_grip = 94
delay_per_step = 0.01
angle_step = 1

robot_state = "detecting"
color = ["","",""]
location = [45,140,180]

servo_pin_base.write(angle_base)
servo_pin_left.write(angle_left)
servo_pin_right.write(angle_right)
servo_pin_grip.write(angle_grip)

time.sleep(0.5)


# ─────────── Servo Control Functions ───────────

import time

def move_servos(target_angle, step_delay=0.02, step_size=1):
    global angle_left, angle_right

    # Clamp target
    target_angle = max(0.0, min(180.0, target_angle))
    target_left = target_angle
    target_right = 180.0 - target_angle

    # Move left servo
    step_left = step_size if target_left > angle_left else -step_size
    angle = angle_left
    while (step_left > 0 and angle <= target_left) or (step_left < 0 and angle >= target_left):
        angle = max(0.0, min(180.0, angle))
        servo_pin_left.write(angle)
        time.sleep(step_delay)
        angle += step_left
    angle_left = target_left

    # Move right servo
    step_right = step_size if target_right > angle_right else -step_size
    angle = angle_right
    while (step_right > 0 and angle <= target_right) or (step_right < 0 and angle >= target_right):
        angle = max(0.0, min(180.0, angle))
        servo_pin_right.write(angle)
        time.sleep(step_delay)
        angle += step_right
    angle_right = target_right

    print(f"MOVED TO → L: {angle_left}, R: {angle_right}")


def move_left_servo(target_angle, step_delay, step_size):
    global angle_left

    target_angle = max(0.0, min(180.0, target_angle))
    step = step_size if target_angle > angle_left else -step_size

    while abs(angle_left - target_angle) > 0.01:
        angle_left += step
        if (step > 0 and angle_left > target_angle) or (step < 0 and angle_left < target_angle):
            angle_left = target_angle

        servo_pin_left.write(angle_left)
        print(f"LEFT: {angle_left:.2f}°")
        time.sleep(step_delay)


def move_right_servo(target_angle, step_delay, step_size):
    global angle_right

    target_angle = max(0.0, min(180.0, target_angle))
    step = step_size if target_angle > angle_right else -step_size

    while abs(angle_right - target_angle) > 0.01:
        angle_right += step
        if (step > 0 and angle_right > target_angle) or (step < 0 and angle_right < target_angle):
            angle_right = target_angle

        servo_pin_right.write(angle_right)
        print(f"RIGHT: {angle_right:.2f}°")
        time.sleep(step_delay)


def rotate_to(target_angle, step_delay=0.02, step_size=1):
    global angle_base
    target_angle = max(0.0, min(180.0, target_angle))
    step = step_size if target_angle > angle_base else -step_size

    angle = angle_base
    while (step > 0 and angle <= target_angle) or (step < 0 and angle >= target_angle):
        angle = max(0.0, min(180.0, angle))
        servo_pin_base.write(angle)
        time.sleep(step_delay)
        angle += step

    angle_base = target_angle
    print(f"ROTATED TO → {angle_base:.2f}°")

def move_dual_servos(target_left, target_right, step_delay=0.02, step_size=1):
    global angle_left, angle_right

    # Clamp angles
    target_left = max(0.0, min(180.0, target_left))
    target_right = max(0.0, min(180.0, target_right))

    # Determine step directions
    step_left = step_size if target_left > angle_left else -step_size
    step_right = step_size if target_right > angle_right else -step_size

    # Initialize current positions
    current_left = angle_left
    current_right = angle_right

    # Keep going until both reach their targets
    while abs(current_left - target_left) > 0.01 or abs(current_right - target_right) > 0.01:

        # Move left if not at target
        if abs(current_left - target_left) > 0.01:
            current_left += step_left
            if (step_left > 0 and current_left > target_left) or (step_left < 0 and current_left < target_left):
                current_left = target_left
            servo_pin_left.write(current_left)
            angle_left = current_left  # Update global

        # Move right if not at target
        if abs(current_right - target_right) > 0.01:
            current_right += step_right
            if (step_right > 0 and current_right > target_right) or (step_right < 0 and current_right < target_right):
                current_right = target_right
            servo_pin_right.write(current_right)
            angle_right = current_right  # Update global

        print(f"LEFT: {current_left:.2f}°, RIGHT: {current_right:.2f}°")
        time.sleep(step_delay)

def zmq_detection_request():
    global color, robot_state
    context = zmq.Context()
    socket = context.socket(zmq.SUB)
    socket.connect("tcp://localhost:5555")  # Corrected port from previous discussion
    socket.setsockopt_string(zmq.SUBSCRIBE, "")
'''
    # Initial buffer clear
    while True:
        try:
            # Use a non-blocking receive to clear any buffered old messages
            msg = socket.recv_string(zmq.NOBLOCK)
            print(f"Cleared old message: {msg}")
        except zmq.Again:
            # No more messages to clear
            break
    
    while True:
        if robot_state == "detecting":
            for i in range(3):
                move_dual_servos(62.5, 68.5, 0.02, 0.5)
                rotate_to(location[i], 0.02, 1)

                # Pause to give the camera script time to detect
                # Now, clear the buffer again just before receiving
                # This ensures we get the most up-to-date message for the current position
                while True:
                    try:
                        _ = socket.recv_string(zmq.NOBLOCK)
                    except zmq.Again:
                        break

                # Wait for and receive the *new* message
                reply = socket.recv_string()
                print(reply)
                color[i] = reply
                print(f"🧠 Detected '{reply}' at location[{i}]")

            robot_state = "picking"
        time.sleep(0.1)
'''

def control_grip(direction):
    global angle_grip

    if direction == "open":
        servo_pin_grip.write(94)
    elif direction == "close":
        servo_pin_grip.write(64)
    elif direction == "lock":
        servo_pin_grip.write(62)


# ─────────── ZMQ Detection Request (แก้ไขเป็น REQ-REP) ───────────

def zmq_detection_request():
    global color, robot_state
    # เปลี่ยนเป็น REQ socket
    context = zmq.Context()
    socket = context.socket(zmq.REQ)
    socket.connect("tcp://localhost:5551")
    socket.setsockopt(zmq.RCVTIMEO, 10000)  # Timeout 10 วินาที
    socket.setsockopt(zmq.SNDTIMEO, 5000)   # Send timeout 5 วินาที

    print("🔌 Connected to camera detection system")

    while True:
        if robot_state == "detecting":
            for i in range(3):
                print(f"📍 Moving to position {i+1}/3 (angle: {location[i]}°)")
                
                # เคลื่อนไปยังตำแหน่งตรวจจับ
                move_dual_servos(53, 61, 0.02, 0.5)
                rotate_to(location[i], 0.02, 1)
                
                # รอให้หุ่นยนต์หยุดสั่น
                time.sleep(2)
                print(f"📸 Requesting color detection at position {i}...")
                
                try:
                    # ส่งคำขอไปยังกล้อง
                    request_msg = f"detect_position_{i}"
                    socket.send_string(request_msg)
                    
                    # รับผลการตรวจจับ
                    reply = socket.recv_string()
                    color[i] = reply
                    
                    print(f"✅ Position[{i}]: {reply}")
                    
                except zmq.Again:
                    print(f"⏰ Timeout at position {i}")
                    color[i] = "none"
                except Exception as e:
                    print(f"❌ Error at position {i}: {e}")
                    color[i] = "none"
                
                time.sleep(1)  # หน่วงเวลาระหว่างตำแหน่ง

            print(f"🎯 Final Color Map: {color}")
            robot_state = "picking"
            
        time.sleep(0.1)

def move_to_base():
    rotate_to(0,0.02,angle_step)
    time.sleep(0.2)
    move_dual_servos(99, 47, 0.02, 0.5)

def move_to_right():
    #rotate to first pos
    rotate_to(51,0.02,angle_step)
    move_dual_servos(86, 55.5, 0.02, 0.5)
    control_grip('open')
    time.sleep(0.2)
    #bend down
    move_dual_servos(51.5, 114.5, 0.02, 0.5)
    control_grip('close')
    #move up
    move_dual_servos(99, 47, 0.02, 0.5)

    control_grip('lock')
    time.sleep(0.2)

    #move to base
    move_to_base()
    control_grip('open')
    
def move_to_mid():
    #rotate to first pos
    rotate_to(140.5,0.02,0.5)
    move_dual_servos(86, 55.5, 0.02, 0.5)
    control_grip('open')
    #bend down
    move_dual_servos(46.5, 119, 0.02, 0.5)
    control_grip('close')
    #move up
    move_dual_servos(99, 47, 0.02, 0.5)

    control_grip('lock')
    time.sleep(0.2)
    #move to base
    move_to_base()
    control_grip('open')
    

def move_to_left():
    #rotate to last pos
    rotate_to(180,0.02,0.5)
    move_dual_servos(86, 55.5, 0.02, 0.5)
    control_grip('open')
    #bend down
    move_dual_servos(33, 115.5, 0.02, 0.5)
    control_grip('close')
    #move up
    move_dual_servos(99, 47, 0.02, 0.5)

    control_grip('lock')
    #move to base
    move_to_base()
    control_grip('open')

def finish_good():
    move_dual_servos(92, 54, 0.02, 0.5)
    #rotate to bae
    rotate_to(0,0.02,0.5)
    #move up
    move_dual_servos(89, 23, 0.02, 0.5)
    #move down
    move_dual_servos(64, 72.5, 0.02, 0.5)
    control_grip('close')
    #move to finish
    rotate_to(98, 0.02,0.5)
    #first push
    move_left_servo(74.5, 0.02, 0.5)
    move_right_servo(120, 0.02, 0.5)
    control_grip('open')
    #move back
    move_dual_servos(20.5, 88.5, 0.02, 0.5)
    control_grip('close')
    rotate_to(96, 0.02, 0.5)
    #second push
    move_right_servo(81, 0.02, 0.5)
    move_left_servo(74.5, 0.02, 0.5)
    #end
    time.sleep(0.1)

def finish_good2():
    move_dual_servos(92, 54, 0.02, 0.5)
    #rotate to bae
    rotate_to(180,0.02,0.5)
    #move up
    move_dual_servos(89, 23, 0.02, 0.5)
    #move down
    move_dual_servos(64, 72.5, 0.02, 0.5)
    control_grip('close')
    #move to finish
    rotate_to(98, 0.02,0.5)
    #first push
    move_left_servo(74.5, 0.02, 0.5)
    move_right_servo(120, 0.02, 0.5)
    #move back
    move_dual_servos(20.5, 88.5, 0.02, 0.5)
    control_grip('close')
    rotate_to(96, 0.02, 0.5)
    #second push
    move_right_servo(81, 0.02, 0.5)
    move_left_servo(74.5, 0.02, 0.5)
    #end
    time.sleep(0.5)

def safety():
    move_dual_servos(48.5, 107, 0.02, 0.5)
    control_grip('open')
    rotate_to(75, 0.02, 0.5)
    move_dual_servos(78.5, 96, 0.02, 0.5)
    rotate_to(85, 0.02, 0.5)
    control_grip('close')
    rotate_to(90, 0.02, 0.5)
    move_right_servo(96.5, 0.02, 0.5)
    control_grip('open')
    move_left_servo(39.5, 0.02, 0.5)
    move_right_servo(84, 0.02, 0.5)


def robot_main_loop():
    global robot_state
    try:
        while True:
            if robot_state == "picking":
                print("🎯 Color Map:", color)

                # RED
                for i in range(3):
                    if color[i] == "red":
                        print("→ Picking red")
                        if i == 0:
                            move_to_right()
                        elif i == 1:
                            move_to_mid()
                        elif i == 2:
                            move_to_left()     
                    time.sleep(0.5)    

                # GREEN
                for i in range(3):
                    if color[i] == "green":
                        print("→ Picking green")
                        if i == 0:
                            move_to_right()
                        elif i == 1:
                            move_to_mid()
                        elif i == 2:
                            move_to_left()  
  

                                # none
                for i in range(3):
                    if color[i] == "none":
                        print("→ Picking none")
                        if i == 0:
                            move_to_right()
                        elif i == 1:
                            move_to_mid()
                        elif i == 2:
                            move_to_left()     

                # BLUE
                for i in range(3):
                    if color[i] == "blue":
                        print("→ Picking blue")
                        if i == 0:
                            move_to_right()
                        elif i == 1:
                            move_to_mid()
                        elif i == 2:
                            move_to_left()  

                finish_good()
                finish_good()
                move_dual_servos(20.5, 88.5, 0.02, 0.5)

                robot_state = "done"
                time.sleep(0.1)

    except KeyboardInterrupt:
        print("⛔ Interrupted by user")
    finally:
        board.exit()
        print("🚪 Board disconnected")

def start_all():
    print("▶ Starting detection and main loop...")
    threading.Thread(target=zmq_detection_request, daemon=True).start()
    threading.Thread(target=robot_main_loop, daemon=True).start()
    start_button.destroy()  # remove button so it can't be clicked again

# GUI
root = tk.Tk()
root.title("Robot Control")

start_button = tk.Button(root, text="START", font=("Arial", 16), command=start_all)
start_button.pack(padx=50, pady=50)

root.mainloop()
