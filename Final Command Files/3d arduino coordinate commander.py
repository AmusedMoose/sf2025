import time
import serial
import math

with open('command files/house_final.txt', 'r', encoding='utf-8') as file:
        commands = file.read().splitlines()

# with open('command files/sand_fineness_test.txt', 'r', encoding='utf-8') as file:
#         commands = file.read().splitlines()

lineNumber = 1
isLooping = True

ser = serial.Serial("/dev/cu.usbserial-10", 115200) # Establish Serial object with COM port and BAUD rate to match Arduino Port/rate
time.sleep(2) # Time delay for Arduino Serial initialization

zOffset = 0
squirtOffset = 0

# These are the *base* values before current offsets are applied.
base_x = 0.0
base_y = 0.0
base_z = 0.0 


#variables needed for math
poleSpace = 294.64  #future aiden, reminder that these are all centimeters
rotateOffset = 4
spaceOffset = 3
extruderOffset = 4.91
extruderSwingOffset = 2.2225
poleHeight = 163  #change depending on height of setup
motorZOffset = 5
extruderZOffset = 16.5

countsPerRev = 1600

subdivides = 10

def generateCounts(xLoc, yLoc, zLoc):
    # xLoc = xLoc/2 #obsolete
    # yLoc = yLoc/2 #obsolete
    # zLoc = zLoc/2.6 #obsolete
    partialXY = poleSpace / 2 - rotateOffset - extruderOffset
    partialZ = pow(poleHeight + motorZOffset - extruderZOffset - zLoc, 2)
    motor1Counts = round(((math.sqrt(pow(math.sqrt(pow(partialXY - xLoc, 2) + pow(partialXY + yLoc, 2)) - spaceOffset - extruderSwingOffset, 2) + partialZ)) / 6.35) * countsPerRev) # changed all 2.5s to 6.35 because forgot to go from imperial to metric
    motor2Counts = round(((math.sqrt(pow(math.sqrt(pow(partialXY + xLoc, 2) + pow(partialXY + yLoc, 2)) - spaceOffset - extruderSwingOffset, 2) + partialZ)) / 6.35) * countsPerRev)
    motor3Counts = round(((math.sqrt(pow(math.sqrt(pow(partialXY + xLoc, 2) + pow(partialXY - yLoc, 2)) - spaceOffset - extruderSwingOffset, 2) + partialZ)) / 6.35) * countsPerRev)
    motor4Counts = round(((math.sqrt(pow(math.sqrt(pow(partialXY - xLoc, 2) + pow(partialXY - yLoc, 2)) - spaceOffset - extruderSwingOffset, 2) + partialZ)) / 6.35) * countsPerRev)
    return (str(motor1Counts) + "," + str(motor2Counts) + "," + str(motor3Counts) + "," + str(motor4Counts))

def recieveCommand(key):
    arduinoData = ser.readline().decode('ascii').strip()
    if key in arduinoData:
        pass
    else:
        print("umm error i got '" + arduinoData + "' instead of '" + key + "' i'm kinda freaking out aughhhh")
        while True:
            pass

def moveCommand(xLoc, yLoc, zLoc, squirt):
    global lineNumber
    global base_x
    global base_y
    global base_z
    global final_z
    last_x = base_x
    last_y = base_y
    last_z = base_z + zOffset + squirtOffset
    base_x = xLoc
    base_y = yLoc
    base_z = zLoc
    final_z = base_z + zOffset + squirtOffset
    if squirt == "S" and squirtOffset != 0:
        squirtSend = "S"
    else:
        squirtSend = "_"
    print("moveLerp command to " + str(base_x) + "," + str(base_y) + "," + str(final_z))
    for i in range(1, subdivides+1):
        intermediate_x = last_x + (base_x - last_x) * (i/subdivides)
        intermediate_y = last_y + (base_y - last_y) * (i/subdivides)
        intermediate_z = last_z + (final_z - last_z) * (i/subdivides)
        toSend = "M" + squirtSend + generateCounts(intermediate_x, intermediate_y, intermediate_z) + "\n"
        ser.write(toSend.encode())
        print("sending segment: " + str(i) + "/" + str(subdivides) + " (" + toSend[:-1] + ")", end="\r")
        recieveCommand("ok")
    print("sent full move command: '" + toSend[:-1] + "' (coordinates are " + str(base_x) + "," + str(base_y) + "," + str(final_z) + ")")

def encoderCommand(xLoc, yLoc, zLoc):
    global lineNumber
    global base_x
    global base_y
    global base_z
    global final_z
    base_x = xLoc
    base_y = yLoc
    base_z = zLoc
    final_z = base_z + zOffset + squirtOffset
    toSend = "E" + generateCounts(base_x, base_y, final_z) + "\n"
    ser.write(toSend.encode())
    print("sent encoder command: '" + toSend[:-1] + "' (coordinates are " + str(base_x) + "," + str(base_y) + "," + str(final_z) + ")")
    recieveCommand("ok")

def upCommand(offset):
    global lineNumber
    global base_x
    global base_y
    global base_z
    global final_z
    base_x = 0
    base_y = 0
    base_z = 0
    final_z = base_z + zOffset + squirtOffset
    toSend = "M_" + generateCounts(base_x, base_y, (final_z + float(offset))) + "\n"
    ser.write(toSend.encode())
    print("sent encoder move command for offsetting: '" + toSend[:-1] + "'")
    recieveCommand("ok")
    toSend = "E" + generateCounts(base_x, base_y, final_z) + "\n"
    ser.write(toSend.encode())
    print("sent encoder zero command for offsetting: '" + toSend[:-1] + "'")
    recieveCommand("ok")

def offsetCommand(offset):
    global lineNumber
    global final_z
    global zOffset
    zOffset = offset
    final_z = base_z + zOffset + squirtOffset
    toSend = "M_" + generateCounts(base_x, base_y, final_z) + "\n"
    ser.write(toSend.encode())
    print("sent move offset command: '" + toSend[:-1] + "', zOffset is now " + str(zOffset))
    recieveCommand("ok")


while isLooping is True:

    # Check if we've run out of commands
    if lineNumber > len(commands):
        print("\nEnd of command file reached.")
        break

    # Get and clean the current command line
    print(f"code line {lineNumber}, ", end="")
    command = commands[(lineNumber - 1)].strip() # because we start on line 1 lol
    
    # Skip empty lines
    if not command:
        lineNumber += 1
        continue

    # -----------------------logic for sending command-----------------------

    if command[0] == "E": # set encoder counts to position -- MUST BE FIRST THING OTHERWISE STUFF WOULD NOT BE GOOD
        coords = command[1:].split(',')
        encoderCommand(float(coords[0]), float(coords[1]), float(coords[2]))
        lineNumber += 1

    elif command[0] == "M": # move to XYZ position
        if command[1] == "S":
            coords = command[2:].split(',')
            squirtt = "S"
        elif command[1] == "_":
            coords = command[2:].split(',')
            squirtt = "_"
        else:
            coords = command[1:].split(',')
            squirtt = "_"
        moveCommand(float(coords[0]), float(coords[1]), float(coords[2]), squirtt)
        lineNumber += 1

    elif command[0] == "/" or command[0] == ";": # display comment
        print("has comment '" + command[1:] + "'")
        lineNumber += 1

    elif command[0] == "P": # pause until user confirms/does smth
        squirtOffset = 0 # Reset squirt offset when pause is hit
        print("pausing for user input:")
        print("   'C': resume at next line")
        print("   'S#': resume from line # (leave blank for suggested line " + command[1:] + ")")
        print("   'M#,#,#': move to specific point")
        print("   'E#,#,#': set encoder counts to specific point")
        print("   'U': pull motors up (neg=down)")
        print("   'O#': change Z offset from '" + str(zOffset) + "' to # (applied to base_z)")
        print("   'R': resume from current line, but enable glue squirting offset (1 cm above normal)")
        print("----------------------------------------------------")
        usrInput = input("command: ")
        if usrInput == "C":
            print("Resuming at current point") 
            lineNumber += 1
        elif usrInput[0] == "S":
            if len(usrInput) > 1:
                lineNumber = int(usrInput[1:])
            else:
                lineNumber = int(command[1:])
            print("Resuming at line " + str(lineNumber))
        elif usrInput[0] == "M":
            if usrInput[1] == "S":
                coords = usrInput[2:].split(',')
                squirtt = "S"
            elif usrInput[1] == "_":
                coords = usrInput[2:].split(',')
                squirtt = "_"
            else:
                coords = usrInput[1:].split(',')
                squirtt = "_"
            moveCommand(float(coords[0]), float(coords[1]), float(coords[2]), squirtt) #no lineNumber += 1, so it stays on current line
        elif usrInput[0] == "E":
            coords = usrInput[1:].split(',')
            encoderCommand(float(coords[0]), float(coords[1]), float(coords[2])) #no lineNumber += 1, so it stays on current line
        elif usrInput[0] == "U":
            upCommand(usrInput[1:]) #no lineNumber += 1, so it stays on current line
        elif usrInput[0] == "O":
            offsetCommand(float(usrInput[1:])) #no lineNumber += 1, so it stays on current line
        elif usrInput[0] == "R":
            print("Resuming at current spot, but with additional offset for glue pass")
            squirtOffset = 1
            lineNumber += 1
        else:
            print("Did not understand command '" + usrInput + "', resuming at current point")
            lineNumber += 1

    elif command[0] == "B": # blink LED on arduino
        toSend = command + "\n"
        ser.write(toSend.encode())
        print("sent blink command: '" + toSend[:-1] + "'")
        recieveCommand("ok")
        lineNumber += 1

    else:
        print("i didn't understand the command '" + command + "', sorry")
        break
    
print("yayy done!")