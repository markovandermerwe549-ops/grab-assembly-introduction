"""Runs the code blocks inside phone.level and presses its buttons. Not the real game: a stand-in."""
import math, random, copy
import grab_pb2 as g
OPN = {v.number: v.name[2:].upper() for v in g.InstructionData.Type.DESCRIPTOR.values}
DT = 1/72
class Phone:
    def __init__(s, path='phone.level'):
        s.l = g.Level(); s.l.ParseFromString(open(path,'rb').read())
        s.n, s.par = {}, {}
        def walk(ns, p):
            for n in ns:
                i = len(s.n)+1; s.n[i] = n; s.par[i] = p
                if n.WhichOneof('content') == 'levelNodeGroup': walk(n.levelNodeGroup.childNodes, i)
        walk(s.l.levelNodes, 0)
        s.d = {i: getattr(n, n.WhichOneof('content')) for i, n in s.n.items()}
        s.text = {i: d.text for i, d in s.d.items() if hasattr(d,'text')}
        s.sel, s.active, s.force, s.plays, s.hand = {}, {}, {}, [], None
        s.t = 0; s.worst = 0; s.blocks = []
        for i, d in s.d.items():
            if s.n[i].WhichOneof('content') != 'levelNodeGASM': continue
            regs = {}
            for c in d.connections:
                assert c.objectID in s.n
                for p in c.properties:
                    kind = p.WhichOneof('content')
                    want = {'triggerActive':'levelNodeTrigger','sign':'levelNodeSign','position':'levelNodeGroup','color':'levelNodeStatic'}[kind]
                    assert s.n[c.objectID].WhichOneof('content') == want
                    for k, q in enumerate(p.components):
                        for ty, ix in ((0,q.inputRegisterIndex),(1,q.outputRegisterIndex),(7,q.inoutRegisterIndex)):
                            if ix >= 0: assert (ty,ix) not in regs; regs[ty,ix] = (c.objectID, kind, k)
            lab = {x.operands[0].index: k for k, x in enumerate(d.program.instructions) if OPN[x.type]=='LABEL'}
            s.blocks.append(dict(p=d.program.instructions, regs=regs, lab=lab, R=[0.0]*8, pc=0, sleep=0.0, halt=False))
    def pos(s, i):
        x=[0,0,0]
        while i: p=s.d[i].position; x=[x[0]+p.x,x[1]+p.y,x[2]+p.z]; i=s.par[i]
        return x
    def enter(s, i):
        for t in s.d[i].triggerTargets:
            if t.WhichOneof('content')=='triggerTargetSound':
                assert s.n[t.triggerTargetSound.objectID].WhichOneof('content')=='levelNodeSound'; s.plays.append(t.triggerTargetSound.objectID)
    def get(s, b, o):
        if o.type==4: return o.value
        if o.type==2: return b['R'][o.index]
        if o.type==3: assert o.index==4; return DT
        i,k,c = b['regs'][o.type,o.index]
        if k=='triggerActive': return float(s.active.get(i,0)) if c==0 else s.force.get(i,0)
        if k=='position': return getattr(s.d[i].position,'xyz'[c])
        raise AssertionError('read of '+k)
    def put(s, b, o, v):
        assert math.isfinite(v)
        if o.type==2: b['R'][o.index]=v; return
        assert o.type in (1,7), 'write to read-only'
        i,k,c = b['regs'][o.type,o.index]
        if k=='position': setattr(s.d[i].position,'xyz'[c],v)
        elif k=='triggerActive':
            assert c==2
            if v and not s.force.get(i,0): s.enter(i)
            s.force[i]=v
        elif k=='color':
            if c<3: setattr(s.d[i].color1,'rgb'[c],v/255)
        else:
            num = lambda x: f'{x:.4f}'.rstrip('0').rstrip('.')
            if c==0: s.text[i]=(s.text[i]+(num(v) if s.sel.get(i,0) else chr(int(v))))[:150]
            elif c==1: s.sel[i]=v
            elif c==2: s.text[i]='' if v==1 else s.text[i][:-1]
            else: s.text[i]=num(v)
    def frame(s):
        for i,d in s.d.items():
            if s.n[i].WhichOneof('content')=='levelNodeTrigger' and d.triggerSources:
                p=s.pos(i); on = s.hand is not None and all(abs(s.hand[k]-p[k])<=getattr(d.scale,'xyz'[k])/2 for k in range(3))
                if on and not s.active.get(i): s.enter(i)
                s.active[i]=on
        for b in s.blocks:
            if b['sleep']>0: b['sleep']-=DT
            if b['sleep']>0 or b['halt']: continue
            for step in range(500):
                x=b['p'][b['pc']]; b['pc']+=1; op=OPN[x.type]; a=x.operands; G=lambda k: s.get(b,a[k])
                if op=='LABEL': continue
                if op=='GOTO': b['pc']=b['lab'][a[0].index]; continue
                if op=='IF':
                    if G(0): b['pc']=b['lab'][a[1].index]
                    continue
                if op=='SLEEP': b['sleep']=G(0)/1000; break
                if op=='DIV': assert G(2)!=0
                r={'SET':lambda:G(1),'ADD':lambda:G(1)+G(2),'SUB':lambda:G(1)-G(2),'MUL':lambda:G(1)*G(2),'DIV':lambda:G(1)/G(2),
                   'MOD':lambda:math.fmod(G(1),G(2)),'FLOOR':lambda:math.floor(G(1)),'EQUAL':lambda:float(G(1)==G(2)),'LESS':lambda:float(G(1)<G(2)),
                   'GREATER':lambda:float(G(1)>G(2)),'NOT':lambda:float(not G(1)),'RAND':lambda:random.randrange(int(G(1)))}[op]()
                s.put(b,a[0],r)
            else: raise AssertionError('no SLEEP within 500 instructions')
            s.worst=max(s.worst,step+1)
        s.t+=DT
    def wait(s, sec):
        for _ in range(round(sec/DT)): s.frame()
    def find(s, label):
        """Touch point of the visible key carrying this text."""
        for i,t in s.text.items():
            p=s.pos(i)
            if t==label and p[1]>0 and abs(p[2]-.068)<1e-4: return (p[0],p[1],.10)
        raise AssertionError('no visible key '+label)
    def tap(s, *labels):
        for l in labels:
            s.hand=s.find(l) if isinstance(l,str) else l; s.wait(.12); s.hand=None; s.wait(.12)
    def shown(s): return [t for i,t in s.text.items() if 0<s.pos(i)[1]<4]
    def snapshot(s, path):
        l=g.Level(); l.CopyFrom(s.l); ids=[0]
        def w(ns):
            for n in ns:
                ids[0]+=1
                if ids[0] in s.text: n.levelNodeSign.text=s.text[ids[0]]
                if n.WhichOneof('content')=='levelNodeGroup': w(n.levelNodeGroup.childNodes)
        w(l.levelNodes); open(path,'wb').write(l.SerializeToString())

ICON=dict(phone='CALL',calc='+ -',chat='ABC',music='DO RE',watch='0:00',game='PLAY',dice='1-6',settings='SET')
def app(n):
    p=Phone(); p.wait(.1); p.tap(ICON[n]); p.wait(.1); return p

def test_every_app_opens_and_home_returns():
    p=Phone(); p.wait(.1)
    for n,t in zip(ICON,['Phone','Calculator','Messages','Music','Stopwatch','Tap Game','Dice','Settings']):
        p.tap(ICON[n]); assert 'My Phone' not in p.shown() and t in p.shown()
        p.tap('HOME'); assert 'My Phone' in p.shown()
def test_opening_app_does_not_press_its_keys():
    p=Phone(); p.wait(.1); p.hand=p.find('ABC'); p.wait(2); assert 'My Phone' in p.shown()
    p.hand=None; p.wait(.2); assert 'Type a message' in p.shown()
def test_calls():
    for n,who in (('911','911:'),('555','Pizza Shop'),('246','Mum'),('7777','You found'),('12','This number'),('*911','This number')):
        p=app('phone'); p.tap(*n,'CALL'); assert n in p.shown() and 'Calling...' in p.shown()
        p.wait(3); assert any(t.startswith(who) for t in p.shown()),(n,p.shown())
        p.tap('END / DEL'); assert 'Call ended' in p.shown()
        p.tap('4'); assert '4' in p.shown() and 'Call ended' not in p.shown()
def test_dial_delete_and_limits():
    p=app('phone'); p.tap('CALL'); assert 'Calling...' not in p.shown()
    p.tap(*'9112','END / DEL','CALL'); p.wait(3); assert any(t.startswith('911:') for t in p.shown())
    p=app('phone'); p.tap(*'123456789'); assert '1234567' in p.shown()
    p=app('phone'); p.tap(*'555','CALL','HOME'); p.wait(3); assert not any('Pizza Shop' in t for t in p.shown())
    p.tap('CALL'); p.wait(.1); assert any('Pizza Shop' in t for t in p.shown())   # call carries on
def test_calculator():
    for keys,out in (('12+30=','42'),('7x8=','56'),('9-15=','-6'),('10/4=','2.5'),('2+3x4=','20'),('5/0=','ERR'),
                     ('5/0=6+1=','7'),('8=+2=','10'),('5+x3=','15'),('9C4+4=','8'),('2+2=5+1=','6'),('1234567','123456')):
        p=app('calc'); p.tap(*keys); i=[c.objectID for b in p.d.values() if hasattr(b,'connections') for c in b.connections if c.name=='D'][0]
        assert p.text[i]==out,(keys,p.text[i])
def test_messages():
    p=app('chat'); p.tap(*'HEY','_',*'YOU','<','SEND'); assert 'HEY YO' in p.shown() and 'Bot is typing...' in p.shown()
    p.wait(2); assert 'Bot: Hi there! How are you?' in p.shown()
    p.tap('Z'); assert 'Z' in p.shown() and not any('Bot' in t for t in p.shown())
    p.tap('SEND'); p.wait(2); assert any(t.startswith('Bot: ') for t in p.shown())
def test_music():
    p=app('music'); p.plays.clear(); p.tap(*'CDE'); assert len(p.plays)==3 and len(set(p.plays))==3
    p.tap('SONG'); p.plays.clear(); p.wait(7); assert len(p.plays) in (13,14)
def test_stopwatch():
    p=app('watch'); p.tap('START / STOP'); p.wait(65); p.tap('START / STOP'); t=[x for x in p.shown() if x.startswith('1:05.')]; assert t,p.shown()
    p.wait(2); assert t[0] in p.shown(); p.tap('RESET'); assert '0:00.0' in p.shown()
def test_game():
    p=app('game'); p.tap('START'); m=[c.objectID for b in p.d.values() if hasattr(b,'connections') for c in b.connections if c.name=='Mk'][0]
    seen=set()
    for k in range(20):
        x=p.pos(m); assert abs(x[2])<1e-3; seen.add((round(x[0],2),round(x[1],2))); p.tap((x[0],x[1],.10))
    assert '20' in p.shown() and len(seen)>4
    p.tap('HOME'); assert p.pos(m)[2]<-100; p.wait(30); p.tap('PLAY'); assert abs(p.pos(m)[2])<1e-3   # paused
    p.wait(21); assert p.pos(m)[2]<-100 and '20' in p.shown()
def test_dice():
    r=set()
    p=app('dice')
    for _ in range(40):
        p.tap('ROLL'); p.wait(1); r|={t for t in p.shown() if t in '123456' and len(t)==1}
    assert r==set('123456')
def test_settings_and_clock():
    p=app('settings'); c0=[d.color1.r for d in p.d.values() if hasattr(d,'color1')]; p.tap((0,2.1,.1)); assert c0!=[d.color1.r for d in p.d.values() if hasattr(d,'color1')]
    p.wait(61); assert '1:01' in p.shown()
if __name__=='__main__':
    random.seed(1)
    for n,f in list(globals().items()):
        if n.startswith('test_'): f(); print('ok',n)
    p=Phone(); p.wait(1); print('most instructions in a frame:',p.worst)
