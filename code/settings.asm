SET W.Col.Sel 0
LABEL loop
SLEEP 0
IF K1.Trg.Active p1
IF K2.Trg.Active p2
IF K3.Trg.Active p3
IF K4.Trg.Active p4
IF K5.Trg.Active p5
IF K6.Trg.Active p6
GOTO loop
LABEL p1
SET W.Col.R 8
SET W.Col.G 15
SET W.Col.B 41
GOTO loop
LABEL p2
SET W.Col.R 110
SET W.Col.G 10
SET W.Col.B 20
GOTO loop
LABEL p3
SET W.Col.R 8
SET W.Col.G 80
SET W.Col.B 30
GOTO loop
LABEL p4
SET W.Col.R 80
SET W.Col.G 15
SET W.Col.B 120
GOTO loop
LABEL p5
SET W.Col.R 120
SET W.Col.G 60
SET W.Col.B 5
GOTO loop
LABEL p6
SET W.Col.R 20
SET W.Col.G 20
SET W.Col.B 24
GOTO loop
