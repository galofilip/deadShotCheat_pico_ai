import serial
import time
import win32gui

# Change to your Pico's COM port
ser = serial.Serial('COM7', baudrate=115200)

time.sleep(3)
flags, hcursor, (x1, y1) = win32gui.GetCursorInfo()
time.sleep(0.2)
ser.write(f"{50},{0}\n".encode())
time.sleep(0.2)
flags, hcursor, (x2, y2) = win32gui.GetCursorInfo()
time.sleep(0.2)
ser.write(f"{100},{0}\n".encode())
time.sleep(0.2)
flags, hcursor, (x3, y3) = win32gui.GetCursorInfo()

print(f"the mouse pos at strat: {x1}")
print(f"then the mouse moved 50(units), and got to this pos: {x2}")
print(f"then the mouse moved 100(units), and got to this pos: {x3}")

ser.close()

# 100 units = 150 pixles
# 