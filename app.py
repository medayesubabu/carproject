import time
import threading
import psutil

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    Response,
    url_for,
)

from auth import auth_bp, login_required
from camera import VideoCamera
from config import Config
from motor import MotorController


app = Flask(__name__)

app.config.from_object(Config)

app.register_blueprint(auth_bp)


# ==========================
# Hardware Initialization
# ==========================

try:
    motor = MotorController()
    #default speed after restart/power on 
    motor.set_speed(30)
    print("[INFO] Motor controller initialized")

except Exception as e:
    print("[ERROR] Motor initialization failed:", e)
    motor = None


current_speed = 30
video_camera = None


# Motor safety lock

motor_lock = threading.Lock()


# Emergency stop timer

last_command_time = time.time()

MOTOR_TIMEOUT = 5



# ==========================
# Camera Initialization
# ==========================

def get_camera():

    global video_camera

    if video_camera is None:

        video_camera = VideoCamera()

    return video_camera



# ==========================
# Emergency Stop Monitor
# ==========================

def motor_watchdog():

    global last_command_time

    while True:

        time.sleep(1)

        if motor:

           if motor and (time.time() - last_command_time > MOTOR_TIMEOUT):

                with motor_lock:

                    motor.stop()



watchdog_thread = threading.Thread(
    target=motor_watchdog,
    daemon=True
)

watchdog_thread.start()



# ==========================
# Routes
# ==========================


@app.route('/')
def index():

    return redirect(
        url_for('auth.login')
    )



@app.route('/dashboard')
@login_required
def dashboard():

    return render_template(
        'dashboard.html'
    )



# ==========================
# Video Streaming
# ==========================

def gen(camera):

    while True:

        try:

            frame = camera.get_frame()

            if frame is None:
                time.sleep(0.01)
                continue

            yield (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n'
                + frame +
                b'\r\n'
            )

        except GeneratorExit:
            print("[INFO] Video client disconnected")
            break

        except Exception as e:
            print("[STREAM ERROR]", e)
            time.sleep(0.1)



@app.route('/video_feed')
@login_required
def video_feed():

    cam = get_camera()

    return Response(
        gen(cam),
        mimetype=
        'multipart/x-mixed-replace; boundary=frame'
    )

#===========================================
#motor control
#=========================================

@app.route('/control', methods=['POST'])
@login_required
def control():

    global last_command_time


    data = request.get_json(silent=True)


    if not data:

        return jsonify({

            "status":"error",
            "message":"No JSON received"

        }),400



    action = data.get("action")
    speed = data.get("speed")  # Capture live slider value if sent

    print("[COMMAND]", action)



    if motor is None:

        return jsonify({

            "status":"error",
            "message":"Motor unavailable"

        }),500




    with motor_lock:
        if speed is not None:
            motor.set_speed(speed)



        if action == "forward":

            motor.forward()



        elif action == "backward":

            motor.backward()



        elif action == "left":

            motor.left()



        elif action == "right":

            motor.right()



        elif action == "stop":

            motor.stop()



        else:

            return jsonify({

                "status":"error",
                "message":"Invalid command"

            }),400



        last_command_time = time.time()



    return jsonify({

        "status":"success",

        "action":action,

        "speed":motor.speed

    })

 #===========================================
 #speed control
 #=============================================   
@app.route('/speed', methods=['POST'])
@login_required
def speed_control():

    global current_speed

    if motor is None:
        return jsonify({
            "status": "error",
            "message": "Motor unavailable"
        }), 500


    data = request.get_json()

    if not data:
        return jsonify({
            "status": "error",
            "message": "No speed received"
        }),400


    speed = int(data.get("speed",30))


    speed = max(0,min(100,speed))


    with motor_lock:

        current_speed = speed

        motor.set_speed(speed)


    print(f"[INFO] Dashboard speed = {speed}%")

    return jsonify({
        "status":"success",
        "speed":speed
    })

# ==========================
# System Status
# ==========================

@app.route('/status')
@login_required
def status():


    cpu_usage = psutil.cpu_percent()

    ram_usage = psutil.virtual_memory().percent



    if video_camera:

        current_fps = round(
            video_camera.fps,
            2
        )

        detected_objects = (
            video_camera
            .detector
            .get_current_labels()
        )


    else:

        current_fps = 0

        detected_objects = []



    return jsonify(
        {
            "cpu":cpu_usage,
            "ram":ram_usage,
            "fps":current_fps,
            "objects":detected_objects
        }
    )



# ==========================
# Application Start
# ==========================

if __name__ == "__main__":


    try:

        app.run(
            host="0.0.0.0",
            port=5000,
            debug=False,
            threaded=True
        )


    finally:


        print(
            "Shutting down..."
        )


        if video_camera:
             try:
                 video_camera.stop()
             except Exception as e:
                 print("Camera cleanup:", e)
        if motor:
             try:
                 motor.cleanup()
             except Exception as e:
                 print("Motor cleanup:", e)
        print(" Shutdown complete.")
