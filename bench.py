"""Controlled fixtures only. Never execute user-supplied code."""
from payment import purchase
import json,sys,difflib
from pathlib import Path
# Decimal oracle: round final price to nearest cent, ties up
from decimal import Decimal, ROUND_HALF_UP
expr=['n*(100-p)//100','n-n*p//100','n-p','(n*(100-p)+50)//100']
cases=[(101,50),(1234,17),(99,3),(450,0),(15,100),(345,13)]
def code(k):return 'def checkout(n,p):\n    return '+expr[k]+'\n'
def test(k):
    ns={}
    exec(code(k),ns)
    return [ns['checkout'](n,p)-int((Decimal(n)*(100-p)/100).to_integral_value(rounding=ROUND_HALF_UP)) for n,p in cases]
def run(seq,guard,cap=8000,live=False,resume=False):
    log=[];spent=0;prev=None;fail=0;paused=False
    for k in seq[:4]:
        if spent+2000>cap:return dict(status='cap',spent=spent,events=log)
        event=dict(candidate=k,reserved=2000)
        for i in (2,3):
            def work():
                if i==2:
                    event['patch']=''.join(difflib.unified_diff(code(0).splitlines(True),code(k).splitlines(True),'a/checkout.py','b/checkout.py'))
                    return bool(event['patch'])
                event['error_cents']=test(k)
                return len(event['error_cents'])==len(cases)
            if live:event[str(i)]=purchase(i,work)
            elif not work():raise ValueError('invalid output')
            spent+=1000
        log.append(event)
        errors=event['error_cents']
        if not any(errors):return dict(status='passed',spent=spent,events=log)
        fail+=1
        if guard and errors==prev:
            event['pause']=True
            if not resume:return dict(status='paused',spent=spent,events=log)
            event['scripted_resume']=True
            prev=None
        else:prev=errors
        if fail>=3:break
    return dict(status='stopped',spent=spent,events=log)

if __name__=='__main__':
    inputs={'normal':[3],'persistent':[1,1,1,1],'changing':[1,2,3],'late':[1,1,3],'exact':[3],'short':[3]}
    rows={}
    for name,s in inputs.items():
        cap={'exact':2000,'short':1999}.get(name,8000)
        a,b,c=[run(s,g,cap,resume=r) for g,r in [(False,False),(True,False),(True,True)]]
        assert all(t['spent']<=cap for t in (a,b,c))
        rows[name]={'baseline':a,'guard':b,'scripted_resume':c}
        print(name,[(t['status'],t['spent']) for t in (a,b,c)])
    assert rows['persistent']['guard']['spent']==4000
    assert rows['persistent']['baseline']['spent']==6000
    assert all(rows[n]['guard']['status']=='passed' for n in ['normal','changing','exact'])
    assert rows['late']['guard']['status']=='paused' and rows['late']['scripted_resume']['status']=='passed'
    assert rows['short']['guard']['spent']==0
    Path('replay.json').write_text(json.dumps(rows,indent=2))
    if '--devnet' in sys.argv:
        t=run([1,2,3],True,6000,live=True)
        assert t['status']=='passed'
        Path('live.json').write_text(json.dumps(t,indent=2))
        Path('checkout.patch').write_text(t['events'][-1]['patch'])
