"""Builds phone.level: a working touch-screen phone for GRAB."""
import re, sys
import grab_pb2 as g

HID = -60          # hidden screens are parked this far down
CUBE, CYL = 1000, 1002
IDX = {'inp': 0, 'out': 1, 'io': 2}
PROPS = {  # property -> (proto field, [(register suffix, kind)])
 'pos': ('position', [('Pos.X','io'),('Pos.Y','io'),('Pos.Z','io')]),
 'trg': ('triggerActive', [('Trg.Active','inp'),('Trg.PlayerId','inp'),('Trg.Force','io')]),
 'col': ('color', [('Col.R','io'),('Col.G','io'),('Col.B','io'),('Col.Sel','io')]),
 'sign': ('sign', [('Sign.Write','out'),('Sign.Sel','out'),('Sign.Control','out'),('Sign.Number','out')]),
}
SPECIAL = ['ProgramCounter','Halt','HaltFrame','SleepTimer','DeltaTime']
OPS = {v.name[2:].upper(): v.number for v in g.InstructionData.Type.DESCRIPTOR.values}
NARGS = dict(SET=2,ADD=3,SUB=3,MUL=3,DIV=3,MOD=3,EQUAL=3,LESS=3,GREATER=3,AND=3,OR=3,NOT=2,
             FLOOR=2,LABEL=1,GOTO=1,IF=2,SLEEP=1,END=0,RAND=2)

level = g.Level(formatVersion=20, title='Working Phone', creators='',
  description='A touch-screen phone with 8 working apps.', maxCheckpointCount=10,
  showReplays=True)
a = level.ambienceSettings
def rgba(m, c, alpha=1): m.r, m.g, m.b, m.a = *c, alpha
DAY = dict(z=(.28,.476,.73), h=(.916,.957,.957), alt=45)
NIGHT = dict(z=(.005,.008,.04), h=(.03,.04,.12), alt=8)
rgba(a.skyZenithColor, DAY['z']); rgba(a.skyHorizonColor, DAY['h'])
a.sunAltitude, a.sunAzimuth, a.sunSize = 45, 315, 1

def v(m, p): m.x, m.y, m.z = p
def add(parent): return (level.levelNodes if parent is None else parent.levelNodeGroup.childNodes).add()

def block(p, s, c, parent=None, neon=False, shape=CUBE, passable=False, rot=None):
    n = add(parent); b = n.levelNodeStatic
    b.shape, b.material = shape, 8
    v(b.position, p); v(b.scale, s); rgba(b.color1, c); rgba(b.color2, (0,0,0))
    b.rotation.w = 1; b.isNeon = neon; b.isPassable = passable
    if rot: b.rotation.x, b.rotation.w = rot
    return n
def sign(text, p, scale, c=(1,1,1), parent=None, bold=True):
    n = add(parent); s = n.levelNodeSign
    v(s.position, p); s.rotation.w = 1; s.scale = scale; s.text = text
    rgba(s.color, c); s.hideModel = True; s.weight = 3 if bold else 0; s.isNeon = True
    return n
def group(y=0):
    n = add(None); q = n.levelNodeGroup
    v(q.position, (0,y,0)); v(q.scale, (1,1,1)); q.rotation.w = 1
    return n
links = []   # (field holder, node), object IDs are filled in once the tree is complete
def trigger(p, s, parent=None, sound=None, hand=True):
    n = add(parent); t = n.levelNodeTrigger
    t.shape = CUBE; v(t.position, p); v(t.scale, s); t.rotation.w = 1
    if hand: t.triggerSources.add().triggerSourceBasic.type = 0
    if sound is not None: play(n, sound)
    return n
def play(trg, snd):
    q = trg.levelNodeTrigger.triggerTargets.add().triggerTargetSound
    q.mode = 3; links.append((q, snd))
def sound(freq, sustain, release, wave=2, vol=0.0, vib=(0,0), rep=0):
    n = add(None); s = n.levelNodeSound
    v(s.position, (0,1.7,.1)); s.rotation.w = 1; s.name = 'sound'; s.volume = vol; s.maxRangeFactor = 100
    q = s.parameters
    q.waveType, q.envelopeSustain, q.envelopeRelease = wave, sustain, release
    q.frequencyBase, q.frequencyLimit, q.pitchJumpMod, q.dutyCycle, q.lowPassFilterFrequency = freq, 35, 1, .5, 25000
    q.vibratoStrength, q.vibratoSpeed, q.repeatSpeed = *vib, rep
    return n
def fx(snd):   # invisible trigger that only code can fire
    return trigger((0,-20,0), (.1,.1,.1), sound=snd, hand=False)

def key(label, x, y, w, h, c, page, tc=(1,1,1), scale=1.0, snd='click'):
    block((x,y,.04), (w,h,.04), c, page, neon=True)
    sign(label, (x,y,.068), scale, tc, page)
    return trigger((x,y,.10), (w*.72,h*.72,.10), page, SND[snd] if snd else None)

asm_out = {}
def code(name, src, conns):
    """conns: {'Name': (node, 'pos trg ...')}. Compiles src to a code block."""
    n = level.levelNodes.add(); q = n.levelNodeGASM
    v(q.position, (len(asm_out)*.5-2.5, -4, -2)); v(q.scale, (1,1,1)); q.rotation.w = 1
    q.startActive = True
    P = q.program
    for i in range(8): P.workingRegisters.add().name = f'R{i}'
    lines = [re.sub(r'\s+', ' ', x.split(';')[0]).strip() for x in src.split('\n')]
    lines = [x for x in lines if x]
    used = set(' '.join(lines).split())
    where = {}
    lists = {'inp': P.inputRegisters, 'out': P.outputRegisters, 'io': P.inoutRegisters}
    for cn, (node, props) in conns.items():
        c = q.connections.add(); c.name = cn; links.append((c, node))
        for pr in props.split():
            field, regs = PROPS[pr]
            d = c.properties.add(); links.append((d, node)); getattr(d, field).SetInParent()
            for suffix, kind in regs:
                comp = d.components.add(); i = [-1,-1,-1]; full = f'{cn}.{suffix}'
                if full in used:
                    i[IDX[kind]] = len(lists[kind]); lists[kind].add().name = full
                    where[full] = (kind, i[IDX[kind]])
                comp.inputRegisterIndex, comp.outputRegisterIndex, comp.inoutRegisterIndex = i
    labels = {x.split()[1]: i for i, x in enumerate(l for l in lines if l.startswith('LABEL '))}
    assert len(labels) == sum(l.startswith('LABEL ') for l in lines), name
    for l in labels: P.labels.add().name = l
    for l in lines:
        op, *args = l.split(); assert len(args) == NARGS[op], (name, l)
        ins = P.instructions.add(); ins.type = OPS[op]
        for k, x in enumerate(args):
            o = ins.operands.add()
            if op in ('LABEL','GOTO') or (op == 'IF' and k == 1): o.type, o.index = 5, labels[x]
            elif x in SPECIAL: o.type, o.index = 3, SPECIAL.index(x)
            elif x in where: o.type = {'inp':0,'out':1,'io':7}[where[x][0]]; o.index = where[x][1]
            elif re.fullmatch(r'R[0-7]', x): o.type, o.index = 2, int(x[1])
            else: o.type, o.value = 4, float(x)
    asm_out[name] = '\n'.join(lines)

rep = lambda n, f: '\n'.join(f(i) for i in range(1, n+1))
def scan(prefix, n):
    """Sets R0 to the touched key, once per touch, then runs label 'press'. R7 = held key."""
    return (rep(n, lambda i: f'IF {prefix}{i}.Trg.Active p{i}') + '\nSET R7 0\nGOTO loop\n' +
            rep(n, lambda i: f'LABEL p{i}\nSET R0 {i}\nGOTO press') +
            '\nLABEL press\nEQUAL R1 R0 R7\nSET R7 R0\nIF R1 loop\n')
def popups(prefix, n):
    """Shows popup number R5 (0 = none), but only while the app's own screen is up."""
    return 'ADD R0 Pg.Pos.Y 60\n' + rep(n, lambda i:
        f'EQUAL R1 R5 {i}\nMUL R1 R1 R0\nSUB {prefix}{i}.Pos.Y R1 60')
def fire(t): return f'SET {t}.Trg.Force 1\nSLEEP 20\nSET {t}.Trg.Force 0\n'

# ---------------------------------------------------------------- world
start = add(None).levelNodeStart
v(start.position, (0,0,1.9)); start.rotation.w = 1; start.radius = .6; start.name = 'start'
fin = add(None).levelNodeFinish; v(fin.position, (4,0,0)); fin.radius = .6
block((0,-.25,0), (12,.5,8), (.22,.24,.3))
GREY,DARK,WHITE = (.16,.17,.21),(.05,.05,.07),(1,1,1)
RED,GREEN,BLUE,ORANGE = (.75,.08,.08),(.05,.5,.15),(.08,.25,.75),(.85,.35,.03)
block((0,1.7,-.08), (1.96,2.8,.16), (.02,.02,.025))            # body
block((0,.16,-.08), (1.2,.32,.7), (.1,.1,.12))                 # stand
wall = block((0,1.7,.005), (1.8,2.64,.02), (.03,.06,.16), neon=True)
block((.99,2.2,-.08), (.04,.35,.07), (.3,.3,.33))              # side button
SND = dict(click=sound(1400,.01,.04), ring=sound(440,2.2,.1,vib=(.08,20)), talk=sound(300,.7,.2,1,-.4,(.35,7)),
           hang=sound(330,.25,.1), msg=sound(1100,.08,.25), win=sound(900,.05,.12,0,-.4))
NOTES = [262,294,330,349,392,440,494,523]
for i, f in enumerate(NOTES): SND[f'n{i+1}'] = sound(f,.2,.35)
Ring,Talk,Hang,Msg,Win = (fx(SND[s]) for s in ('ring','talk','hang','msg','win'))

clock = sign('0:00', (-.68,2.9,.03), .9)
sign('GRAB 5G', (.6,2.9,.03), .9)
block((0,.56,.04), (.6,.16,.04), (.5,.5,.55), neon=True)
sign('HOME', (0,.56,.068), .95, DARK)
homebtn = trigger((0,.56,.10), (.5,.12,.10), sound=SND['click'])

# ---------------------------------------------------------------- home screen
home = group(0); pages = []
sign('My Phone', (0,2.6,.03), 2.6, parent=home)
APPS = [('Phone',GREEN,'CALL'),('Calculator',ORANGE,'+ -'),('Messages',BLUE,'ABC'),('Music',(.7,.05,.35),'DO RE'),
        ('Stopwatch',(.1,.1,.12),'0:00'),('Tap Game',(.4,.08,.65),'PLAY'),('Dice',RED,'1-6'),('Settings',(.3,.32,.36),'SET')]
icons = []
for i, (nm, c, art) in enumerate(APPS):
    x, y = -.63 + (i%4)*.42, 1.95 - (i//4)*.6
    icons.append(key(art, x, y, .34, .34, c, home, scale=1.1))
    sign(nm, (x,y-.23,.03), .72, parent=home)
for nm, *_ in APPS:
    p = group(HID); pages.append(p); sign(nm, (0,2.68,.03), 1.5, parent=p)
P1,P2,P3,P4,P5,P6,P7,P8 = pages

code('os', f'''
LABEL loop
SLEEP 0
IF Home.Trg.Active home
{rep(8, lambda i: f'IF I{i}.Trg.Active o{i}')}
GOTO loop
{rep(8, lambda i: f'LABEL o{i}{chr(10)}SET R7 {i}{chr(10)}GOTO rel')}
LABEL rel          ; open the app when the finger lifts, so it can't press a key in the app
SLEEP 0
{rep(8, lambda i: f'IF I{i}.Trg.Active rel')}
SET PgH.Pos.Y {HID}
{rep(8, lambda i: f'EQUAL R0 R7 {i}{chr(10)}SUB R0 R0 1{chr(10)}MUL Pg{i}.Pos.Y R0 60')}
GOTO loop
LABEL home
SLEEP 0
IF Home.Trg.Active home
{rep(8, lambda i: f'SET Pg{i}.Pos.Y {HID}')}
SET PgH.Pos.Y 0
GOTO loop
''', {'Home':(homebtn,'trg'),'PgH':(home,'pos'), **{f'I{i+1}':(t,'trg') for i,t in enumerate(icons)},
      **{f'Pg{i+1}':(p,'pos') for i,p in enumerate(pages)}})

MMSS = lambda s, t: f'''
SET {s}.Sign.Control 1
DIV R0 {t} 60
FLOOR R0 R0
SET {s}.Sign.Sel 1
SET {s}.Sign.Write R0
SET {s}.Sign.Sel 0
SET {s}.Sign.Write 58
MOD R0 {t} 60
DIV R1 R0 10
FLOOR R1 R1
ADD R1 R1 48
SET {s}.Sign.Write R1
MOD R1 R0 10
FLOOR R1 R1
ADD R1 R1 48
SET {s}.Sign.Write R1
'''
code('clock', f'''
SET R4 0
SET R5 0
LABEL loop         ; time since you joined, in the status bar
SLEEP 0
ADD R4 R4 DeltaTime
FLOOR R3 R4
EQUAL R1 R3 R5
IF R1 loop
SET R5 R3
{MMSS('S','R3')}
GOTO loop
''', {'S':(clock,'sign')})

def screen(p, y=2.22, h=.5): block((0,y,.022), (1.66,h,.015), DARK, p, neon=True)
def popup(text, y, scale, c):
    q = group(HID); sign(text, (0,y,.045), scale, c, q, bold=False); return q
COLS4 = [-.63,-.21,.21,.63]; ROWS = [1.72,1.45,1.18,.91]

# ---------------------------------------------------------------- 1 phone
screen(P1, 2.25, .62)
num = sign('Dial a number', (0,2.42,.045), 1.7, parent=P1)
K = [key(l, [-.42,0,.42][i%3], ROWS[i//3]+.09, .38, .22, GREY, P1, scale=1.7) for i, l in enumerate('123456789*0#')]
K.append(key('CALL', -.32, .77, .58, .17, GREEN, P1, scale=1.2))
K.append(key('END / DEL', .32, .77, .58, .17, RED, P1, scale=1.2))
CALLS = ['This number is not in service.', '911: Help is on the way! Stay on the line.', 'Pizza Shop: One large pizza coming up!',
         'Mum: Hi! Dinner is ready, come home!', 'You found the secret number!', 'Calling...', 'Call ended']
CONTACTS = {2:911, 3:555, 4:246, 5:7777}
rp = [popup(t, 2.1, 1.5, (.3,1,.4)) for t in CALLS]
code('phone', f'''
SET R3 0           ; R2 number, R3 digits typed, R5 message shown, R6 ring timer
SET R5 0
SET Num.Sign.Sel 0
LABEL loop
{popups('M',7)}
SLEEP 0
EQUAL R1 R5 6
NOT R1 R1
IF R1 keys
SUB R6 R6 DeltaTime
GREATER R1 R6 0
IF R1 keys
SET R5 1           ; answered: pick who it is
{chr(10).join(f'EQUAL R1 R2 {n}{chr(10)}MUL R1 R1 {k-1}{chr(10)}ADD R5 R5 R1' for k,n in CONTACTS.items())}
SET R3 0
{fire('Talk')}
GOTO loop
LABEL keys
{scan('K',14)}
EQUAL R1 R0 14
IF R1 red
EQUAL R1 R5 6
IF R1 loop
EQUAL R1 R0 13
IF R1 call
GREATER R1 R3 6
IF R1 loop
SET R5 0
IF R3 more
SET Num.Sign.Control 1
SET R2 0
LABEL more
ADD R3 R3 1
SET R4 R0
ADD R1 R0 48
LESS R6 R0 10
IF R6 write
SET R4 0
SET R1 48
EQUAL R6 R0 11
IF R6 write
SET R2 -1          ; * and # can never match a contact
SET R1 42
EQUAL R6 R0 10
IF R6 write
SET R1 35
LABEL write
SET Num.Sign.Write R1
MUL R2 R2 10
ADD R2 R2 R4
GOTO loop
LABEL call
NOT R1 R3
IF R1 loop
SET R5 6
SET R6 2.5
{fire('Ring')}
GOTO loop
LABEL red
NOT R1 R5
IF R1 del
EQUAL R1 R5 7
IF R1 loop
SET R5 7           ; hang up
SET R3 0
{fire('Hang')}
GOTO loop
LABEL del
NOT R1 R3
IF R1 loop
LESS R1 R2 0
IF R1 wipe
SET Num.Sign.Control 2
SUB R3 R3 1
DIV R2 R2 10
FLOOR R2 R2
GOTO loop
LABEL wipe
SET Num.Sign.Control 1
SET R3 0
GOTO loop
''', {'Pg':(P1,'pos'),'Num':(num,'sign'),'Ring':(Ring,'trg'),'Talk':(Talk,'trg'),'Hang':(Hang,'trg'),
      **{f'K{i+1}':(t,'trg') for i,t in enumerate(K)}, **{f'M{i+1}':(q,'pos') for i,q in enumerate(rp)}})

# ---------------------------------------------------------------- 2 calculator
screen(P2); disp = sign('0', (0,2.22,.045), 3, parent=P2)
grid = ['789/','456x','123-','C0=+']; order = '0123456789+-x/=C'; kk = {}
for r, row in enumerate(grid):
    for c, ch in enumerate(row):
        kk[ch] = key(ch, COLS4[c], ROWS[r], .38, .23, GREY if ch.isdigit() else RED if ch=='C' else ORANGE, P2, scale=1.8)
code('calculator', f'''
LABEL reset        ; R2 typed number, R3 total, R4 operator, R5 = next digit starts a new number
SET R2 0
SET R3 0
SET R4 0
SET R5 1
LABEL loop
SLEEP 0
{scan('K',16)}
LESS R1 R0 11
IF R1 digit
EQUAL R1 R0 16
IF R1 clear
IF R5 setop
EQUAL R1 R4 11
IF R1 add
EQUAL R1 R4 12
IF R1 sub
EQUAL R1 R4 13
IF R1 mul
EQUAL R1 R4 14
IF R1 div
SET R3 R2
GOTO show
LABEL add
ADD R3 R3 R2
GOTO show
LABEL sub
SUB R3 R3 R2
GOTO show
LABEL mul
MUL R3 R3 R2
GOTO show
LABEL div
NOT R1 R2
IF R1 error
DIV R3 R3 R2
LABEL show
SET D.Sign.Number R3
LABEL setop
SET R4 R0
SET R5 1
GOTO loop
LABEL digit
NOT R1 R5
IF R1 append
SET R2 0
SET R5 0
LABEL append
GREATER R1 R2 99999
IF R1 loop
MUL R2 R2 10
ADD R2 R2 R0
SUB R2 R2 1
SET D.Sign.Number R2
GOTO loop
LABEL clear
SET D.Sign.Number 0
GOTO reset
LABEL error
SET D.Sign.Control 1
SET D.Sign.Sel 0
SET D.Sign.Write 69
SET D.Sign.Write 82
SET D.Sign.Write 82
GOTO reset
''', {'D':(disp,'sign'), **{f'K{i+1}':(kk[ch],'trg') for i,ch in enumerate(order)}})

# ---------------------------------------------------------------- 3 messages
screen(P3, 2.2, .72)
typed = sign('Type a message', (0,2.38,.045), 1.5, parent=P3)
K = [key(chr(65+i) if i < 26 else ['_','<'][i-26], -.735+(i%7)*.245, 1.72-(i//7)*.235, .215, .205,
         GREY if i < 26 else (.35,.36,.4), P3, scale=1.5) for i in range(28)]
K.append(key('SEND', 0, .775, 1.0, .17, BLUE, P3, scale=1.2))
CHAT = ['Bot: Hi there! How are you?','Bot: Haha, no way!','Bot: Tell me more.','Bot: Want to play GRAB later?',
        'Bot: I am a phone. I know things.','Bot: OK, sounds good!','Bot is typing...']
rp = [popup(t, 2.05, 1.4, (.4,.8,1)) for t in CHAT]
code('messages', f'''
SET R3 0           ; R2 first letter, R3 length, R5 reply shown, R6 typing timer
SET R5 0
SET T.Sign.Sel 0
LABEL loop
{popups('M',7)}
SLEEP 0
EQUAL R1 R5 7
NOT R1 R1
IF R1 keys
SUB R6 R6 DeltaTime
GREATER R1 R6 0
IF R1 keys
RAND R5 5
ADD R5 R5 2
EQUAL R1 R2 8      ; starts with H (hi, hello, hey): say hi back
NOT R1 R1
IF R1 ping
SET R5 1
LABEL ping
{fire('Msg')}
GOTO loop
LABEL keys
{scan('K',29)}
EQUAL R1 R5 7
IF R1 loop
EQUAL R1 R0 29
IF R1 send
EQUAL R1 R0 28
IF R1 del
GREATER R1 R3 39
IF R1 loop
IF R3 more
SET T.Sign.Control 1
SET R5 0
SET R2 R0
LABEL more
ADD R3 R3 1
ADD R1 R0 64
LESS R4 R0 27
IF R4 write
SET R1 32
LABEL write
SET T.Sign.Write R1
GOTO loop
LABEL del
NOT R1 R3
IF R1 loop
SET T.Sign.Control 2
SUB R3 R3 1
GOTO loop
LABEL send
NOT R1 R3
IF R1 loop
SET R3 0
SET R5 7
SET R6 1.5
GOTO loop
''', {'Pg':(P3,'pos'),'T':(typed,'sign'),'Msg':(Msg,'trg'),
      **{f'K{i+1}':(t,'trg') for i,t in enumerate(K)}, **{f'M{i+1}':(q,'pos') for i,q in enumerate(rp)}})

# ---------------------------------------------------------------- 4 music
sign('Tap the pads, or press SONG', (0,2.4,.03), 1.5, parent=P4, bold=False)
HUE = [(.8,.1,.1),(.85,.4,.05),(.75,.65,.05),(.1,.6,.15),(.05,.55,.6),(.1,.25,.85),(.45,.1,.8),(.8,.1,.55)]
pads = [key('CDEFGABC'[i], COLS4[i%4], [1.95,1.5][i//4], .39, .4, HUE[i], P4, scale=2, snd=f'n{i+1}') for i in range(8)]
song = key('SONG', 0, 1.0, 1.0, .28, GREY, P4, scale=1.8)
TUNE = [1,1,5,5,6,6,5,0,4,4,3,3,2,2,1]
code('music', 'LABEL loop\nSLEEP 0\nNOT R0 Song.Trg.Active\nIF R0 loop\n' +
     '\n'.join(f'SET P{n}.Trg.Force 1\nSLEEP 40\nSET P{n}.Trg.Force 0\nSLEEP 330' if n else 'SLEEP 370' for n in TUNE) + '\nGOTO loop',
     {'Song':(song,'trg'), **{f'P{i+1}':(t,'trg') for i,t in enumerate(pads) if i < 6}})

# ---------------------------------------------------------------- 5 stopwatch
screen(P5, 2.1, .7); sw = sign('0:00.0', (0,2.1,.045), 4, parent=P5)
go = key('START / STOP', 0, 1.45, 1.3, .32, GREEN, P5, scale=1.7)
rs = key('RESET', 0, 1.02, 1.3, .32, RED, P5, scale=1.7)
code('stopwatch', f'''
SET R2 0           ; R2 running, R3 tenths, R4 time, R5 last tenths shown, R7 button held
SET R4 0
SET R5 0
LABEL loop
SLEEP 0
IF Rs.Trg.Active reset
IF Go.Trg.Active press
SET R7 0
GOTO tick
LABEL press
IF R7 tick
SET R7 1
NOT R2 R2
GOTO tick
LABEL reset
SET R2 0
SET R4 0
LABEL tick
MUL R1 R2 DeltaTime
ADD R4 R4 R1
MUL R3 R4 10
FLOOR R3 R3
EQUAL R1 R3 R5
IF R1 loop
SET R5 R3
{MMSS('S','R4')}
SET S.Sign.Write 46
MOD R1 R3 10
ADD R1 R1 48
SET S.Sign.Write R1
GOTO loop
''', {'S':(sw,'sign'),'Go':(go,'trg'),'Rs':(rs,'trg')})

# ---------------------------------------------------------------- 6 tap game
sign('Score', (-.5,2.45,.03), 1.2, parent=P6); score = sign('0', (-.5,2.25,.03), 2.4, parent=P6)
sign('Time', (.5,2.45,.03), 1.2, parent=P6); left = sign('20', (.5,2.25,.03), 2.4, parent=P6)
TX, TY = [-.5,0,.5], [1.2,1.54,1.88]
tiles = []
for i in range(9):
    block((TX[i%3],TY[i//3],.04), (.44,.29,.04), GREY, P6, neon=True)
    tiles.append(trigger((TX[i%3],TY[i//3],.10), (.32,.21,.10), P6))
st = key('START', 0, .86, 1.0, .24, GREEN, P6, scale=1.6)
mark = group(HID); block((0,0,.062), (.4,.25,.02), (.1,1,.2), mark, neon=True, passable=True)
code('game', f'''
SET R5 0           ; R2 lit tile, R3 score, R4 time left, R5 playing, R6 second shown
SET R2 5
LABEL loop
ADD R1 Pg.Pos.Y 60 ; light is parked far away unless playing with the app open
MUL R1 R1 R5
DIV R1 R1 60
SUB R1 R1 1
MUL Mk.Pos.Z R1 200
SLEEP 0
IF R5 play
NOT R1 St.Trg.Active
IF R1 loop
SET R5 1
SET R3 0
SET R4 20
SET R6 -1
SET Sc.Sign.Number 0
GOTO pick
LABEL play
LESS R1 Pg.Pos.Y -1
IF R1 loop         ; paused while the app is closed
SUB R4 R4 DeltaTime
LESS R1 R4 0
IF R1 over
FLOOR R1 R4
EQUAL R0 R1 R6
IF R0 tap
SET R6 R1
ADD R1 R1 1
SET Tm.Sign.Number R1
LABEL tap
{rep(9, lambda i: f'IF T{i}.Trg.Active p{i}')}
GOTO loop
{rep(9, lambda i: f'LABEL p{i}{chr(10)}SET R0 {i}{chr(10)}GOTO hit')}
LABEL hit
EQUAL R1 R0 R2
NOT R1 R1
IF R1 loop
ADD R3 R3 1
SET Sc.Sign.Number R3
{fire('Win')}
LABEL pick         ; always a different tile
RAND R1 8
ADD R2 R2 R1
MOD R2 R2 9
MOD R1 R2 3
MUL R1 R1 0.5
SUB Mk.Pos.X R1 0.5
DIV R1 R2 3
FLOOR R1 R1
MUL R1 R1 0.34
ADD Mk.Pos.Y R1 1.2
ADD R2 R2 1
GOTO loop
LABEL over
SET R5 0
SET Tm.Sign.Number 0
GOTO loop
''', {'Pg':(P6,'pos'),'Mk':(mark,'pos'),'Sc':(score,'sign'),'Tm':(left,'sign'),'St':(st,'trg'),'Win':(Win,'trg'),
      **{f'T{i+1}':(t,'trg') for i,t in enumerate(tiles)}})

# ---------------------------------------------------------------- 7 dice
block((0,1.95,.03), (.75,.75,.03), WHITE, P7, neon=True)
die = sign('6', (0,1.95,.05), 7, RED, P7)
roll = key('ROLL', 0, 1.2, 1.2, .4, RED, P7, scale=2.2)
code('dice', '''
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
''', {'D':(die,'sign'),'Roll':(roll,'trg')})

# ---------------------------------------------------------------- 8 settings
sign('Wallpaper', (0,2.42,.03), 1.6, parent=P8)
WP = [(8,15,41),(110,10,20),(8,80,30),(80,15,120),(120,60,5),(20,20,24)]
sw_ = [key('', [-.52,0,.52][i%3], [2.1,1.75][i//3], .46, .28, tuple(min(1,q/255*1.6+.04) for q in c), P8) for i,c in enumerate(WP)]
sign('World', (0,1.42,.03), 1.6, parent=P8)
for nm, x, c, A in (('DAY',-.4,(.2,.5,.85),DAY),('NIGHT',.4,(.04,.04,.14),NIGHT)):
    t = key(nm, x, 1.12, .7, .32, c, P8, scale=1.8).levelNodeTrigger.triggerTargets.add().triggerTargetAmbience
    rgba(t.skyColor0, A['z']); rgba(t.skyColor1, A['h'])
    t.sunAltitude, t.sunAzimuth, t.sunSize, t.changeDuration = A['alt'], 315, 1, 1
code('settings', 'SET W.Col.Sel 0\nLABEL loop\nSLEEP 0\n' + rep(6, lambda i: f'IF K{i}.Trg.Active p{i}') + '\nGOTO loop\n' +
     rep(6, lambda i: 'LABEL p%d\nSET W.Col.R %d\nSET W.Col.G %d\nSET W.Col.B %d\nGOTO loop' % (i,*WP[i-1])),
     {'W':(wall,'col'), **{f'K{i+1}':(t,'trg') for i,t in enumerate(sw_)}})

# ---------------------------------------------------------------- contacts board
block((-1.75,1.6,-.1), (1.2,1.5,.08), (.9,.88,.8))
block((-1.75,.43,-.1), (.12,.86,.08), (.1,.1,.12))
sign('CONTACTS\n911 Emergency\n555 Pizza\n246 Mum\n???? Secret', (-1.75,1.6,-.05), 1.6, DARK)

# object IDs: 1-based, depth first
ids = {}; c = 0
def walk(ns):
    global c
    for n in ns:
        c += 1; ids[id(n)] = c
        if n.WhichOneof('content') == 'levelNodeGroup': walk(n.levelNodeGroup.childNodes)
keep = list(level.levelNodes)      # hold wrappers so id() stays valid
walk(level.levelNodes)
for m, node in links: m.objectID = ids[id(node)]
COST = {'levelNodeStart':0,'levelNodeFinish':0,'levelNodeSign':5,'levelNodeCrumbling':3}
def cost(ns): return sum(COST.get(n.WhichOneof('content'),2) + (cost(n.levelNodeGroup.childNodes) if n.WhichOneof('content')=='levelNodeGroup' else 0) for n in ns)
level.complexity = cost(level.levelNodes)

if __name__ == '__main__':
    import pathlib
    pathlib.Path('phone.level').write_bytes(level.SerializeToString())
    pathlib.Path('code').mkdir(exist_ok=True)
    for n, s in asm_out.items(): pathlib.Path(f'code/{n}.asm').write_text(s + '\n')
    print('objects', c, 'complexity', level.complexity, {n: s.count('\n')+1 for n, s in asm_out.items()})
