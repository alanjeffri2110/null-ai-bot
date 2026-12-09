import sys, subprocess, os

def auto_install(pkgs):
    for p in pkgs:
        try:
            __import__(p)
        except ImportError:
            pip_name = {'Crypto': 'pycryptodome', 'telebot': 'pyTelegramBotAPI'}.get(p, p)
            print(f'[NULL] Installing {pip_name}...')
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', pip_name])

auto_install(['requests', 'urllib3', 'Crypto', 'telebot'])

import json, random, time, requests, base64, re, threading, hashlib, pathlib, platform, getpass, traceback
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5, AES
from Crypto.Random import get_random_bytes
import telebot

BOT_TOKEN = "9036880754:AAG5z-w_kYQszrjhciR6_SA68Hgeyfa3e_U"
bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)

# ===== LOGIN RETRY SETTINGS =====
LOGIN_MAX_RETRIES = 5        # total attempts (1 initial + 4 retries)
LOGIN_RETRY_DELAY = 3        # seconds between attempts
# ================================

PUB_KEY_PEM=(b"-----BEGIN PUBLIC KEY-----\nMIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCLzlsA+3wXCAph80r/xs1bWhVrsJSOQmSBTA0GaBpVIzXqFBaibDmYA3WJDM9rcQ7KpYSyrJ02iFlsN43RnizrHfS+xPtdwuxBQ2Clow5cYPZucqQYL9HIlbBLoighH2eGQqGlVadL7r384iKTz9mmckSUa8hhJzS+WwUAqVO3DwIDAQAB\n-----END PUBLIC KEY-----")
KEY_PAIRS=[("6aDtpIdzQdgGwrpP6HzuPA","9EuDKGtoWAOWoQH1cRng-d5ihNN60hkGLaRiaZTk-6s"),("h0jCHbhVd9Fpkx-FGkxeRw","lOTB7DNdMMpdyUO-psJ5b2ivYGmU5RAy6j6bkpoMYcs"),("dM9XM3sxjfVI6AC77GS9rw","6aNQVhd8pP-Gg7_xM2PTEp92G-77tzHGnPKrwslxmAg")]
DEVICE_ID = "NULL"
BMG_SIGN  = "xEGRkZHZJbCH+27N+LBJxktf57OrioeTvwcAUumrFhQ="
GAMES={"1001":"Hunger Games","1002":"Sky War","1007":"Bow Spleef","1008":"Bed War (4v4v4v4)","1009":"Murder Mystery","1010":"Tnt Run","1011":"SnowBall Battle","1013":"Zombie Infecting","1014":"Jail Break","1015":"Treasure Hunter","1016":"PUBG","1017":"Hide And Seek","1018":"Egg War","1019":"Aliens Attack","1020":"Mini Town","1021":"Rainbow parkour","1022":"Capture The Flag","1023":"Build Battle","1024":"Gem Knight","1025":"Hero Tycoon 2","1026":"Tnt Tag","1027":"Sky Royale","1028":"Ultimate Fighting","1029":"Mega Walls","1030":"Snowman Defender","1031":"Ranchers","1032":"Blockman Strike (Lobby)","1033":"Blockman Strike","1036":"Ender Vs Slender","1037":"Hide And Seek 2 (Lobby)","1038":"Hide And Seek 2","1039":"Hide And Seek 2","1041":"Bird Simulator","1042":"Build And Shoot (Lobby)","1043":"Build And Shoot (Team Battle)","1044":"Build And Shoot (Solo Battle)","1045":"Build And Shoot (1v1)","1046":"Bed War (Lobby)","1047":"Realm City","1048":"Sky Block (Island)","1049":"Sky Block (Mining)","1050":"Sky Block (Product)","1051":"Walking Dead","1052":"Block Fort","1053":"Battle Royale","1054":"Lucky Block Sky War","1055":"WWE School Simulator","1056":"Angry Pets","1057":"Angry Pets","1058":"Lucky Blocks","1061":"Bed War (Solo)","1062":"Bed War (Double)","1063":"Bed War (Training)","1064":"Bullets Fly","1065":"Bed War (10v10)","1066":"Sky Block (Event)","1071":"Clan War","1100":"game room"}
ENGINE_VERSIONS={};_engine_fetched=False
saved_login=saved_pass=saved_device=None
SESSION_FILE='session.wzrd'

def md5(d):return hashlib.md5(d.encode()).hexdigest()
def rand_hex(l):return ''.join(random.choices('0123456789abcdef',k=l))
def enc_pass(p):
    key=RSA.import_key(PUB_KEY_PEM);cipher=PKCS1_v1_5.new(key)
    return base64.b64encode(cipher.encrypt(p.encode())).decode()
def pick_keys():return random.choice(KEY_PAIRS)
def _session_key():
    try:user=getpass.getuser()
    except Exception:user=''
    return hashlib.sha256((platform.node()+user+'NULL_SESSION_SALT_v1').encode('utf-8','ignore')).digest()[:32]
def _encrypt_session(payload):
    key=_session_key();nonce=get_random_bytes(12)
    cipher=AES.new(key,AES.MODE_GCM,nonce=nonce)
    ct,tag=cipher.encrypt_and_digest(payload)
    return 'enc:'+base64.b64encode(nonce+tag+ct).decode('ascii')
def _decrypt_session(s):
    raw=base64.b64decode(s[4:])
    nonce,tag,ct=raw[:12],raw[12:28],raw[28:]
    cipher=AES.new(_session_key(),AES.MODE_GCM,nonce=nonce)
    return cipher.decrypt_and_verify(ct,tag)
def fetch_device_list():
    try:
        r=requests.get('https://pastebin.com/raw/yYnpiH51',
                       headers={'User-Agent':'vse.taki.wizard','Host':'pastebin.com'},timeout=10)
        if r.status_code!=200:return []
        return re.findall(r'{"device":\s*"([^"]+)",\s*"signature":\s*"([^"]+)"}',r.text)
    except requests.RequestException:return []
def pick_random_device():
    devices=fetch_device_list()
    return random.choice(devices) if devices else (None,None)
def _sign(path,params=None,body=None,device=None,ak=None,sk=None):
    params=params or {};body=body or ''
    if ak is None or sk is None:ak,sk=pick_keys()
    n=rand_hex(32);t=str(int(time.time()))
    ps='&'.join(f'{k}={params[k]}'for k in sorted(params))
    first=md5(ak+path+n+t+ps+body+sk)
    return n,t,(md5(first+device) if device else first)
def to_json(o):return json.dumps(o,separators=(',',':'))

class Ctx:
    def __init__(self):
        self.s=requests.Session()
        self.token=None;self.uid=None;self.device=DEVICE_ID
    def req(self,method,path,params=None,body=None,auth=True,use_dev=False):
        params=params or {};bs=to_json(body) if body else None
        device=None
        if auth and not (method=='POST' and not use_dev and path=='/user/api/v4/account/login'):
            device=self.device
        ak,sk=pick_keys();n,t,s=_sign(path,params,bs or '',device,ak,sk)
        hdrs={'Host':'gw.sandboxol.com','os':'android','userdeviceid':self.device or '',
              'x-apikey':ak,'x-nonce':n,'x-time':t,'x-sign':s,'x-urlpath':path,
              'user-agent':'okhttp/4.12.0'}
        if auth:hdrs.update({'userid':self.uid or '','access-token':self.token or '',
                             'manufacturer':'NULL_2412DPC0AG','package_name_en':'com.sandboxol.blockymods',
                             'brand':'NULL','model':'NULL','devicemodel':'NULL'})
        if bs:hdrs['content-type']='application/json; charset=UTF-8'
        q='&'.join(f'{k}={v}'for k,v in sorted(params.items()))
        url=f'https://gw.sandboxol.com{path}{f"?{q}"if q else""}'
        for attempt in range(3):
            try:
                r=self.s.request(method,url,headers=hdrs,data=bs,timeout=15);break
            except requests.RequestException:
                if attempt==2:return None
                time.sleep(1)
        if r.status_code==401:return 401
        if r.status_code==403:return 403
        if r.status_code!=200:
            try:
                err=r.json()
                if err.get('code')==6 or (err.get('code')==100001 and err.get('message')=='sign expired'):
                    return 401
            except ValueError:pass
            return None
        try:return r.json()
        except ValueError:return None
ctx=Ctx()

def login_once(login_id,password,device_id=None):
    """Single login attempt (no retry)."""
    global DEVICE_ID,BMG_SIGN
    if password.startswith('eyJ'):
        if not login_id.isdigit():return None,None,'Login must be numeric for token.'
        if not device_id:return None,None,'Device ID required for token login.'
        old=(ctx.token,ctx.uid,ctx.device)
        ctx.token,ctx.uid,ctx.device=password,login_id,device_id
        test=ctx.req('GET','/friend/api/v2/friends/status',{'showBigParty':'1','targetId':224,'userId':224},auth=True)
        if test==401 or test is None or (isinstance(test,dict) and test.get('code')!=1):
            ctx.token,ctx.uid,ctx.device=old
            return None,None,'Invalid token/device.'
        return password,login_id,None
    if len(password)>16:return None,None,'Password too long (max 16).'
    dev,sgn=pick_random_device()
    if dev is None:
        dev,sgn=DEVICE_ID,BMG_SIGN
    ctx.device=dev;DEVICE_ID=dev;BMG_SIGN=sgn
    ak,sk=pick_keys();p=enc_pass(password)
    body=to_json({'account':login_id,'password':p,'tsvAccount':'','tsvPlatform':'','tsvToken':''})
    n,t,s=_sign('/user/api/v4/account/login',body=body,device=None,ak=ak,sk=sk)
    hdrs={'Host':'gw.sandboxol.com','bmg-device-id':ctx.device or '','bmg-sign':BMG_SIGN or '',
          'os':'android','apptype':'NULL-TOOL','x-apikey':ak,'x-nonce':n,'x-time':t,'x-sign':s,
          'manufacturer':'NULL_2412DPC0AG','package_name_en':'com.sandboxol.blockymods',
          'brand':'NULL','model':'NULL','devicemodel':'NULL',
          'x-urlpath':'/user/api/v4/account/login',
          'content-type':'application/json; charset=UTF-8','user-agent':'okhttp/4.12.0'}
    try:
        r=requests.post('https://gw.sandboxol.com/user/api/v4/account/login',
                        headers=hdrs,data=body,timeout=15)
    except requests.RequestException as e:return None,None,str(e)
    if r.status_code!=200:return None,None,f'HTTP {r.status_code}: {r.text[:120]}'
    try:d=r.json()
    except ValueError:return None,None,'Invalid JSON from server'
    if d.get('code')!=1:return None,None,f'Auth: {d.get("message")} (code {d.get("code")})'
    tok=d['data'].get('accessToken')
    if tok is None:return None,None,'2FA active (token null)'
    return tok,str(d['data']['userId']),None

def login(login_id,password,device_id=None,notify=None):
    """
    Login with automatic retry.
    `notify` is an optional callable(msg) — used by Telegram to update the user
    on each attempt. Pass None to run silently.
    """
    last_err=None
    for attempt in range(1, LOGIN_MAX_RETRIES+1):
        if notify:
            try:
                if attempt==1:
                    notify(f"🔄 Attempt {attempt}/{LOGIN_MAX_RETRIES}...")
                else:
                    notify(f"🔄 Attempt {attempt}/{LOGIN_MAX_RETRIES} (last: {last_err})...")
            except Exception:
                pass
        print(f"[LOGIN] Attempt {attempt}/{LOGIN_MAX_RETRIES} for {login_id}")
        t,uid,err = login_once(login_id,password,device_id)
        if t is not None:
            if attempt>1 and notify:
                try: notify(f"✅ Succeeded on attempt {attempt}")
                except Exception: pass
            return t,uid,None
        last_err = err
        print(f"[LOGIN] Attempt {attempt} failed: {err}")
        if attempt < LOGIN_MAX_RETRIES:
            time.sleep(LOGIN_RETRY_DELAY)
    return None,None,last_err

def save_session(login_id,password,device,token,uid,sign):
    data={'login':login_id,'password':password,'device':device,'token':token,
          'uid':uid,'timestamp':int(time.time()),'sign':sign}
    try:blob=_encrypt_session(json.dumps(data).encode('utf-8'))
    except Exception:return
    for path in (SESSION_FILE,str(pathlib.Path(os.path.expanduser('~'))/SESSION_FILE)):
        try:
            with open(path,'w')as f:f.write(blob);return
        except OSError:continue

def load_session():
    for path in (SESSION_FILE,str(pathlib.Path(os.path.expanduser('~'))/SESSION_FILE)):
        if not os.path.exists(path):continue
        try:
            with open(path,'r')as f:content=f.read().strip()
        except OSError:continue
        if not content:continue
        try:
            if content.startswith('{'):data=json.loads(content)
            elif content.startswith('enc:'):data=json.loads(_decrypt_session(content))
            else:continue
        except Exception:continue
        if not isinstance(data,dict):continue
        return (data.get('login'),data.get('password'),data.get('device'),
                data.get('token'),data.get('uid'),data.get('timestamp'),data.get('sign'))
    return None,None,None,None,None,None,None

def fetch_engine_versions():
    global ENGINE_VERSIONS,_engine_fetched
    if _engine_fetched:return
    try:
        resp=ctx.req('GET','/config/files/blockymods-official-check-version',auth=False)
        if not resp or resp.get('code')!=1:return
        url=resp.get('data',{}).get('apkUrl') or ''
        for eng,ver in re.findall(r'engine(\d+)-(\d+)',url):
            ENGINE_VERSIONS[eng]=ver
        _engine_fetched=True
    except Exception:pass

def _auth_game(type_id,user_id,target_id,game_version):
    params={'typeId':type_id,'userId':user_id,'targetId':target_id,'gameVersion':int(game_version)}
    a=ctx.req('GET','/game/api/v3/game/auth',params=params)
    if a in (401,403) or not isinstance(a,dict) or a.get('code')!=1:return None
    d=a.get('data')
    if not isinstance(d,dict):return None
    return d.get('token'),d.get('dispUrl'),d.get('region')

def _post_to_game_endpoint(endpoint,auth_data,body):
    try:
        token,disp,region=auth_data
    except (TypeError,ValueError):return None
    if not token or not disp:return None
    bs=to_json(body)
    try:
        h=disp.split('//')[1].split(':')[0]
    except (IndexError,AttributeError):return None
    ak,sk=pick_keys();n,t,s=_sign(endpoint,body=bs,device=ctx.device,ak=ak,sk=sk)
    hdrs={'Host':h,'x-shahe-uid':ctx.uid or '','x-shahe-token':token,'userId':ctx.uid or '',
          'x-apikey':ak,'x-nonce':n,'x-time':t,'x-sign':s,'x-urlpath':endpoint,
          'access-token':ctx.token or '','Content-Type':'application/json; charset=UTF-8',
          'User-Agent':'okhttp/4.12.0'}
    try:r=requests.post(disp+endpoint,headers=hdrs,data=bs,timeout=15)
    except requests.RequestException:return None
    if r.status_code==401:return 401
    if r.status_code==403:return 403
    if r.status_code!=200:return None
    try:return r.json()
    except ValueError:return None

def try_follow_for_game(type_id,tid,used_disps):
    eng1=ENGINE_VERSIONS.get('1','10113')
    try: eng1_int=int(eng1)
    except (TypeError,ValueError): eng1_int=10113
    auth=_auth_game(type_id,ctx.uid,tid,eng1_int)
    if auth is None:return None
    token,disp,region=auth
    if not token or not disp:return None
    if disp in used_disps:return None
    used_disps.add(disp)
    body={'userId':int(ctx.uid),'targetId':tid,'rid':region,'ever':eng1_int,'name':'null'}
    resp=_post_to_game_endpoint('/v1/follow',(token,disp,region),body)
    if resp in (401,403) or not isinstance(resp,dict) or resp.get('code')!=1:return None
    d=resp.get('data')
    if not isinstance(d,dict):return None
    gaddr=d.get('gaddr')
    if not gaddr:return None
    if ':' in gaddr:
        try:
            ip,port=gaddr.split(':');port=int(port)
        except (ValueError,AttributeError):
            return None
    else:
        ip=gaddr;port=14224
    gt=d.get('gameType','N/A')
    if isinstance(gt,str) and gt.startswith('g'):
        game_name=GAMES.get(gt[1:],gt)
    else:
        game_name=gt
    return ip,port,game_name

def h_spy_old(tid):
    try:
        res=try_follow_for_game('g1037',tid,set())
    except Exception:
        traceback.print_exc();res=None
    if res:
        ip,port,game_name=res
        return {'game':game_name,'server':f'{ip}:{port}'},None
    return None,'Player is not currently playing.'

def h_spy(tid):
    used=set();failed=set()
    def tg(gid):
        if not isinstance(gid,str) or gid in failed or gid=='g1100':return None
        cid=gid[1:] if gid.startswith('g') else gid
        if cid not in GAMES:return None
        try:
            r=try_follow_for_game(gid,tid,used)
        except Exception:
            traceback.print_exc();r=None
        if r:return {'game':r[2],'server':f'{r[0]}:{r[1]}'}
        failed.add(gid);return None
    def gn(gid,d=None):
        if isinstance(d,dict):
            name=d.get('gameName')
            if name:return name
        if isinstance(gid,str) and gid.startswith('g'):
            return GAMES.get(gid[1:],gid)
        return gid

    r=tg('g1037')
    if r:return r,None

    r1=ctx.req('GET',f'/friend/api/v3/friends/{tid}',params={'showBigParty':'1'})
    if r1 in (401,403):return r1,None
    if isinstance(r1,dict) and r1.get('code')==1:
        d=r1.get('data')
        if isinstance(d,dict) and d.get('gameId'):
            r=tg(d['gameId'])
            if r:return r,None

    r2=ctx.req('GET','/user/api/v1/users/bg-careers',params={'userId':str(tid)})
    if isinstance(r2,dict) and r2.get('code')==1:
        d=r2.get('data')
        if isinstance(d,dict):
            game=d.get('game')
            if isinstance(game,dict):
                gtm=game.get('gameTimeMap')
                if isinstance(gtm,dict):
                    for gid in sorted(gtm.keys(),key=lambda g:gtm[g] if isinstance(gtm[g],(int,float)) else 0,reverse=True):
                        r=tg(gid)
                        if r:return r,None

    r3=ctx.req('GET',f'/friend/api/v1/friends/{tid}/gaming',
               params={'showBigParty':'1','engine4Version':ENGINE_VERSIONS.get('4','40040')})
    if isinstance(r3,dict) and r3.get('code')==1:
        d=r3.get('data')
        if isinstance(d,dict) and d.get('gameId'):
            r=tg(d['gameId'])
            if r:return r,None
            return {'game':gn(d['gameId'],d),'server':None},None

    return None,'Player is not currently playing.'

# ======================== TELEGRAM ========================

LOGIN_STATE={}
CHAT_LOCKS={}

def _lock(chat_id):
    if chat_id not in CHAT_LOCKS:
        CHAT_LOCKS[chat_id] = threading.Lock()
    return CHAT_LOCKS[chat_id]

def _session_valid():
    if not (ctx.token and ctx.uid):
        return False
    try:
        test=ctx.req('GET','/friend/api/v2/friends/status',
                     {'showBigParty':'1','targetId':224,'userId':224},auth=True)
    except Exception:
        return False
    return isinstance(test,dict) and test.get('code')==1

def _commands_text():
    if ctx.token and ctx.uid and saved_login:
        head = (
            f"✅ Logged in\n"
            f"👤 Account : {saved_login}\n"
            f"🔑 Password: {saved_pass if saved_pass else '(unknown)'}\n"
            f"🆔 UID     : {ctx.uid}\n"
            f"📱 Device  : NULL\n\n"
        )
    else:
        head = "⚠️ No account logged in\n\n"
    return head + (
        "📋 Commands available:\n"
        "/login — log in to your account\n"
        "/w spy <id> [old] — check player's game\n"
        "/status — show current login\n"
        "/logout — clear saved session\n"
        "/help — this message"
    )

def _try_restore_session(chat_id=None):
    """Restore + validate + auto-relogin (with retry) saved session."""
    global saved_login, saved_pass, saved_device, DEVICE_ID, BMG_SIGN
    l,p,d,t,u,ts,s = load_session()
    if not (l and p):return None
    if d: ctx.device=d; DEVICE_ID=d
    if s: BMG_SIGN=s
    saved_login,saved_pass,saved_device=l,p,d
    if t and u:
        old=(ctx.token,ctx.uid)
        ctx.token,ctx.uid=t,str(u)
        try:
            test=ctx.req('GET','/friend/api/v2/friends/status',
                         {'showBigParty':'1','targetId':224,'userId':224},auth=True)
        except Exception:
            test=None
        if isinstance(test,dict) and test.get('code')==1:
            return (l,ctx.uid)
        ctx.token,ctx.uid=old

    # auto relogin with retries
    notify = None
    if chat_id is not None:
        def notify(msg):
            try: bot.send_message(chat_id, msg)
            except Exception: pass
    nt,nu,err = login(l, p, None, notify=notify)
    if nt:
        ctx.token=nt;ctx.uid=str(nu)
        save_session(l,p,ctx.device,nt,ctx.uid,BMG_SIGN)
        return (l,ctx.uid)
    return None

@bot.message_handler(commands=['start'])
def cmd_start(msg):
    chat_id = msg.chat.id
    print(f"[START] chat={chat_id}")
    try:
        bot.send_message(chat_id, "🤖 Bot is active now")
    except Exception as e:
        print(f"[START] first send failed: {e}"); return
    def follow_up():
        try:
            _try_restore_session(chat_id=chat_id)
        except Exception:
            print("[START] restore crashed:")
            traceback.print_exc()
        try:
            bot.send_message(chat_id, _commands_text())
        except Exception as e:
            print(f"[START] follow-up failed: {e}")
    threading.Thread(target=follow_up, daemon=True).start()

@bot.message_handler(commands=['help'])
def cmd_help(msg):
    try: bot.send_message(msg.chat.id, _commands_text())
    except Exception as e: print(f"[HELP] {e}")

@bot.message_handler(commands=['status'])
def cmd_status(msg):
    if ctx.token and ctx.uid:
        txt = (
            f"👤 Account : {saved_login or '?'}\n"
            f"🔑 Password: {saved_pass or '(unknown)'}\n"
            f"🆔 UID     : {ctx.uid}\n"
            f"📱 Device  : NULL"
        )
    else:
        txt = "❌ Not logged in. Use /login."
    bot.send_message(msg.chat.id, txt)

@bot.message_handler(commands=['logout'])
def cmd_logout(msg):
    global saved_login, saved_pass, saved_device
    for path in (SESSION_FILE, str(pathlib.Path(os.path.expanduser('~'))/SESSION_FILE)):
        try: os.remove(path)
        except OSError: pass
    ctx.token=None; ctx.uid=None; ctx.device=DEVICE_ID
    saved_login=saved_pass=saved_device=None
    LOGIN_STATE.pop(msg.chat.id, None)
    bot.send_message(msg.chat.id, "✅ Session cleared.")

@bot.message_handler(commands=['login'])
def cmd_login(msg):
    LOGIN_STATE[msg.chat.id]={'step':'login'}
    bot.send_message(msg.chat.id, "🔐 Send your ID/username (or /cancel):")

@bot.message_handler(commands=['cancel'])
def cmd_cancel(msg):
    if LOGIN_STATE.pop(msg.chat.id, None):
        bot.send_message(msg.chat.id, "❌ Login cancelled.")
    else:
        bot.send_message(msg.chat.id, "Nothing to cancel.")

@bot.message_handler(func=lambda m: m.chat.id in LOGIN_STATE, content_types=['text'])
def _login_step(msg):
    chat_id=msg.chat.id
    state=LOGIN_STATE[chat_id]
    text=(msg.text or '').strip()
    if not text: return
    if state['step']=='login':
        state['login']=text; state['step']='password'
        bot.send_message(chat_id, "🔑 Send your password (or token starting with eyJ):")
    elif state['step']=='password':
        state['password']=text
        if text.startswith('eyJ'):
            if not state['login'].isdigit():
                bot.send_message(chat_id, "❌ Token login needs numeric user ID. /login to retry.")
                LOGIN_STATE.pop(chat_id, None); return
            state['step']='device'
            bot.send_message(chat_id, "📱 Send your device ID:")
        else:
            _do_login(chat_id, state['login'], text, None)
    elif state['step']=='device':
        _do_login(chat_id, state['login'], state['password'], text)

def _do_login(chat_id, login_id, password, device):
    global saved_login, saved_pass, saved_device, DEVICE_ID
    LOGIN_STATE.pop(chat_id, None)
    def notify(msg):
        try: bot.send_message(chat_id, msg)
        except Exception: pass
    notify("🔄 Logging in...")

    t,uid,err = login(login_id, password, device, notify=notify)

    if t is None:
        notify(f"❌ Login failed after {LOGIN_MAX_RETRIES} attempts.\nLast error: {err}")
        return
    ctx.token=t; ctx.uid=str(uid)
    saved_login,saved_pass,saved_device=login_id,password,ctx.device
    if ctx.device: DEVICE_ID=ctx.device
    save_session(login_id,password,ctx.device,t,ctx.uid,BMG_SIGN)
    try: fetch_engine_versions()
    except Exception: pass
    notify(
        f"✅ Logged in\n"
        f"👤 Account : {login_id}\n"
        f"🔑 Password: {password}\n"
        f"🆔 UID     : {uid}\n"
        f"📱 Device  : NULL"
    )

@bot.message_handler(commands=['w'])
def cmd_w(msg):
    chat_id=msg.chat.id
    parts=msg.text.split()
    if len(parts)<3 or parts[1].lower()!='spy':
        bot.send_message(chat_id, "Usage: /w spy <id> [old]"); return
    try: tid=int(parts[2])
    except ValueError:
        bot.send_message(chat_id, "❌ ID must be a number"); return
    old = len(parts)>3 and parts[3].lower()=='old'
    threading.Thread(target=_run_spy, args=(chat_id,tid,old), daemon=True).start()

def _run_spy(chat_id,tid,old):
    with _lock(chat_id):
        try:
            bot.send_message(chat_id, f"🔍 Checking player {tid}...")
        except Exception as e:
            print(f"[SPY] send failed: {e}"); return

        # 1. Session check
        if not _session_valid():
            # 2. Auto relogin with retries
            if not (saved_login and saved_pass):
                l,p,d,t,u,ts,s=load_session()
                if l and p:
                    global saved_login, saved_pass, saved_device
                    saved_login,saved_pass=l,p
                    if d: ctx.device=d; DEVICE_ID=d
                    if s: BMG_SIGN=s
            if saved_login and saved_pass:
                def notify(m):
                    try: bot.send_message(chat_id, m)
                    except Exception: pass
                nt,nu,err=login(saved_login,saved_pass,None,notify=notify)
                if not nt:
                    bot.send_message(chat_id,
                        f"❌ Auto-relogin failed after {LOGIN_MAX_RETRIES} attempts.\n"
                        f"Last error: {err}\nSend /login to enter creds manually.")
                    return
                ctx.token=nt; ctx.uid=str(nu)
                save_session(saved_login,saved_pass,ctx.device,nt,ctx.uid,BMG_SIGN)
                bot.send_message(chat_id, "✅ Re-login OK. Running spy...")
            else:
                bot.send_message(chat_id, "⚠️ Not logged in. Send /login first, then retry /w spy <id>")
                return

        # 3. Run spy
        try:
            res = h_spy_old(tid) if old else h_spy(tid)
        except Exception as e:
            tb = traceback.format_exc()
            print(f"[SPY] player {tid} crashed:\n{tb}")
            bot.send_message(chat_id, f"❌ Error: {e}")
            return

        # 4. Handle 401 returned by API
        if isinstance(res, tuple) and len(res)==2 and res[0]==401:
            bot.send_message(chat_id, "🔄 Session expired during spy. Re-logging in...")
            if saved_login and saved_pass:
                def notify(m):
                    try: bot.send_message(chat_id, m)
                    except Exception: pass
                nt,nu,err=login(saved_login,saved_pass,None,notify=notify)
                if nt:
                    ctx.token=nt; ctx.uid=str(nu)
                    save_session(saved_login,saved_pass,ctx.device,nt,ctx.uid,BMG_SIGN)
                    try:
                        res = h_spy_old(tid) if old else h_spy(tid)
                    except Exception as e:
                        bot.send_message(chat_id, f"❌ Retry error: {e}")
                        return
                else:
                    bot.send_message(chat_id,
                        f"❌ Auto-relogin failed.\nLast error: {err}\nSend /login manually.")
                    return

        # 5. Format
        if not isinstance(res, tuple) or len(res)!=2:
            bot.send_message(chat_id, f"📊 Player {tid}: unexpected response"); return
        data,err=res
        if data==401:
            bot.send_message(chat_id, "🔐 Session expired. /login then retry."); return
        if data==403:
            bot.send_message(chat_id, "⛔ Access denied (403)."); return
        if data is None:
            bot.send_message(chat_id, f"📊 Player {tid}: {err or 'offline / no info'}"); return
        if not isinstance(data, dict):
            bot.send_message(chat_id, f"📊 Player {tid}: {data}"); return
        out=f"📊 Player {tid}\n🎮 Game: {data.get('game','?')}"
        if data.get('server'): out += f"\n🌐 Server: {data['server']}"
        bot.send_message(chat_id, out)

# ==================================================================
if __name__ == "__main__":
    print("[NULL] Starting...")
    try:
        bot.remove_webhook()
        print("[NULL] Webhook removed.")
    except Exception as e:
        print(f"[NULL] remove_webhook warning: {e}")
    try:
        me=bot.get_me()
        print(f"[NULL] Bot: @{me.username}  (id={me.id})")
    except Exception as e:
        print(f"[NULL] FATAL token/network: {e}")
        sys.exit(1)
    try:
        fetch_engine_versions()
        print(f"[NULL] Engine versions: {ENGINE_VERSIONS}")
    except Exception as e:
        print(f"[NULL] engine fetch error: {e}")
    print(f"[NULL] Login retries: {LOGIN_MAX_RETRIES} attempts, {LOGIN_RETRY_DELAY}s gap")
    print("[NULL] Polling... send /start in Telegram.")
    bot.infinity_polling(timeout=20, long_polling_timeout=20, skip_pending=True)
