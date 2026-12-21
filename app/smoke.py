from pathlib import Path
src=Path(__file__).with_name('server.py').read_text(encoding='utf-8')

import sqlite3, io, json
from types import SimpleNamespace
namespace={'__file__':str(Path(__file__).with_name('server.py')),'__name__':'test'}
exec(src,namespace)
conn=sqlite3.connect(':memory:');conn.row_factory=sqlite3.Row
conn.execute("PRAGMA foreign_keys=ON")
conn.executescript(namespace["SCHEMA"])
namespace["db"]=lambda:conn
namespace["limit"]=lambda *a:None
conn.executemany("INSERT INTO users VALUES(?,?,?)", [(role,role,namespace['password']('synthetic-strong-test-account-only')) for role in ('admin','operator','finance')]);conn.commit()
origin=namespace['ORIGIN']
def request(url, payload=None, cookies='', csrf='', refer=origin):
    p,sep,q=url.partition('?')
    b=json.dumps(payload).encode() if payload is not None else b''
    env={'PATH_INFO':p,'QUERY_STRING':q,'REQUEST_METHOD':'POST' if payload is not None else 'GET','wsgi.input':io.BytesIO(b),'CONTENT_LENGTH':str(len(b)),'CONTENT_TYPE':'application/json','HTTP_ORIGIN':refer,'HTTP_COOKIE':cookies,'HTTP_X_CSRF_TOKEN':csrf,'REMOTE_ADDR':'127.0.0.1'}
    res=[]
    data=b''.join(namespace['app'](env,lambda *a:res.extend(a)))
    status=int(res[0].split()[0])
    h=dict(res[1]); c=h.get('Set-Cookie','').split(';')[0]
    value=json.loads(data) if 'json' in h['Content-Type'] else data
    return status,value,c
st,tk,co=request('/api/booking-token'); assert st==200
tok=tk['csrf']
from datetime import timedelta
next_week=(namespace['datetime'].now(namespace['ZoneInfo']('Asia/Bangkok')).date()+timedelta(days=7)).isoformat()
data={'date':next_week,'people':2,'product':'intro','contact':'DEMO_ONLY'}
assert request('/api/booking',data,co,tok,'https://evil.test')[0]==403
assert request('/api/booking',data,co,'bogus')[0]==403
st,br,_=request('/api/booking',data,co,tok);assert st==201
oid=br['id']
assert request('/api/booking',data,co,tok)[:2]==(200,br)
assert request('/api/admin/orders')[0]==401
def sign(role):
    st,s,c=request('/api/admin/login',{'username':role,'password':'synthetic-strong-test-account-only'});assert st==200
    return c,s['csrf']
ac,csrf=sign('admin'); fc,fcsrf=sign('finance'); oc,ocsrf=sign('operator')
st,got,_=request('/api/admin/orders',cookies=ac);assert st==200 and len(got['orders'])==1
o=got['orders'][0]; assert o['id']==oid and o['contact']=='DEMO_ONLY'
d={k:o[k] for k in ('id','trip','people','product','contact','client','source','status','entity','verified','currency','quoted')}
d.update(entity='海口公司',verified=1,status='已确认',quoted=222000)
assert request('/api/admin/order',d,oc,'bogus')[0]==403
assert request('/api/admin/order',d,fc,fcsrf)[0]==403
assert request('/api/admin/order',d,oc,ocsrf)[0]==200
p={'id':oid,'type':'订金','cents':50000,'date':'2026-12-21','channel':'微信','payee':'海口公司','proof':'DEMO1'}
assert request('/api/admin/payment',p,oc,ocsrf)[0]==200
assert request('/api/admin/payment',p,oc,ocsrf)[0]==409
p.update(type='退款',cents=80000)
assert request('/api/admin/payment',p,ac,csrf)[0]==422
p.update(cents=20000)
assert request('/api/admin/payment',p,ac,csrf)[0]==200
assert request('/api/admin/backup',cookies=fc)[0]==403
assert request('/api/admin/backup',cookies=oc)[0]==403
st,exp,_=request('/api/admin/exports?haikou=1',cookies=fc);assert st==200 and b'DEMO_ONLY' not in exp and b'300.00' in exp
st,exp,_=request('/api/admin/orders',cookies=fc);assert st==200 and 'contact' not in exp['orders'][0]
st,bk,_=request('/api/admin/backup',cookies=ac);assert st==200 and len(bk['orders'])==1 and len(bk['payments'])==2
bk['confirm']='RESTORE'
bad=dict(bk,payments=[dict(bk['payments'][1],order_id='SH-DEADBEEF00')])
assert request('/api/admin/restore',bad,ac,csrf)[0]==422
assert len(request('/api/admin/backup',cookies=ac)[1]['payments'])==2
assert request('/api/admin/restore',bk,ac,csrf)[0]==200
# Use a generated monochrome PNG and a reserved test number in the in-memory database.
from base64 import b64encode
from struct import pack
from zlib import compress, crc32

def chunk(kind, data):
    return pack(">I",len(data))+kind+data+pack(">I",crc32(kind+data))

png=(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",pack(">IIBBBBB",32,32,8,0,0,0,0))
     +chunk(b"IDAT",compress((b"\0"+b"\xff"*32)*32))+chunk(b"IEND",b""))
route='/api/admin/site-contacts'
assert request(route)[0]==401
assert request(route,cookies=oc)[0]==403
assert request('/api/contact-options/wechat')[0]==404
settings={'version':0,'whatsapp':'+1 (202) 555-0123','qr_action':'replace','qr':b64encode(png).decode()}
assert request(route,settings,ac,'bogus')[0]==403
assert request(route,dict(settings,instagram='https://other.invalid/account'),ac,csrf)[0]==422
assert request(route,dict(settings,qr='invalid'),ac,csrf)[0]==422
assert request(route,settings,ac,csrf)[0]==200
assert request(route,settings,ac,csrf)[0]==409
assert request('/api/contact-options')[1]=={'wechat':True,'whatsapp':'https://wa.me/12025550123'}
assert request('/api/contact-options/wechat')[:2]==(200,png)
assert request(route,dict(settings,version=1,qr_action='keep'),ac,csrf)[0]==200
assert request('/api/contact-options/wechat')[:2]==(200,png)
assert request(route,{'version':2,'qr_action':'remove'},ac,csrf)[0]==200
assert request('/api/contact-options/wechat')[0]==404
assert request('/api/contact-options')[1]=={'wechat':False,'whatsapp':None}
print("PASS: contact admin role, origin/CSRF, validation, save, stale version, public read, QR upload and removal")
# Exercise correction, audit, and content states without leaving real-side data.
assert request('/api/admin/audit',cookies=oc)[0]==403
deposit=next(row for row in bk['payments'] if row['type']=='订金')
refund=next(row for row in bk['payments'] if row['type']=='退款')
correction={'payment_id':deposit['id'],'reason':'测试误录'}
assert request('/api/admin/payment/correct',correction,oc,ocsrf)[0]==403
assert request('/api/admin/payment/correct',correction,ac,csrf)[0]==422
assert request('/api/admin/payment/correct',dict(correction,payment_id=refund['id']),ac,csrf)[0]==200
assert any(row['action'].startswith('payment-correct:') for row in request('/api/admin/audit',cookies=ac)[1]['audit'])
publication='/api/admin/publications'
draft={'action':'submit','lang':'en','kind':'coach','title':'Test coach','content':'Test content','evidence':'Fixture123'}
assert request(publication,draft,fc,fcsrf)[0]==403
code,record,_=request(publication,draft,oc,ocsrf)
assert code==200 and record['state']=='pending'
approve={'action':'approve','id':record['id'],'version':record['version'],'verified':True,'consent':True}
assert request(publication,approve,oc,ocsrf)[0]==403
assert request(publication,dict(approve,consent=False),ac,csrf)[0]==422
code,record,_=request(publication,approve,ac,csrf)
assert code==200 and record['state']=='published'
assert request('/api/published?lang=en')[1]['items'][0]['title']=='Test coach'
assert not request('/api/published?lang=ru')[1]['items']
assert request(publication,approve,ac,csrf)[0]==409
assert request(publication,{'action':'withdraw','id':record['id'],'version':record['version'],'reason':'信息变更'},oc,ocsrf)[0]==200
assert not request('/api/published?lang=en')[1]['items']
for product in namespace['PUBLIC_PRODUCTS']:
    _,tokens,new_cookie=request('/api/booking-token')
    inquiry=dict(data,product=product,contact='+123456789012345')
    code,result,_=request('/api/booking',inquiry,new_cookie,tokens['csrf'])
    assert code==201 and result['status']=='received'
    row=conn.execute('SELECT contact,product FROM orders WHERE id=?',(result['id'],)).fetchone()
    assert tuple(row)==(inquiry['contact'],product)
    assert request('/api/admin/order',dict(d,id=result['id'],product=product,contact=inquiry['contact']),oc,ocsrf)[0]==200
print("PASS: all product IDs, international contact, payment correction, audit, and content publication lifecycle")
assert request('/api/admin/logout',{},ac,csrf)[0]==200
assert request('/api/admin/orders',cookies=ac)[0]==401
print("PASS: booking + origin/CSRF + replay idempotency + roles + order edit + deposit/refund limits + finance redaction + backup/restore rollback + logout")

