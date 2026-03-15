// ╔══════════╦═══════╦══════════╗
// ║          ║2D View║          ║
// ║ Motor 1  ╚═══════╝  Motor 4 ║
// ║   █─────────────────────█   ║
// ║   │⟍                   ⟋│  ║
// ║   │  ⟍       X+      ⟋  │  ║
// ║   │    ⟍     ↑     ⟋    │  ║
// ║   │      ⟍   │   ⟋      │  ║
// ║   │        ⟍ │ ⟋        │  ║
// ║   │          0───→ Y+    │  ║
// ║   │        ⟋ ⇧ ⟍        │  ║
// ║   │      ⟋ (0,0) ⟍      │  ║
// ║   │    ⟋           ⟍    │  ║
// ║   │  ⟋               ⟍  │  ║
// ║   │⟋                   ⟍│  ║
// ║   █─────────────────────█   ║
// ║ Motor 2             Motor 3 ║
// ╚═════════════════════════════╝

#include <AccelStepper.h>
#include <MultiStepper.h>

#define directionPin1 2
#define stepPin1 3
#define directionPin2 4
#define stepPin2 5
#define directionPin3 6
#define stepPin3 7
#define directionPin4 8
#define stepPin4 9

#define gluePin 12

char receivedChar;

AccelStepper stepper1(1, stepPin1, directionPin1);
AccelStepper stepper2(1, stepPin2, directionPin2);
AccelStepper stepper3(1, stepPin3, directionPin3);
AccelStepper stepper4(1, stepPin4, directionPin4);

MultiStepper steppersControl;

long targetSteps[4] = { 0, 0, 0, 0 };

int partIndex = 0;
int startIndex = 0;
int endIndex = 0;

String recievedString;

void split4String(String recievedString, long* tempSteps) {  //logic for string splitting
  partIndex = 0;
  startIndex = 0;
  endIndex = 0;

  while (endIndex != -1) {
    endIndex = recievedString.indexOf(',', startIndex);  // Find the next comma

    if (endIndex == -1) {  // If no more commas, take the rest of the string
      tempSteps[partIndex++] = recievedString.substring(startIndex).toFloat();
    } else {
      tempSteps[partIndex++] = recievedString.substring(startIndex, endIndex).toFloat();
      startIndex = endIndex + 1;  // Move start index past the comma
    }
  }
}

void setup() {
  pinMode(13, OUTPUT);
  digitalWrite(13, LOW);
  pinMode(gluePin, OUTPUT);
  digitalWrite(gluePin, LOW);

  stepper1.setMaxSpeed(500);
  stepper2.setMaxSpeed(500);
  stepper3.setMaxSpeed(500);
  stepper4.setMaxSpeed(500);

  Serial.begin(115200);

  steppersControl.addStepper(stepper1);
  steppersControl.addStepper(stepper2);
  steppersControl.addStepper(stepper3);
  steppersControl.addStepper(stepper4);
}

void loop() {
  if (Serial.available() > 0) {
    // Input is available, proceed to read
    recievedString = Serial.readStringUntil('\n');

    if (recievedString[0] == 'M') {  //move to location, format for move command = M[squirt / don't squirt][encodercounts],[encodercounts],[encodercounts],[encodercounts]

      Serial.println("ok");

      split4String(recievedString.substring(2), targetSteps);

      steppersControl.moveTo(targetSteps);

      if (recievedString[1] == 'S') {
        digitalWrite(gluePin, HIGH);
        digitalWrite(13, HIGH);
      }

      steppersControl.runSpeedToPosition();

      digitalWrite(gluePin, LOW);
      digitalWrite(13, LOW);

    } else if (recievedString[0] == 'E') {  //set encoder counts to position, format for encoder command = E[encodercounts],[encodercounts],[encodercounts],[encodercounts]

      split4String(recievedString.substring(1), targetSteps);

      stepper1.setCurrentPosition(targetSteps[0]);
      stepper2.setCurrentPosition(targetSteps[1]);
      stepper3.setCurrentPosition(targetSteps[2]);
      stepper4.setCurrentPosition(targetSteps[3]);

      Serial.println("ok");  //success, ready for next command

    } else if (recievedString[0] == 'B') {  //blink LED to make sure everything is working

      digitalWrite(13, HIGH);
      delay(100);
      digitalWrite(13, LOW);

      Serial.println("ok");

    } else {

      Serial.println("i didn't understand " + recievedString + ", sry");
    }
  }
}