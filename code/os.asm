LABEL loop
SLEEP 0
IF Home.Trg.Active home
IF I1.Trg.Active o1
IF I2.Trg.Active o2
IF I3.Trg.Active o3
IF I4.Trg.Active o4
IF I5.Trg.Active o5
IF I6.Trg.Active o6
IF I7.Trg.Active o7
IF I8.Trg.Active o8
GOTO loop
LABEL o1
SET R7 1
GOTO rel
LABEL o2
SET R7 2
GOTO rel
LABEL o3
SET R7 3
GOTO rel
LABEL o4
SET R7 4
GOTO rel
LABEL o5
SET R7 5
GOTO rel
LABEL o6
SET R7 6
GOTO rel
LABEL o7
SET R7 7
GOTO rel
LABEL o8
SET R7 8
GOTO rel
LABEL rel
SLEEP 0
IF I1.Trg.Active rel
IF I2.Trg.Active rel
IF I3.Trg.Active rel
IF I4.Trg.Active rel
IF I5.Trg.Active rel
IF I6.Trg.Active rel
IF I7.Trg.Active rel
IF I8.Trg.Active rel
SET PgH.Pos.Y -60
EQUAL R0 R7 1
SUB R0 R0 1
MUL Pg1.Pos.Y R0 60
EQUAL R0 R7 2
SUB R0 R0 1
MUL Pg2.Pos.Y R0 60
EQUAL R0 R7 3
SUB R0 R0 1
MUL Pg3.Pos.Y R0 60
EQUAL R0 R7 4
SUB R0 R0 1
MUL Pg4.Pos.Y R0 60
EQUAL R0 R7 5
SUB R0 R0 1
MUL Pg5.Pos.Y R0 60
EQUAL R0 R7 6
SUB R0 R0 1
MUL Pg6.Pos.Y R0 60
EQUAL R0 R7 7
SUB R0 R0 1
MUL Pg7.Pos.Y R0 60
EQUAL R0 R7 8
SUB R0 R0 1
MUL Pg8.Pos.Y R0 60
GOTO loop
LABEL home
SLEEP 0
IF Home.Trg.Active home
SET Pg1.Pos.Y -60
SET Pg2.Pos.Y -60
SET Pg3.Pos.Y -60
SET Pg4.Pos.Y -60
SET Pg5.Pos.Y -60
SET Pg6.Pos.Y -60
SET Pg7.Pos.Y -60
SET Pg8.Pos.Y -60
SET PgH.Pos.Y 0
GOTO loop
