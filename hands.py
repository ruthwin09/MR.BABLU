def watch(send, stop):
    import time
    import cv2
    import mediapipe as mp
    from math import hypot
    vision = mp.tasks.vision
    base = mp.tasks.BaseOptions
    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        options = vision.GestureRecognizerOptions(base_options=base(model_asset_path="gesture_recognizer.task"))
        hand_options = vision.HandLandmarkerOptions(base_options=base(model_asset_path="hand_landmarker.task"))
        with vision.GestureRecognizer.create_from_options(options) as classifier, \
             vision.HandLandmarker.create_from_options(hand_options) as tracker:
            previous, count = "", 0
            while not stop.wait(.12):
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("Camera disconnected")
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                gestures = classifier.recognize(image).gestures
                name = gestures[0][0].category_name if gestures else ""
                if name not in ("Open_Palm","Closed_Fist"):
                    hands = tracker.detect(image).hand_landmarks
                    if hands:
                        a,b = hands[0][4],hands[0][8]
                        if hypot(a.x-b.x,a.y-b.y)<.04:
                            name = "pinch"
                count = count+1 if name == previous else 1
                previous = name
                if count == 4 and name in ("Open_Palm","Closed_Fist","pinch"):
                    send("gesture",name)
    finally:
        camera.release()
