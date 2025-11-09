import cv2 
import mediapipe as mp
import math 
import pyfirmata
import numpy as np

#inform pyfirmata which port is used
my_port = 'COM3'
board = pyfirmata.Arduino(my_port)
iter8 = pyfirmata.util.Iterator(board)
iter8.start()

pin9 = board.get_pin('d:9:s')

#Mediapipe drawing and hand detection
mp_drawing = mp.solutions.drawing_utils
hand_mpDraw = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

#Function move servo motor
def move_servo(angle):
    pin9.write(angle)

#Function to draw a dotted line
def drawline(img, pt1, pt2, color, thickness=1, style='dotted', gap=20):
    dist = ((pt1[0] - pt2[0]) ** 2 + (pt1[1] - pt2[1]) ** 2) ** .5
    pts = []
    for i in np.arange(0, dist, gap):  # Fixed: arange not arrange
        r = i/dist
        x = int((pt1[0] * (1-r) + pt2[0] * r) + .5)
        y = int((pt1[1] * (1-r) + pt2[1] * r) + .5)
        p = (x, y)
        pts.append(p)
    if style == 'dotted': 
        for p in pts: 
            cv2.circle(img, p, thickness, color, -1)
    else:
        s = pts[0]
        e = pts[0]
        i = 0
        for p in pts: 
            s = e
            e = p 
            if i % 2 == 1:
                cv2.line(img, s, e, color, thickness)
            i += 1

cap = cv2.VideoCapture(0)  # Fixed: VideoCapture not VideoCatpure
distance = 0

with mp_hands.Hands(
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5) as hands: 
    while cap.isOpened():
        success, image = cap.read()

        if not success:
            print("Failed to capture image")
            continue

        image = cv2.flip(image, 1)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = hands.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        #exit button
        exit_x, exit_y = 700, 100
        exit_w, exit_h = 400, 100

        #display distance and angle
        cv2.rectangle(image, (exit_x, exit_y), (exit_x + exit_w, exit_y + exit_h), (0, 0, 255), 2)
        cv2.putText(image, "EXIT", (exit_x + 35, exit_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                #draw hand landmarks
                hand_mpDraw.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                #get thumb and index finger positions
                thumb_tip = hand_landmarks.landmark[4]
                index_tip = hand_landmarks.landmark[8]

                #convert normalized coords to pixel coords
                h, w, c = image.shape
                thumb_x, thumb_y = int(thumb_tip.x * w), int(thumb_tip.y * h)
                index_x, index_y = int(index_tip.x * w), int(index_tip.y * h)

                #draw circles on fingertips
                cv2.circle(image, (thumb_x, thumb_y), 15, (255, 0, 0), cv2.FILLED)
                cv2.circle(image, (index_x, index_y), 15, (255, 0, 0), cv2.FILLED)

                #draw line between fingers
                drawline(image, (thumb_x, thumb_y), (index_x, index_y), (255, 0, 0), 3)

                #calculate distance between fingers
                distance = math.sqrt((thumb_x - index_x)**2 + (thumb_y - index_y)**2)

                #map distance to servo angle (0-180)
                angle = np.interp(distance, [30, 300], [0, 180])
                angle = int(np.clip(angle, 0, 180))

                #move servo
                move_servo(angle)
                
                #display distance and angle
                cv2.putText(image, f"Distance: {int(distance)}", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(image, f"Angle: {angle}", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

                if exit_x < index_x < exit_x + exit_w and exit_y < index_y < exit_y + exit_h:
                    cv2.rectangle(image, (exit_x, exit_y), (exit_x + exit_w, exit_y + exit_h), (0, 255, 0), cv2.FILLED)
                    cv2.putText(image, "EXITING...", (exit_x + 10, exit_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)  # Fixed this line
                    cv2.imshow('Hand Tracking - Servo Control', image)
                    cv2.waitKey(1000)
                    break

        cv2.imshow('Hand Tracking - Servo Control', image)

        if cv2.waitKey(5) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()  # Fixed: destroyAllWindows not destroyALLWindows
    board.exit()