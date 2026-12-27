LABEL loop
SLEEP 0
NOT R0 Roll.Trg.Active
IF R0 loop
SET R1 10
LABEL spin
RAND R0 6
ADD R0 R0 1
SET D.Sign.Number R0
SLEEP 70
SUB R1 R1 1
IF R1 spin
LABEL lift
SLEEP 0
IF Roll.Trg.Active lift
GOTO loop
