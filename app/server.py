"""Shanhai Commercial MVP. Python 3.11+, no dependencies for local QA."""
import base64, binascii, csv, hashlib, hmac, io, json, os, re, secrets, sqlite3, sys, time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from wsgiref.simple_server import make_server

ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv("SHANHAI_DB", str(ROOT.parent / "shanhai-data" / "business.sqlite3"))).resolve()
FRONT=Path(os.getenv("SHANHAI_FRONTEND", str(ROOT.parent / "site" / "index.html"))).resolve()
ORIGIN=os.getenv("SHANHAI_ORIGIN","http://127.0.0.1:8000").rstrip("/")
ADMIN_ORIGIN=os.getenv("SHANHAI_ADMIN_ORIGIN",ORIGIN).rstrip("/")
SECURE=ORIGIN.startswith("https://")
PRODUCTION=os.getenv("SHANHAI_PRODUCTION")=="1"
if PRODUCTION and (not ORIGIN.startswith("https://") or not ADMIN_ORIGIN.startswith("https://") or ADMIN_ORIGIN==ORIGIN):
    raise RuntimeError("Production requires two distinct HTTPS origins.")
PUBLIC_PRODUCTS={"intro","ow-aow","ocean","land","private","island-stay"}
SITE_PAGES={"/", "/trips", "/gallery", "/about", "/book"} | {"/trips/"+item for item in PUBLIC_PRODUCTS}
SITE_TYPES={
    ".css":"text/css; charset=utf-8", ".js":"text/javascript; charset=utf-8",
    ".webp":"image/webp", ".woff2":"font/woff2",
}
SITE_ASSETS={"/base.css","/style.css","/copy.js","/shared.js","/website.js","/products.js",
             "/media/fonts/latin.woff2","/media/fonts/cyrillic.woff2"}
SITE_ORIGINALS=("real-hero","arc","breathe","free","sun","wave","shoal","between")
PREVIEW_MODE=False
PREVIEW_QR=None  # set only by preview.build, never by HTTP or environment
COOKIE_PREFIX="sh_"
TTL=8*3600
ROLES={"admin","operator","finance"}
ENTITIES={"待确认","泰国个人经营","泰国公司","海口公司"}
STATES={"新询单","已确认","已履约","已取消"}
CURRENCIES={"CNY","THB","USD","EUR"}
PAY_TYPES={"订金","尾款","其他收款","退款"}
SCHEMA="""
CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, role TEXT NOT NULL, password TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY,user TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,csrf TEXT NOT NULL,expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS public_tokens(hash TEXT PRIMARY KEY,expires INTEGER NOT NULL,booking TEXT);
CREATE TABLE IF NOT EXISTS limits(k TEXT NOT NULL, window INTEGER NOT NULL, n INTEGER NOT NULL, PRIMARY KEY(k,window));
CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,created INTEGER NOT NULL,trip TEXT NOT NULL,people INTEGER NOT NULL,product TEXT NOT NULL,contact TEXT NOT NULL,client TEXT NOT NULL,source TEXT NOT NULL,entity TEXT NOT NULL,verified INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL,currency TEXT NOT NULL,quoted INTEGER);
CREATE TABLE IF NOT EXISTS payments(id TEXT PRIMARY KEY,order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,date TEXT NOT NULL,type TEXT NOT NULL,cents INTEGER NOT NULL,channel TEXT NOT NULL,payee TEXT NOT NULL,proof TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,ts INTEGER NOT NULL,actor TEXT NOT NULL,action TEXT NOT NULL,ref TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS publications(
 id TEXT PRIMARY KEY, kind TEXT NOT NULL, lang TEXT NOT NULL, title TEXT NOT NULL,
 content TEXT NOT NULL, evidence TEXT NOT NULL, state TEXT NOT NULL, version INTEGER NOT NULL,
 author TEXT NOT NULL, reviewer TEXT NOT NULL, reason TEXT NOT NULL, updated INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS publication_visibility ON publications(state,lang,updated);
CREATE TABLE IF NOT EXISTS site_contacts(
 id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL, details TEXT NOT NULL, qr BLOB
);
CREATE INDEX IF NOT EXISTS payments_by_order ON payments(order_id);
"""
class Stop(Exception):
    def __init__(self,status,message): self.status,self.message=status,message

def fail(status,msg): raise Stop(status,msg)
def now(): return int(time.time())
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def token(): return secrets.token_urlsafe(32)
def db():
    DB.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    c=sqlite3.connect(DB,timeout=8)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    return c
def audit(c,actor,action,ref): c.execute("INSERT INTO audit(ts,actor,action,ref) VALUES(?,?,?,?)",(now(),actor,action,ref))
def password(value,salt=None):
    salt=salt or os.urandom(16)
    if PREVIEW_MODE:
        # Apple's bundled Python lacks scrypt. Only applies to the isolated v2.1
        # random test users. Keep the same format across Mac preview runtimes.
        h=hashlib.pbkdf2_hmac("sha256",value.encode(),salt,600000)
        return salt.hex()+":preview-pbkdf2-sha256-600000:"+h.hex()
    h=hashlib.scrypt(value.encode(),salt=salt,n=16384,r=8,p=1)
    return salt.hex()+":"+h.hex()
def auth(c,u,p):
    row=c.execute("SELECT * FROM users WHERE username=?",(u,)).fetchone()
    stored=row["password"] if row else "00"*16+":"+"00"*64
    match=hmac.compare_digest(stored,password(p,bytes.fromhex(stored.split(":")[0])))
    return row if row and match else None
def inituser(username,role):
    import getpass
    if role not in ROLES or not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}",username): raise SystemExit("invalid role or username")
    first=getpass.getpass("New password (at least 14 characters): ")
    if len(first)<14 or len(first)>128 or first!=getpass.getpass("Repeat password: "): raise SystemExit("password rejected")
    with db() as c:
        c.execute("INSERT INTO users VALUES(?,?,?) ON CONFLICT(username) DO UPDATE SET role=excluded.role,password=excluded.password",(username,role,password(first)))
        c.execute("DELETE FROM sessions WHERE user=?",(username,))
        audit(c,"local-console","set-user",username)
def hdr(e,key): return e.get("HTTP_"+key.upper().replace("-","_"),"")
def origin(e):
    expected=ADMIN_ORIGIN if e.get("PATH_INFO","").startswith("/api/admin/") else ORIGIN
    if hdr(e,"Origin") != expected: fail(403,"请求来源未获授权。")
def cookie(e,key):
    from http.cookies import SimpleCookie, CookieError
    c=SimpleCookie()
    try: c.load(hdr(e,"Cookie"))
    except CookieError: return ""
    return c[key].value[:100] if key in c else ""
def ck(k,v,maxage,path="/"):
    return ("Set-Cookie",f"{k}={v}; Path={path}; Max-Age={maxage}; HttpOnly; SameSite=Strict"+("; Secure" if SECURE else ""))
def session(c,e,roles=None):
    v=cookie(e,COOKIE_PREFIX+"session")
    row=c.execute("SELECT s.*,u.role FROM sessions s JOIN users u ON u.username=s.user WHERE s.hash=? AND s.expires>?",(digest(v),now())).fetchone()
    if not row: fail(401,"请重新登录。")
    if roles and row["role"] not in roles: fail(403,"此角色不能执行该操作。")
    return row
def protect(e,s):
    origin(e)
    if not hdr(e,"X-CSRF-Token") or not hmac.compare_digest(hdr(e,"X-CSRF-Token"),s["csrf"]): fail(403,"安全令牌已失效。")
def limit(c,e,tag,ceiling,seconds=600):
    window=now()//seconds
    # REMOTE_ADDR only. See reverse-proxy and external rate limit notes.
    k=tag+":"+digest(str(e.get("REMOTE_ADDR","local")))[:24]
    c.execute("DELETE FROM limits WHERE k=? AND window<?",(k,window-2))
    n=c.execute("INSERT INTO limits VALUES(?,?,1) ON CONFLICT(k,window) DO UPDATE SET n=n+1 RETURNING n",(k,window)).fetchone()[0]
    c.commit()
    if n>ceiling: fail(429,"请求过于频繁，请稍后再试。")
def body(e,max_size=8192):
    if not e.get("CONTENT_TYPE","").lower().startswith("application/json"): fail(415,"需要 JSON。")
    try:
        n=int(e.get("CONTENT_LENGTH") or 0)
        if n<2 or n>max_size: fail(413,"请求大小不合适。")
        val=json.loads(e["wsgi.input"].read(n))
        if not isinstance(val,dict): raise ValueError()
        return val
    except (ValueError,UnicodeError): fail(400,"JSON 无效。")
def string(d,k,maxn,required=False):
    v=d.get(k,"")
    if not isinstance(v,str): fail(422,k+" 格式错误。")
    v=v.strip()
    if len(v)>maxn or "\x00" in v or (required and not v): fail(422,k+" 长度不正确。")
    return v
def choice(d,k,options):
    val=string(d,k,40,True)
    if val not in options: fail(422,k+" 不在选项中。")
    return val
def day(d,k,required=True):
    val=string(d,k,10,required)
    if val:
        try:
            if len(val)!=10 or date.fromisoformat(val).isoformat()!=val: raise ValueError()
        except ValueError: fail(422,k+" 日期格式不正确。")
    return val
def whole(d,k,lo,hi):
    v=d.get(k)
    if type(v) is not int or not lo<=v<=hi: fail(422,k+" 数字不在范围。")
    return v
def out(status,obj,headers=None):
    if not isinstance(obj,bytes): obj=json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode()
    return status,obj,headers or [("Content-Type","application/json; charset=utf-8")]
def date_range():
    today=datetime.now(ZoneInfo("Asia/Bangkok")).date()
    return today.isoformat(), (today+timedelta(days=550)).isoformat()

def check_sensitive(*fields):
    # Defense in depth for free text, not a replacement for human review.
    pattern=r"(?:\d[\s.-]*){13}|身份证|护照号|银行卡|信用卡|病史|诊断|过敏史|病历|健康信息|卡号|证件号|医保|medical record|passport|card number|diagnos|medical history|паспорт|диагноз|номер карты"
    if any(re.search(pattern, x, re.I) for x in fields):
        fail(422,"请勿填写证件、健康或银行卡资料。")

def validate_contact(value):
    if re.fullmatch(r"\+?[0-9][0-9 ().-]*",value):
        phone=re.sub(r"[ ().-]","",value)
        if re.fullmatch(r"(?:\+[1-9][0-9]{6,14}|[0-9]{7,12})",phone):
            return phone
    check_sensitive(value)
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{5,19}|[A-Za-z0-9.!#$%&'*+/=?^_{}|~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",value):
        fail(422,"请填写邮箱、微信号或联系电话。")
    return value

def public(c,e,path):
    if path=="/api/published":
        lang=parse_qs(e.get("QUERY_STRING","")[:80]).get("lang",["zh"])[0]
        if lang not in ("zh","en","ru"): fail(422,"不支持的语言。")
        rows=c.execute("""SELECT kind,title,content FROM publications
                          WHERE state='published' AND lang=? ORDER BY updated DESC,id""",(lang,))
        return out(200,{"items":[dict(r) for r in rows]})

    if path=="/api/booking-token":
        limit(c,e,"token",30)
        v=token()
        c.execute("DELETE FROM public_tokens WHERE expires<?",(now(),))
        c.execute("INSERT INTO public_tokens VALUES(?,?,NULL)",(digest(v),now()+1800))
        status,b,h=out(200,{"csrf":v})
        return status,b,h+[ck(COOKIE_PREFIX+"booking",v,1800,"/api")]
    origin(e)
    limit(c,e,"book",12)
    key=hdr(e,"X-CSRF-Token")
    if not key or not hmac.compare_digest(key,cookie(e,COOKIE_PREFIX+"booking")): fail(403,"请刷新页面后重试。")
    d=body(e)
    if set(d)!={"product","contact","date","people"}: fail(422,"仅接收询档必要字段。")
    trip=day(d,"date"); people=whole(d,"people",1,30); prod=string(d,"product",80,True)
    contact=validate_contact(string(d,"contact",120,True))
    client=""; source="独立验收" if PREVIEW_MODE else "官网"
    lo,hi=date_range()
    if prod not in PUBLIC_PRODUCTS or not lo<=trip<=hi: fail(422,"请选择有效项目与出行日期。")
    c.execute("BEGIN IMMEDIATE")
    row=c.execute("SELECT booking FROM public_tokens WHERE hash=? AND expires>?",(digest(key),now())).fetchone()
    if not row: fail(403,"请刷新页面后重试。")
    if row["booking"]: return out(200,{"id":row["booking"],"status":"received"})
    oid="SH-"+secrets.token_hex(5).upper()
    c.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(oid,now(),trip,people,prod,contact,client,source,"待确认",0,"新询单","CNY",None))
    c.execute("UPDATE public_tokens SET booking=? WHERE hash=?",(oid,digest(key)))
    audit(c,"public","booking-received",oid)
    return out(201,{"id":oid,"status":"received"})

def order_data(d):
    entity=choice(d,"entity",ENTITIES)
    verified=whole(d,"verified",0,1)
    if verified and entity=="待确认": fail(422,"归属待确认时不能标记已核实。")
    cents=d.get("quoted")
    if cents is not None and (type(cents) is not int or not 0<=cents<=999999999): fail(422,"订单总额格式错误。")
    return (day(d,"trip",False),whole(d,"people",1,300),string(d,"product",80,True),string(d,"contact",150),string(d,"client",60),string(d,"source",32),entity,verified,choice(d,"status",STATES),choice(d,"currency",CURRENCIES),cents)
def pay_data(d):
    return (day(d,"date"),choice(d,"type",PAY_TYPES),whole(d,"cents",1,999999999),string(d,"channel",40,True),choice(d,"payee",ENTITIES),string(d,"proof",80))
def lookup(c,oid):
    o=c.execute("SELECT * FROM orders WHERE id=?",(oid,)).fetchone()
    if not o: fail(404,"订单不存在。")
    return o
def refunds_ok(c,oid):
    net=c.execute("SELECT COALESCE(SUM(CASE WHEN type='退款' THEN -cents ELSE cents END),0) FROM payments WHERE order_id=?",(oid,)).fetchone()[0]
    if net<0: fail(422,"累计退款不能超过已记收款。")
def csv_safe(v):
    s=str(v if v is not None else "")
    return "'"+s if s.lstrip().startswith(("=","+","-","@")) or (s and s[0] in "\t\r\n") else s
def csv_response(c,haikou):
    outbuf=io.StringIO()
    w=csv.writer(outbuf,lineterminator="\r\n")
    w.writerow(["订单号","出行日期","人数","产品","来源","承接主体","状态","币种","订单金额","已收","退款","净实收","显示单位"])
    sql="""SELECT o.id,o.trip,o.people,o.product,o.source,o.entity,o.status,o.currency,o.quoted,
           COALESCE(SUM(CASE WHEN p.type<>'退款' THEN p.cents ELSE 0 END),0) gross,
           COALESCE(SUM(CASE WHEN p.type='退款' THEN p.cents ELSE 0 END),0) refund
           FROM orders o LEFT JOIN payments p ON o.id=p.order_id"""
    if haikou: sql+=" WHERE o.entity='海口公司' AND o.verified=1"
    sql+=" GROUP BY o.id ORDER BY o.created DESC"
    for r in c.execute(sql):
        w.writerow([*(csv_safe(x) for x in tuple(r)[:8]),"" if r["quoted"] is None else f"{r['quoted']/100:.2f}",f"{r['gross']/100:.2f}",f"{r['refund']/100:.2f}",f"{(r['gross']-r['refund'])/100:.2f}","原币"])
    return out(200,("\ufeff"+outbuf.getvalue()).encode(),[("Content-Type","text/csv; charset=utf-8"),("Content-Disposition",'attachment; filename="shanhai-orders.csv"')])
def backup(c):
    return {"schema":"shanhai-business-1","exported":now(),"orders":[dict(x) for x in c.execute("SELECT * FROM orders")],"payments":[dict(x) for x in c.execute("SELECT * FROM payments")]}
def restore(c,d):
    ov,pv=d.get("orders"),d.get("payments")
    if d.get("schema")!="shanhai-business-1" or not isinstance(ov,list) or not isinstance(pv,list) or len(ov)>20000 or len(pv)>100000: fail(422,"备份结构不正确。")
    c.execute("BEGIN IMMEDIATE")
    c.execute("DELETE FROM payments"); c.execute("DELETE FROM orders")
    try:
        for o in ov:
            if not isinstance(o,dict): fail(422,"订单备份记录无效。")
            oid=string(o,"id",40,True)
            if not re.fullmatch(r"SH-[0-9A-F]{10}",oid): fail(422,"订单编号不正确。")
            c.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(oid,whole(o,"created",1,now()+86400),*order_data(o)))
        for p in pv:
            if not isinstance(p,dict): fail(422,"收退款备份记录无效。")
            pid=string(p,"id",40,True)
            if not re.fullmatch(r"[0-9a-f]{16}",pid): fail(422,"交易编号不正确。")
            c.execute("INSERT INTO payments VALUES(?,?,?,?,?,?,?,?)",(pid,string(p,"order_id",40,True),*pay_data(p)))
        for row in c.execute("SELECT order_id FROM payments GROUP BY order_id HAVING SUM(CASE WHEN type='退款' THEN -cents ELSE cents END)<0"):
            fail(422,"备份有不一致的付款。")
        c.execute("UPDATE public_tokens SET expires=0")
    except sqlite3.IntegrityError: fail(422,"备份含有重复编号或无对应订单的交易。")
def publications(c,e,verb,actor,role):
    if role not in {"admin","operator"}:
        fail(403,"财务无权查看或审核内容。")
    if verb=="GET":
        rows=c.execute("SELECT * FROM publications ORDER BY updated DESC,id")
        return out(200,{"items":[dict(r) for r in rows]})
    if verb!="POST": fail(404,"未找到接口。")
    d=body(e)
    action=choice(d,"action",{"submit","approve","reject","withdraw"})
    pid=string(d,"id",20)
    c.execute("BEGIN IMMEDIATE")
    row=None
    if pid:
        row=c.execute("SELECT * FROM publications WHERE id=?",(pid,)).fetchone()
        if not row: fail(404,"未找到内容。")
        if whole(d,"version",1,10**9)!=row["version"]:
            fail(409,"内容已更新，请刷新后重新核对。")
    if action=="submit":
        if row and row["state"]=="published": fail(409,"请先下架，再修改送审。")
        kind=choice(d,"kind",{"provider","coach","review"})
        lang=choice(d,"lang",{"zh","en","ru"})
        title=string(d,"title",60,True)
        content=string(d,"content",600,True)
        evidence=string(d,"evidence",40,True)
        check_sensitive(title,content,evidence)
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{2,39}",evidence):
            fail(422,"仅填内部授权索引，以字母开头。")
        if re.search(r"@|https?://|(?:\d[ .-]*){7}|SH-[A-F0-9]{10}", title+" "+content, re.I) or re.fullmatch(r"SH-[A-F0-9]{10}",evidence,re.I):
            fail(422,"展示文案中不可填写联系方式或外链。")
        values=(kind,lang,title,content,evidence,actor,now())
        if row:
            c.execute("""UPDATE publications SET kind=?,lang=?,title=?,content=?,evidence=?,
                         author=?,updated=?,state='pending',version=version+1,reviewer='',reason='' WHERE id=?""",(*values,pid))
        else:
            pid="P-"+secrets.token_hex(6)
            c.execute("""INSERT INTO publications(kind,lang,title,content,evidence,author,updated,
                         id,state,version,reviewer,reason) VALUES(?,?,?,?,?,?,?,?,'pending',1,'','')""",(*values,pid))
        state="pending"
    else:
        if not row: fail(422,"请选择要审核的内容。")
        if action!="withdraw" and role!="admin": fail(403,"仅管理员可审核。")
        if row["state"]!=("published" if action=="withdraw" else "pending"):
            fail(409,"此状态不能执行该操作。")
        reason=""
        if action=="approve":
            if d.get("verified") is not True or d.get("consent") is not True:
                fail(422,"核对真实性及展示授权后才能发布。")
            state="published"
        else:
            reason=choice(d,"reason",{"待核实","授权不足","信息变更","撤回授权"})
            state="rejected" if action=="reject" else "withdrawn"
        c.execute("""UPDATE publications SET state=?,version=version+1,reviewer=?,reason=?,updated=?
                     WHERE id=?""",(state,actor,reason,now(),pid))
    version=row["version"]+1 if row else 1
    audit(c,actor,"publication-"+action,pid+"/v"+str(version))
    return out(200,{"id":pid,"version":version,"state":state})

def order_page(c, e, role):
    """Search across all visible orders and attach the current page's payments."""
    query = parse_qs(e.get("QUERY_STRING", "")[:2048])
    def value(key):
        return query.get(key, [""])[0]

    page_text = value("page") or "1"
    if not re.fullmatch(r"[0-9]{1,8}", page_text) or int(page_text) < 1:
        fail(422, "页码无效。")
    page_size = 24
    filters, params = [], []
    if role == "finance" or value("haikou") == "1":
        filters.extend(["entity='海口公司'", "verified=1"])
    for field, valid in (("entity", ENTITIES), ("status", STATES)):
        selected = value(field)
        if selected:
            if selected not in valid:
                fail(422, "筛选条件无效。")
            filters.append(field + "=?")
            params.append(selected)
    month = value("month")
    if month:
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
            fail(422, "月份无效。")
        filters.append("substr(trip,1,7)=?")
        params.append(month)
    search = value("q").strip()[:100]
    if search:
        fields = ["id", "product"]
        if role in {"admin", "operator"}:
            fields.append("client")
        filters.append("(" + " OR ".join("instr(lower(" + name + "),lower(?))>0" for name in fields) + ")")
        params.extend([search] * len(fields))

    where = " WHERE " + " AND ".join(filters) if filters else ""
    c.execute("BEGIN")
    count, completed = c.execute("SELECT count(*),sum(status='已履约') FROM orders" + where, params).fetchone()
    pages = max(1, (count + page_size - 1) // page_size)
    page = min(int(page_text), pages)
    records = c.execute(
        "SELECT * FROM orders" + where + " ORDER BY created DESC,id DESC LIMIT ? OFFSET ?",
        (*params, page_size, (page - 1) * page_size),
    ).fetchall()
    orders = {row["id"]: dict(row, payments=[]) for row in records}
    if orders:
        placeholders = ",".join("?" for _ in orders)
        for row in c.execute("SELECT * FROM payments WHERE order_id IN (" + placeholders + ") ORDER BY date,id", tuple(orders)):
            payment = dict(row)
            if role == "finance":
                payment.pop("proof", None)
            orders[row["order_id"]]["payments"].append(payment)
    if role == "finance":
        for order in orders.values():
            order.pop("contact", None)
            order.pop("client", None)
    return out(200, {"orders": list(orders.values()), "total": count, "completed": completed or 0,
                     "page": page, "pages": pages, "limit": page_size})


CONTACT_PLATFORMS = {
    "xiaohongshu": ("xiaohongshu.com", "xhslink.com"),
    "xiaohongshu_post": ("xiaohongshu.com", "xhslink.com"),
    "douyin": ("douyin.com",),
    "douyin_post": ("douyin.com",),
    "instagram": ("instagram.com",),
    "tiktok": ("tiktok.com",),
}
CONTACT_FIELDS = {"phone", "whatsapp", *CONTACT_PLATFORMS, "other_url", "other_name"}
QR_MAX = 512 * 1024


def contact_row(c):
    return c.execute("SELECT version, details, qr IS NOT NULL AS has_qr FROM site_contacts WHERE id=1").fetchone()


def clean_contacts(d):
    result = {}
    for key in CONTACT_FIELDS:
        value = string(d, key, 600 if key in CONTACT_PLATFORMS or key=="other_url" else 42)
        if not value:
            continue
        if key in {"phone", "whatsapp"}:
            value = re.sub(r"[ ().-]", "", value)
            if not re.fullmatch(r"\+[1-9][0-9]{7,14}", value):
                fail(422, "电话号码须包含 + 和国家区号。")
        elif key != "other_name":
            try:
                if any(ch.isspace() or ch in '\\"<>' or ord(ch)<32 for ch in value):
                    raise ValueError()
                url = urlsplit(value)
                host = url.hostname or ""
                if (url.scheme!="https" or url.netloc.lower()!=host or "." not in host
                    or not re.fullmatch(r"[a-z0-9.-]+", host)
                    or not url.path.strip("/")):
                    raise ValueError()
                domains = CONTACT_PLATFORMS.get(key)
                if domains and not any(host==root or host.endswith("."+root) for root in domains):
                    raise ValueError()
            except ValueError:
                fail(422, key+" 需要对应平台的 HTTPS 主页或作品链接。")
        result[key] = value
    if ("other_url" in result)!=("other_name" in result):
        fail(422, "其他平台需同时填写名称和链接。")
    return result


def decode_qr(value):
    try:
        if not isinstance(value,str):
            raise ValueError()
        png = base64.b64decode(value, validate=True)
        if len(png)>QR_MAX or not png.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
            raise ValueError()
        if not all(32<=int.from_bytes(png[offset:offset+4],"big")<=1200 for offset in (16,20)):
            raise ValueError()
        if not png.endswith(b"IEND\xaeB`\x82"):
            raise ValueError()
        return png
    except (ValueError, binascii.Error):
        fail(422, "请上传不超过 512 KB、边长 32 至 1200 像素的 PNG 二维码。")


def manage_contacts(c, e, verb, actor, role):
    if role!="admin":
        fail(403,"仅管理员可管理官网联系方式。")
    row = contact_row(c)
    version = row["version"] if row else 0
    details = json.loads(row["details"]) if row else {}
    if verb=="GET":
        return out(200, {"version":version, "details":details, "wechat":bool(row and row["has_qr"])})
    if verb!="POST":
        fail(404,"页面不存在。")
    d = body(e, QR_MAX*4//3 + 12000)
    if whole(d,"version",0,2**53-1)!=version:
        fail(409,"设置已更新，请重新加载后再保存。")
    details = clean_contacts(d)
    action = choice(d,"qr_action",{"keep","remove","replace"})
    qr = decode_qr(d.get("qr")) if action=="replace" else None
    saved = c.execute("""INSERT INTO site_contacts(id,version,details,qr) VALUES(1,?,?,?)
        ON CONFLICT(id) DO UPDATE SET version=excluded.version, details=excluded.details,
        qr=CASE WHEN ? THEN site_contacts.qr ELSE excluded.qr END
        WHERE site_contacts.version=?""",
        (version+1,json.dumps(details,ensure_ascii=False),qr,action=="keep",version))
    if not saved.rowcount:
        fail(409,"设置已更新，请重新加载后再保存。")
    audit(c,actor,"site_contacts","")
    return out(200, {"version":version+1,"details":details,
                     "wechat": bool(qr or (action=="keep" and row and row["has_qr"]))})


def public_contacts(c):
    row = contact_row(c)
    details = json.loads(row["details"]) if row else {}
    number = details.pop("whatsapp", "")
    if not row and not PRODUCTION:
        raw = os.getenv("SHANHAI_WHATSAPP", "").strip().removeprefix("+")
        if re.fullmatch(r"[1-9][0-9]{7,14}",raw):
            number = raw
    return out(200,{**details,"whatsapp":f"https://wa.me/{number.lstrip('+')}" if number else None,
                    "wechat":bool(row and row["has_qr"])})


def private(c,e,path,verb):
    if path=="/api/admin/login" and verb=="POST":
        origin(e)
        limit(c,e,"login",8)
        d=body(e)
        u=string(d,"username",32,True); p=string(d,"password",128,True)
        user=auth(c,u,p)
        if not user: fail(401,"用户名或密码不正确。")
        v=token(); x=token()
        c.execute("DELETE FROM sessions WHERE expires<=? OR hash=?",(now(),digest(cookie(e,COOKIE_PREFIX+"session"))))
        c.execute("INSERT INTO sessions VALUES(?,?,?,?)",(digest(v),u,x,now()+TTL))
        audit(c,u,"login","")
        status,b,h=out(200,{"role":user["role"],"csrf":x})
        return status,b,h+[ck(COOKIE_PREFIX+"session",v,TTL)]
    s=session(c,e)
    actor=s["user"]; role=s["role"]
    if verb=="POST": protect(e,s)
    if path=="/api/admin/site-contacts": return manage_contacts(c,e,verb,actor,role)
    if path=="/api/admin/publications": return publications(c,e,verb,actor,role)
    if path=="/api/admin/me" and verb=="GET": return out(200,{"role":role,"username":actor,"csrf":s["csrf"]})
    if path=="/api/admin/logout" and verb=="POST":
        c.execute("DELETE FROM sessions WHERE hash=?",(s["hash"],))
        return 200,b"{}",[("Content-Type","application/json"),ck(COOKIE_PREFIX+"session","",0)]
    if path=="/api/admin/order-page" and verb=="GET":
        return order_page(c, e, role)
    if path=="/api/admin/orders" and verb=="GET":
        q=parse_qs(e.get("QUERY_STRING","")[:1024])
        only=role=="finance" or q.get("haikou")==["1"]
        sql="SELECT * FROM orders"
        if role=="finance": sql+=" WHERE entity='海口公司' AND verified=1"
        sql+=" ORDER BY created DESC,id DESC LIMIT 3000"
        orders=[dict(r) for r in c.execute(sql)]
        for o in orders:
            if role=="finance":
                o.pop("contact",None);o.pop("client",None)
            o["payments"]=[dict(x) for x in c.execute("SELECT * FROM payments WHERE order_id=? ORDER BY date,id",(o["id"],))]
            if role=="finance":
                for record in o["payments"]: record.pop("proof",None)
        if only: orders=[o for o in orders if o["entity"]=="海口公司" and o["verified"]]
        return out(200,{"orders":orders,"limit":3000})
    if path=="/api/admin/exports" and verb=="GET":
        return csv_response(c,role=="finance" or parse_qs(e.get("QUERY_STRING","")[:256]).get("haikou")==["1"])
    if path=="/api/admin/audit" and verb=="GET":
        if role!="admin": fail(403,"只允许管理员查看。")
        return out(200,{"audit":[dict(r) for r in c.execute("SELECT ts,actor,action,ref FROM audit ORDER BY id DESC LIMIT 300")]})
    if path=="/api/admin/backup" and verb=="GET":
        if role!="admin": fail(403,"仅管理员可下载完整备份。")
        audit(c,actor,"backup-download","")
        return out(200,backup(c),[("Content-Type","application/json; charset=utf-8"),("Content-Disposition",'attachment; filename="shanhai-data-backup.json"')])
    if path=="/api/admin/restore" and verb=="POST":
        if role!="admin": fail(403,"仅管理员可恢复。")
        d=body(e,8_388_608)
        if d.get("confirm")!="RESTORE": fail(422,"未确认覆盖。")
        restore(c,d)
        audit(c,actor,"backup-restore","")
        return out(200,{"restored":len(d["orders"])})
    if path in {"/api/admin/order","/api/admin/payment"} and verb=="POST":
        if role not in {"admin","operator"}: fail(403,"财务角色不可修改订单。")
        d=body(e)
        for field,value in d.items():
            if isinstance(value,str) and not (
                field=="contact" and re.fullmatch(r"\+[1-9][0-9]{6,14}",value)
            ):
                check_sensitive(value)
        oid=string(d,"id",40)
        if path.endswith("order"):
            vals=order_data(d)
            if oid:
                old=lookup(c,oid)
                if old["currency"]!=vals[-2] and c.execute("SELECT 1 FROM payments WHERE order_id=? LIMIT 1",(oid,)).fetchone(): fail(409,"已有收款，不能改币种。")
                c.execute("UPDATE orders SET trip=?,people=?,product=?,contact=?,client=?,source=?,entity=?,verified=?,status=?,currency=?,quoted=? WHERE id=?",(*vals,oid))
                audit(c,actor,"order-edit",oid)
            else:
                oid="SH-"+secrets.token_hex(5).upper()
                c.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(oid,now(),*vals))
                audit(c,actor,"order-create",oid)
        else:
            lookup(c,oid); vals=pay_data(d)
            proof=vals[-1]
            if proof and c.execute("SELECT 1 FROM payments WHERE order_id=? AND type=? AND channel=? AND proof=?",(oid,vals[1],vals[3],proof)).fetchone(): fail(409,"同单同类交易已记录此凭证编号。")
            c.execute("INSERT INTO payments VALUES(?,?,?,?,?,?,?,?)",(secrets.token_hex(8),oid,*vals))
            refunds_ok(c,oid)
            audit(c,actor,"payment-add",oid)
        return out(200,{"id":oid})
    if path=="/api/admin/payment/correct" and verb=="POST":
        if role!="admin": fail(403,"仅管理员可以撤销误录交易。")
        d=body(e)
        pid=string(d,"payment_id",40,True)
        why=string(d,"reason",90,True)
        check_sensitive(why)
        row=c.execute("SELECT order_id FROM payments WHERE id=?",(pid,)).fetchone()
        if not row: fail(404,"记录不存在。")
        c.execute("DELETE FROM payments WHERE id=?",(pid,))
        refunds_ok(c,row["order_id"])
        # Keep rationale but never enter names/contact into it.
        audit(c,actor,"payment-correct:"+why,row["order_id"])
        return out(200,{"id":row["order_id"]})
    fail(404,"未找到接口。")
def website(path):
    if path in SITE_ASSETS or re.fullmatch(r"/media/optimized/[a-z0-9-]+\.webp", path):
        asset=FRONT.parent / path.lstrip("/")
        # Only serve regular files from the deployed site tree.
        if not asset.is_file() or asset.resolve()!=asset:
            fail(404,"未找到素材。")
        media=asset.suffix in {".webp",".woff2"}
        return out(200,asset.read_bytes(),[("Content-Type",SITE_TYPES[asset.suffix])]), media
    if path in SITE_PAGES or re.fullmatch(r"/(?:trips/)?[a-z0-9-]+/?",path):
        if not FRONT.is_file():
            fail(404,"应用文件尚未装好。")
        html=FRONT.read_bytes()
        if PRODUCTION:
            html=html.replace(b'<meta name="robots" content="noindex,nofollow">',b'')
        originals=all((FRONT.parent / "media" / "optimized" / f"{key}-{width}.webp").is_file()
                      for key in SITE_ORIGINALS for width in (480,840,1440))
        if originals:
            html=html.replace(b'<div id="root">',b'<div id="root" data-originals>')
        if path=="/":
            key="real-hero" if originals else "shore"
            sizes="(max-width: 760px) 1100px, 100vw" if originals else "100vw"
            srcset=", ".join(f"/media/optimized/{key}-{width}.webp {width}w" for width in (480,840,1440))
            preload=f'<link rel="preload" as="image" imagesrcset="{srcset}" imagesizes="{sizes}" fetchpriority="high">'
            html=html.replace(b'</head>',preload.encode()+b'</head>')
        status=200 if path in SITE_PAGES else 404
        return out(status,html,[("Content-Type","text/html; charset=utf-8")]), False
    fail(404,"页面不存在。")


RESP={200:"OK",201:"Created",400:"Bad Request",401:"Unauthorized",403:"Forbidden",404:"Not Found",409:"Conflict",413:"Content Too Large",415:"Unsupported Media Type",422:"Unprocessable Content",429:"Too Many Requests",500:"Internal Server Error"}
def app(e,start):
    path=e.get("PATH_INFO","/")
    verb=e.get("REQUEST_METHOD","GET")
    media=False
    try:
        if PRODUCTION and path!="/healthz":
            private_route=path=="/admin" or path.startswith("/api/admin/")
            expected=urlsplit(ADMIN_ORIGIN if private_route else ORIGIN).netloc.lower()
            if hdr(e,"Host").lower()!=expected: fail(404,"页面不存在。")
        if path=="/admin" and verb in {"GET","HEAD"}:
            f=ROOT/"crm.html"
            if not f.is_file(): fail(404,"应用文件尚未装好。")
            status,b,h=out(200,f.read_bytes(),[("Content-Type","text/html; charset=utf-8")])
        elif path=="/api/inquiry-settings" and verb=="GET":
            lo,hi=date_range()
            local_qr=bool(PREVIEW_QR and not PRODUCTION and e.get("REMOTE_ADDR")=="127.0.0.1")
            status,b,h=out(200,{"min":lo,"max":hi,"wechat":local_qr,"preview":PREVIEW_MODE})
        elif path=="/api/contact-options" and verb=="GET":
            with db() as c: status,b,h=public_contacts(c)
        elif path=="/api/contact-options/wechat" and verb=="GET":
            with db() as c: qr=c.execute("SELECT qr FROM site_contacts WHERE id=1").fetchone()
            if not qr or qr["qr"] is None: fail(404,"二维码未配置。")
            status,b,h=out(200,qr["qr"],[("Content-Type","image/png"),("Cross-Origin-Resource-Policy","same-origin")])
        elif path=="/api/private/wechat" and verb=="POST" and PREVIEW_QR and not PRODUCTION:
            origin(e)
            if e.get("REMOTE_ADDR")!="127.0.0.1" or hdr(e,"X-Preview-Dialog")!="wechat":
                fail(403,"仅限本机咨询弹窗。")
            status,b,h=out(200,PREVIEW_QR.read_bytes(),[("Content-Type","image/png"),("Cross-Origin-Resource-Policy","same-origin")])
        elif path=="/healthz" and verb=="GET":
            with db() as c: c.execute("SELECT 1").fetchone()
            status,b,h=out(200,{"status":"ok"})
        elif (path in {"/api/booking-token","/api/published"} and verb=="GET") or (path=="/api/booking" and verb=="POST"):
            with db() as c: status,b,h=public(c,e,path)
        elif path.startswith("/api/admin/"):
            with db() as c: status,b,h=private(c,e,path,verb)
        elif verb in {"GET","HEAD"} and not path.startswith("/api/"):
            (status,b,h),media=website(path)
        else: fail(404,"页面不存在。")
    except Stop as x: status,b,h=out(x.status,{"error":x.message})
    except Exception as x:
        print(type(x).__name__,file=sys.stderr)
        status,b,h=out(500,{"error":"系统暂不可用。"})
    preview_frame = PREVIEW_MODE and path in SITE_PAGES
    ancestors = "'self'" if preview_frame else "'none'"
    cache = "public, max-age=3600" if media and PRODUCTION else "no-store"
    security=[("X-Content-Type-Options","nosniff"),("Cache-Control",cache),("Referrer-Policy","no-referrer"),
        ("X-Frame-Options","SAMEORIGIN" if preview_frame else "DENY"),
        ("Permissions-Policy","geolocation=(), camera=(), microphone=()"),
        ("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
         "img-src 'self' data: blob:; connect-src 'self'; base-uri 'none'; object-src 'none'; "
         f"frame-ancestors {ancestors}; form-action 'self'")]
    if not PRODUCTION or path=="/admin" or path.startswith("/api/admin/"): security.append(("X-Robots-Tag","noindex, nofollow"))
    if SECURE: security.append(("Strict-Transport-Security","max-age=31536000"))
    start(f"{status} {RESP[status]}",h+security+[("Content-Length",str(len(b)))])
    return [b if verb!="HEAD" else b""]
if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)==4 and sys.argv[1]=="user": inituser(sys.argv[2],sys.argv[3])
    elif len(sys.argv)==2 and sys.argv[1]=="serve":
        if ORIGIN!="http://127.0.0.1:8000": raise SystemExit("Built-in server is local-only; use a production WSGI server behind TLS.")
        with make_server("127.0.0.1",8000,app) as server: server.serve_forever()
    else: raise SystemExit("python3 server.py user <username> <admin|operator|finance> OR python3 server.py serve")

