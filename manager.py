import tkinter as tk
from tkinter import ttk, messagebox
import urllib.error
import os, json, pathlib, urllib.request, threading, queue, shutil, datetime, csv
# Windows Credential Manager, current user, local-machine persistence.
import ctypes
from ctypes import wintypes
CREDENTIAL_TARGET = 'SeApocalypse/SFXManager/ElevenLabs'
class Credential(ctypes.Structure):
    _fields_ = [('Flags', wintypes.DWORD), ('Type', wintypes.DWORD),
                ('TargetName', wintypes.LPWSTR), ('Comment', wintypes.LPWSTR),
                ('LastWritten', wintypes.FILETIME), ('CredentialBlobSize', wintypes.DWORD),
                ('CredentialBlob', ctypes.POINTER(ctypes.c_ubyte)), ('Persist', wintypes.DWORD),
                ('AttributeCount', wintypes.DWORD), ('Attributes', ctypes.c_void_p),
                ('TargetAlias', wintypes.LPWSTR), ('UserName', wintypes.LPWSTR)]
def credential_api():
    if os.name != 'nt': raise OSError('Windows에서만 지원됩니다.')
    a=ctypes.WinDLL('Advapi32', use_last_error=True)
    a.CredReadW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.POINTER(ctypes.POINTER(Credential))]
    a.CredReadW.restype=wintypes.BOOL
    a.CredWriteW.argtypes=[ctypes.POINTER(Credential),wintypes.DWORD]; a.CredWriteW.restype=wintypes.BOOL
    a.CredDeleteW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD]; a.CredDeleteW.restype=wintypes.BOOL
    a.CredFree.argtypes=[ctypes.c_void_p]; a.CredFree.restype=None
    return a
def read_key():
    a=credential_api(); ptr=ctypes.POINTER(Credential)()
    if not a.CredReadW(CREDENTIAL_TARGET,1,0,ctypes.byref(ptr)):
        if ctypes.get_last_error()==1168: return ''
        raise ctypes.WinError(ctypes.get_last_error())
    try: return ctypes.string_at(ptr.contents.CredentialBlob,ptr.contents.CredentialBlobSize).decode('utf-8')
    finally: a.CredFree(ptr)
def write_key(value):
    a=credential_api(); raw=value.encode('utf-8'); buf=(ctypes.c_ubyte*len(raw)).from_buffer_copy(raw)
    c=Credential(); c.Type=1; c.TargetName=CREDENTIAL_TARGET; c.CredentialBlobSize=len(raw); c.CredentialBlob=buf; c.Persist=2; c.UserName='ElevenLabs'
    if not a.CredWriteW(ctypes.byref(c),0): raise ctypes.WinError(ctypes.get_last_error())
def delete_key():
    a=credential_api()
    if not a.CredDeleteW(CREDENTIAL_TARGET,1,0) and ctypes.get_last_error()!=1168: raise ctypes.WinError(ctypes.get_last_error())

BASE=pathlib.Path(__file__).resolve().parent
DATA=BASE/'SFX_Source'; DATA.mkdir(exist_ok=True)
STATE=DATA/'state.json'
items={}
for line in (BASE/'catalog.txt').read_text(encoding='utf-8').splitlines():
    i,t,f,n,d,l,p,r=line.split('|'); items[i]=dict(id=i,title=t,folder=f,name=n,duration=float(d),loop=l=='1',prompt=p,reuse=r,influence=.3)
state=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {'edits':{},'records':[]}
for i,e in state['edits'].items():
    if i in items: items[i].update(e)
defaults = {"018":["저항 정답 입력 시 릴 감는 소리","A brief realistic fishing reel winding sound, one quick turn under load.","일반 저항 성공, 연속 저항 개별 및 최종 제압"],"029":["약점 타격 성공 시 물 터지는 소리","A single crisp bright burst of seawater erupting outward from a precise strike on a fish already in the water, fine scattered droplets, sharp attack and short sparkling decay.","초록·노랑·빨강 약점 및 최종 제압"],"032":["강한 약점 타격 보조 저음 (보류)","A compact rounded underwater pressure pulse, near-instant decay, no separate collision or drum hit.","사용자 승인 전 제작 및 적용 보류"],"033":["금속 파열 소리 (보류)","A thin metal fragment cracking once with a brief bright transient.","사용자 승인 전 제작 및 적용 보류"],"021":["체력 UI 탄피가 빠지는 소리","A single empty brass casing flicked free, crisp light metallic clink, tiny hollow resonance, no gunfire or repeated bouncing.","실제 HP 탄피 이탈 이벤트"],"019":["저항 입력 실패 알림음","A short muted hollow wooden knock, compact negative feedback, no snapping or buzzer.","오답, 시간 초과, 실패 후보"],"026":["약점이 나타나는 알림음","A single delicate brass ping, bright attack and quickly damped resonance, no melody.","모든 약점 노출"],"027":["약점 슬로우 모션 시작음","A brief smooth inward air suction descending into a soft hush, no explosion or music.","슬로우 모션 진입"],"006":["물고기가 미끼를 무는 소리","A fish suddenly tugging a floating bobber beneath calm seawater, one quick wet gulp and tiny surface disturbance.","입질, 물고기 걸림 후보"],"001":["찌를 던질 때 낚싯대 휘두르는 소리","A slender weathered wooden fishing rod whipping forward during a cast, quick natural swish and flexible wooden flick.","던지기, 당기기"],"003":["찌가 물에 떨어지는 소리","A small lightweight fishing float touching down on calm seawater, one soft plop and delicate droplets.","찌 착수 및 회수 후보"],"016":["물고기가 당기는 동안 낚싯줄 팽팽한 소리","Natural nylon fishing line held under steady tension by a struggling fish, subtle fiber friction and rod flex, no winding or snapping.","저항 및 장력"],"011":["연속 저항 시작 전 물거품 소리","A concentrated burst of underwater bubbles rising rapidly and breaking at the sea surface, quick onset and compact decay.","연속 저항 전조는 0.6초로 편집"],"012":["물고기가 헤엄칠 때 물살 소리","A fish swimming rapidly just beneath calm seawater, narrow rushing wake and fine ripples, smooth sustained movement.","방향별 저항 및 도주"],"013":["물고기가 몸부림칠 때 물장구 소리","A hooked fish struggling at the sea surface, irregular wet tail slaps, churning water and scattered droplets.","저항, 도약, 크기별 변형"],"015":["물고기가 다시 물에 떨어지는 소리","A heavy wet fish falling back into seawater, one dense water impact, broad splash and settling droplets.","착수, 보관 후보"],"046":["낚싯대에 금이 가는 소리","A slender weathered wooden rod bending under strain, fine wood fibers creaking and splitting while remaining intact.","내구도 감소 및 균열"],"047":["낚싯대가 부러지는 소리","A slender weathered wooden fishing rod snapping in two under tension, sharp dry crack and tiny splinters.","최종 파손"],"053":["물고기를 물 밖으로 들어 올리는 소리","A wet fish lifted vertically out of seawater, brief surface displacement, thin streams of draining water and droplets.","획득 및 물방울"],"054":["물고기 획득 성공 알림음","A restrained acoustic reward cue, soft wooden tap followed by warm damped brass tone, no fanfare.","획득, 보관 완료 후보"],"060":["잔잔한 바다 배경 소리","Continuous quiet open-sea ambience, gentle small waves and irregular water movement, stable intensity, seamless loop, no birds or music.","전체 바다 환경"],"062":["건물 벽에 파도가 부딪히는 소리","Gentle seawater lapping against weathered concrete, small irregular slaps, subtle bubbling and receding ripples, seamless loop.","건물 주변 위치 기반 루프"],"067":["뗏목 나무가 삐걱거리는 소리","Old wet wooden logs shifting under weight on a handmade raft, soft timber creaks and damp rope friction.","뗏목 하중 및 조종 시작"],"069":["뗏목 이동 중 물살 소리","A handmade wooden raft gliding steadily through calm seawater, soft displacement along logs and bow ripples, seamless loop.","이동 속도 연동"],"077":["메뉴 버튼 누르는 소리","A tiny tactile click from a worn mechanical button, soft dry contact and crisp short attack.","2D UI 클릭 및 선택"],"086":["물고기가 저항을 시작할 때 낚싯줄 당기는 소리","A fishing line being stretched increasingly tight by a fish pulling away underwater. Short rising nylon strain and subtle rod flex. No reel winding or snapping.","저항 방향 이동 시작"],"087":["저항 정답 입력 시 물고기가 멈추는 소리","A hooked fish moving rapidly through seawater is suddenly jerked to a halt by a taut fishing line. A strong, compact thump of sudden resistance, accompanied by a brief burst of displaced water and scattered droplets. The fish is already swimming in the water when stopped. Punchy onset, natural aquatic texture, rapid decay. No object falling into water or prolonged thrashing.","018과 동시 재생"]}
for i,a in state.get('custom_items',{}).items(): items[i]=a.copy()
for i,e in state['edits'].items():
    if i in items: items[i].update(e)
for i,(label,p,usage) in defaults.items():
    if i not in items: continue
    a=items[i]; a.update(title=label,reuse=usage)
    if not state.get('review_v110') and not any(r.get('id')==i and r.get('file') and (BASE/r['file']).is_file() for r in state['records']):
        a.update(prompt=p,influence=.35 if i in ('012','013','060','069') else .45 if i in ('029','032','033','021','019','026','006','011','046','047','087') else .4)
        state['edits'][i]={k:a[k] for k in ('prompt','influence','duration','loop')}
if not state.get('review_v110'):
    state['review_v110']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
for i in state.get('hidden_items',[]): items.pop(i,None)
if not state.get('reel_migration_v1'):
    for r in state['records']:
        if r['id']=='018' and pathlib.Path(r['file']).name=='SFX_018_Resistance_Hit_08.mp3' and (BASE/r['file']).is_file():
            for old in state['records']:
                if old['id']=='018' and old['status']=='승인': old['status']='보류'
            r['status']='승인'
            break
    state['reel_migration_v1']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Reviewed ungenerated items and explicit chat decisions, one-time migration.
review_rows=json.loads("[[\"001\",\"낚싯대를 휘둘러 찌를 던질 때\",0.7,0.4,false,\"A lightweight flexible wooden fishing rod flicked forward in a quick cast. A narrow natural air swish with a subtle flexible rod vibration. One clean motion, no impact or water sound.\"],[\"003\",\"던진 찌가 수면에 떨어질 때\",0.5,0.4,false,\"A tiny lightweight fishing float landing gently on still seawater. One soft rounded plop, a few delicate droplets, immediate decay. No large splash, suction or underwater bubbling.\"],[\"006\",\"물고기가 미끼를 무는 순간\",0.6,0.45,false,\"A sharp wet gulp as a fish suddenly pulls a small floating fishing bobber beneath calm seawater. Immediate suction, a compact surface pop and rapid decay. One distinct bite, isolated, no background waves.\"],[\"011\",\"연속 저항이 시작되기 직전 물거품\",0.6,0.45,false,\"A sudden concentrated rush of underwater bubbles rapidly rising and bursting at the sea surface. Quick rising intensity, distinct bubbly texture, compact ending. No heavy splash or background ocean.\"],[\"012\",\"물고기가 저항하며 헤엄칠 때\",2,0.35,true,\"A narrow continuous wake from a fish swimming just beneath the sea surface. Smooth rushing water and fine ripples, stable restrained intensity, seamless loop. No tail slaps or large splashes.\"],[\"013\",\"물고기가 수면에서 몸부림칠 때\",0.8,0.4,false,\"A hooked fish making one forceful tail slap against the sea surface. A compact wet slap with scattered droplets and short churning decay. No repeated thrashing, falling object or background waves.\"],[\"015\",\"물고기가 도약한 뒤 물에 다시 떨어질 때\",1,0.4,false,\"A wet fish landing back into seawater after a short leap. One solid water impact, outward splash and quickly settling droplets. Natural weight, no explosion or prolonged thrashing.\"],[\"016\",\"물고기가 당기는 동안 낚싯줄이 팽팽할 때\",2,0.35,true,\"A quiet continuous texture of taut nylon fishing line under steady strain, subtle fiber friction and gentle wooden rod flex. Stable restrained intensity, seamless loop, no sudden tug, winding or snapping.\"],[\"019\",\"저항 방향 입력에 실패했을 때\",0.5,0.45,false,\"A single muted, low-mid pitched wooden knock used as an incorrect action cue. Immediate soft impact, dry hollow texture, abrupt decay. No wood breaking, metallic ring, buzzer or reverb.\"],[\"026\",\"물고기에게 약점이 나타나는 순간\",0.5,0.5,false,\"A single bright, focused acoustic chime signaling an immediate opportunity to strike. Crisp rising attack, warm bell-like tone, very short damped decay. No melody, metallic clatter or long ringing.\"],[\"027\",\"약점 등장 후 슬로우 모션이 시작될 때\",0.6,0.4,false,\"A brief soft inward air sweep transitioning smoothly into quietness, suggesting a momentary slowing of time. Subtle descending texture, smooth decay, no bass hit, chime or cinematic boom.\"],[\"046\",\"낚싯대 내구도가 감소하며 금이 갈 때\",0.6,0.45,false,\"A thin weathered wooden fishing rod bending under sudden strain. One short restrained fiber crack and tight creak, the wood remains intact. Dry close-up sound, no complete break or falling debris.\"],[\"047\",\"낚싯대 내구도가 소진되어 부러질 때\",0.8,0.45,false,\"A slender weathered wooden fishing rod snapping completely in two under tension. One decisive dry wooden crack with tiny splinter sounds and abrupt release of strain. No explosion or heavy tree crash.\"],[\"053\",\"잡은 물고기를 수면 밖으로 들어 올릴 때\",1.2,0.4,false,\"A wet fish lifted upward out of calm seawater. A brief soft surface break followed by thin streams of draining water and a few falling droplets. No fish vocalization or heavy splash.\"],[\"054\",\"물고기 획득에 성공했을 때\",1,0.4,false,\"A restrained satisfying acoustic reward cue for a successful catch. A soft wooden accent followed by a warm, clear resolving brass-like tone. Brief and uplifting, no orchestral fanfare or long melody.\"],[\"060\",\"바다 위에 있을 때 들리는 기본 환경음\",10,0.3,true,\"Quiet open-sea surface ambience on a calm day. Gentle irregular small waves and soft water movement with stable low intensity. Seamless loop, no prominent individual splashes, birds, voices, wind gusts or music.\"],[\"062\",\"건물 주변에서 벽에 파도가 부딪힐 때\",5,0.35,true,\"Gentle seawater lapping against a weathered vertical concrete wall. Small irregular hollow water slaps, subtle bubbling and receding water along the wall. Quiet localized texture, seamless loop, no crashing surf or open-ocean background.\"],[\"077\",\"메뉴 버튼을 눌렀을 때\",0.5,0.45,false,\"A tiny soft mechanical button press with a rounded tactile click. One dry compact contact sound, almost instantaneous decay. No metallic ringing, electronic beep or secondary click.\"]]")
for i,label,duration,influence,loop_value,p in review_rows:
    if i not in items: continue
    items[i]['title']=label
    if not state.get('review_v112') and not any(r.get('id')==i and r.get('file') and (BASE/r['file']).is_file() for r in state['records']):
        e=dict(duration=duration,influence=influence,loop=loop_value,prompt=p)
        items[i].update(e)
        state['edits'][i]=e
if '021' in items:
    items['021'].update(title='물고기 체력 한 칸 감소 시 보조음',reuse='승인된 0.1초 편집본 필요. 원본은 보존하고 적용 보류.')
if not state.get('review_v112'):
    for r in state['records']:
        if r['id'] in ('032','033'): r['status']='보류'
    for r in state['records']:
        if r['id']=='018' and pathlib.Path(r['file']).name=='SFX_018_Resistance_Hit_08.mp3' and (BASE/r['file']).is_file():
            for old in state['records']:
                if old['id']=='018' and old['status']=='승인': old['status']='보류'
            r['status']='승인'
            break
    state['hidden_items']=sorted(set(state.get('hidden_items',[]))|{'032','033'})
    state['review_v112']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
for i in ('032','033'): items.pop(i,None)
# User-approved revised sound settings and size/distance variants.
if not state.get('review_v113'):
    revised=json.loads("[[\"019\",\"저항 방향 입력에 실패했을 때\",0.6,0.5,false,\"A fishing reel drag clicking rapidly as a hooked fish forcibly pulls fishing line off the spool. A short mechanical ratchet burst, sudden onset and abrupt stop. No reeling in, no buzzer.\"],[\"027\",\"약점 등장 후 슬로우 모션이 시작될 때\",1.5,0.45,false,\"An immersive reverse whoosh swelling inward toward a single focal point, with surrounding air collapsing into a deep muffled hush. Smooth descending pitch, atmospheric time dilation, soft fading tail. No impact or explosion.\"],[\"006\",\"물고기가 미끼를 무는 순간\",0.6,0.5,false,\"A fishing bobber suddenly jerks beneath the water surface, producing a sharp watery plunk and a tiny burst of droplets, immediately followed by a brief taut fishing line twang. Crisp, unmistakable fishing bite cue. No mouth sounds, swallowing or drinking.\"],[\"011\",\"연속 저항이 시작되기 직전\",0.6,0.5,false,\"A rapid cluster of underwater air bubbles continuously rising and bursting at the water surface, overlapping bubbling pops with increasing intensity. Compact bubbling burst, no single isolated bubble or large splash.\"],[\"013\",\"물고기가 수면에서 몸부림칠 때\",1.2,0.5,false,\"A live hooked fish thrashing vigorously in shallow water, its tail repeatedly beating the water into irregular wet splashes, churning ripples and scattered droplets. Natural field recording, water movement dominates, no hard surface contact.\"],[\"046\",\"낚싯대가 부러지기 직전 금이 갈 때\",0.7,0.55,false,\"A thin dry wooden stick slowly bent under pressure, producing several tiny sharp ticking cracks as individual wood fibers begin to split. The stick remains intact. Close dry Foley, discrete brittle crackles, no scraping, sawing or final snap.\"],[\"047\",\"낚싯대가 완전히 부러질 때\",0.5,0.55,false,\"A dry wooden stick forcefully snapped in half by bending it with both hands. One loud crisp woody snap with a brief brittle splinter crack, immediately ending in silence. No sawing, rubbing or falling debris.\"],[\"053\",\"잡은 물고기를 수면 밖으로 들어 올릴 때\",1,0.5,false,\"A wet fish being pulled upward through the water surface, a brief outward splash followed by water streaming off its body and falling back into the sea. Natural water movement, no suction, gulping or vocal sounds.\"]]")
    groups=json.loads("[[\"001\",[[\"짧은 거리로 찌를 던질 때\",0.5,0.45,false,\"A gentle short fishing rod flick through the air, light and soft, with a quick flexible whip.\"],[\"중간 거리로 찌를 던질 때\",0.6,0.45,false,\"A firm fishing rod casting swing through the air, a crisp accelerating whip and natural rod flex.\"],[\"긴 거리로 찌를 던질 때\",0.8,0.45,false,\"A powerful overhead fishing rod cast, fast accelerating air whip with a sharp flexible rod flick.\"],[\"찌가 날아가는 동안 릴에서 줄이 풀릴 때\",2,0.5,true,\"Fishing line rapidly paying out from an open spinning reel during a cast, smooth fine nylon hiss and light spool friction, steady seamless loop.\"]]],[\"012\",[[\"소형 물고기가 일반 이동할 때\",2,0.45,true,\"Light continuous surface ripples from a small fish swimming just beneath the water.\"],[\"소형 물고기가 급격히 이동할 때\",0.6,0.45,false,\"A tiny fish darting rapidly through shallow water, a quick narrow burst of rippling water.\"],[\"중형 물고기가 일반 이동할 때\",2,0.45,true,\"A steady flowing wake from a medium-sized fish swimming beneath the surface, audible rhythmic water displacement.\"],[\"중형 물고기가 급격히 이동할 때\",0.8,0.45,false,\"A medium-sized fish suddenly accelerating through water, a forceful rush of displaced water and scattered droplets.\"],[\"대형 이상 물고기가 일반 이동할 때\",3,0.45,true,\"A massive fish swimming just below the sea surface, deep broad rolling water displacement and a sustained powerful wake.\"],[\"대형 이상 물고기가 급격히 이동할 때\",1.2,0.45,false,\"A massive fish surging forward beneath the sea surface, a powerful broad rush of displaced seawater and turbulent foam.\"]]],[\"015\",[[\"소형 물고기가 다시 물에 떨어질 때\",0.5,0.5,false,\"A tiny fish landing back into calm water, a light bright plip and a few fine droplets.\"],[\"중형 물고기가 다시 물에 떨어질 때\",0.8,0.5,false,\"A medium fish landing sideways into seawater, a rounded wet splash and short scattered droplets.\"],[\"대형 물고기가 다시 물에 떨어질 때\",1.2,0.5,false,\"A large heavy fish falling back into the sea, a solid broad splash and turbulent water.\"],[\"초대형 물고기가 다시 물에 떨어질 때\",2,0.5,false,\"An enormous fish crashing back into the ocean, powerful water displacement, broad spray and rolling foam.\"],[\"거대형 물고기가 다시 물에 떨어질 때\",3,0.5,false,\"A colossal marine creature falling into the ocean, deep massive water impact and a wide surge of seawater.\"]]],[\"054\",[[\"소형 물고기 획득 성공 시\",0.6,0.45,false,\"A tiny cheerful two-note ta-da reward jingle, cute bright marimba, quick and playful.\"],[\"중형 물고기 획득 성공 시\",0.8,0.45,false,\"A cheerful two-note ta-da reward jingle, warm marimba and a soft bell accent, playful and satisfying.\"],[\"대형 물고기 획득 성공 시\",1,0.45,false,\"A punchy cheerful ta-da reward jingle, rounded playful brass and bright mallet accents, cute and triumphant.\"],[\"초대형 물고기 획득 성공 시\",1.2,0.45,false,\"A fuller cheerful ta-da reward jingle, playful warm brass harmony and sparkling bells, compact and adorable.\"],[\"거대형 물고기 획득 성공 시\",1.4,0.45,false,\"A rich playful ta-da reward jingle with layered rounded brass and bright sparkling mallets, joyful and cute.\"]]]]")
    custom=state.setdefault('custom_items',{})
    for i,label,d,f,l,p in revised:
        if i not in items: continue
        a=items[i]
        a.update(title=label,duration=d,influence=f,loop=l,prompt=p)
        custom[i]=a.copy()
        state['edits'][i]={k:a[k] for k in ('prompt','duration','influence','loop')}
    occupied=set(items)|set(custom)|set(state.get('hidden_items',[]))|{r['id'] for r in state['records']}
    for parent,variants_new in groups:
        if parent not in items: continue
        original=items[parent].copy()
        for index,(label,d,f,l,p) in enumerate(variants_new):
            i=next(f'{n:03d}' for n in range(100,1000) if f'{n:03d}' not in occupied)
            occupied.add(i)
            a=dict(original,id=i,title=label,name=original['name']+'_V'+str(index+1),duration=d,influence=f,loop=l,prompt=p,reuse=label)
            custom[i]=a.copy()
            items[i]=a
        state.setdefault('hidden_items',[]).append(parent)
        items.pop(parent,None)
    state['review_v113']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Preserve reviewed titles after earlier migrations on subsequent launches.
if state.get('review_v113'):
    for i in ('019','027','006','011','013','046','047','053'):
        if i in items and i in state.get('custom_items',{}):
            items[i]['title']=state['custom_items'][i]['title']
# Reviewed generation settings; retain all previous audio and approval records.
if not state.get('review_v114'):
    for i,d,f,l,p in json.loads("[[\"027\",1.5,0.5,false,\"A clean cinematic action focus transition. A fast inward rush of air smoothly narrows into a clear focused hush, with a subtle warm low-frequency pulse. Heroic, controlled and energetic. No horror drone, ominous tone or impact.\"],[\"016\",2,0.5,true,\"Close-up recording of a spinning fishing reel drag slipping gently under steady load. Soft continuous fine mechanical ticks with subtle changes in speed. Quiet and realistic, seamless loop.\"],[\"011\",0.6,0.6,false,\"Rapid continuous underwater bubbling. Many small overlapping air bubbles gurgle and pop in quick succession from beginning to end, like a stream of air escaping underwater. Dense bubbling throughout the entire clip.\"],[\"013\",2,0.55,false,\"A live fish struggling continuously at the water surface. Five rapid irregular bursts of churning water as its tail sweeps back and forth. Wet rushing splashes continue throughout the recording, with overlapping ripples and scattered droplets.\"],[\"046\",0.8,0.6,false,\"Close-up Foley of a solid wooden dowel bent almost to breaking point. A short strained woody crunch followed by two deep brittle fiber cracks. The wood is about to give way but remains intact.\"],[\"047\",0.5,0.65,false,\"A solid wooden dowel suddenly breaking cleanly in half under bending force. One decisive loud woody crack with a dense crunchy fracture transient. Immediate silence after the break.\"],[\"053\",1.2,0.55,false,\"Water draining off a wet object held above the sea. Several thin streams of water rapidly trickle down, becoming scattered falling droplets and fading away. Gentle natural draining texture, no initial splash or impact.\"],[\"100\",0.5,0.5,false,\"A person gently swinging a lightweight fishing rod forward with a relaxed wrist motion. Soft broad airy swish, natural movement, rounded attack and quiet decay.\"],[\"103\",2,0.45,true,\"Very quiet fishing line smoothly slipping off an open spinning reel. Fine soft nylon friction, gentle steady texture, low intensity, seamless loop.\"],[\"104\",2,0.55,true,\"Four light rhythmic swishes of water as a small fish swims rapidly along the surface. Each tail stroke produces a soft narrow rushing splash. Seamless rhythmic loop.\"],[\"105\",1,0.55,false,\"Five quick successive watery swishes from a small fish rapidly darting along the surface. Light narrow bursts of displaced water.\"],[\"106\",2,0.55,true,\"Four distinct rhythmic strokes of rushing water from a medium fish swimming at the surface. Rounded wet swishes with moderate water displacement. Seamless loop.\"],[\"107\",1.2,0.55,false,\"Five rapid powerful watery swishes from a medium fish accelerating along the surface. Each stroke pushes a distinct burst of water sideways.\"],[\"108\",2.5,0.55,true,\"Three broad powerful rhythmic sweeps of seawater from a large fish swimming along the surface. Heavy rolling water displacement with each tail stroke. Seamless loop.\"],[\"109\",1.5,0.55,false,\"Five forceful successive surges of seawater as a large fish accelerates at the surface. Broad heavy rushing swishes with turbulent trailing water.\"],[\"115\",0.5,0.55,false,\"A cute modern game reward sound. A tiny rounded tactile pop followed by a bright soft sparkle. Playful and satisfying, non-musical, no piano or melody.\"],[\"116\",0.7,0.55,false,\"A satisfying modern game reward effect with two rounded popping accents and a short luminous shimmer. Cute, clean and polished, no musical instruments.\"],[\"117\",0.9,0.55,false,\"A punchy modern game achievement sound, a rounded celebratory burst followed by a bright expanding sparkle. Compact, charming and energetic, non-musical.\"],[\"118\",1.1,0.55,false,\"A rich premium game reward effect. A soft powerful celebratory burst expands into layered bright shimmering particles. Joyful, polished and playful, no fanfare or melody.\"],[\"119\",1.4,0.55,false,\"An exceptional rare-item reward sound for a modern stylized game. A satisfying rounded impact blooms into a wide radiant cascade of sparkling textures. Magical, cute and prestigious, no orchestral music or instruments.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e)
        state['edits'][i]=e
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['review_v114']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Listening review v115. No audio generation or file deletion.
if not state.get('review_v115'):
    custom=state.setdefault('custom_items',{})
    for src,dst,basename in [('106','108','SFX_106_Fish_Water_Rush_V3_Loop_01.mp3'),('107','109','SFX_107_Fish_Water_Rush_V4_01.mp3')]:
        selected_record=next((r for r in state['records'] if r['id']==src and pathlib.Path(r['file']).name==basename and (BASE/r['file']).is_file()),None)
        if selected_record and dst in items:
            for r in state['records']:
                if r['id']==dst and r['status']=='승인': r['status']='검수 대기'
            selected_record['id']=dst
            selected_record['status']='승인'
            # Keep original file and historical generation settings.
    for i,d,f,l,p in json.loads("[[\"027\",0.65,0.65,false,\"A compact cinematic action emphasis hit: a tight muted low drum pulse with a short bright metallic resonance that resolves instantly. Confident, focused, clean. No air, wind, sweep, hiss, horror or drone.\"],[\"016\",2,0.6,true,\"A taut nylon cord held under constant strong tension, faint sustained elastic resonance with subtle irregular fiber strain, nearly stationary texture. No reel, ratchet, ticking, winding or repeated attacks. Seamless loop.\"],[\"011\",0.5,0.7,false,\"A sudden aggressive cluster of thick underwater bubbles, rapid overlapping burbling from the first instant, forceful compact bubbling burst that cuts off sharply. No isolated pop.\"],[\"013\",1.4,0.65,false,\"Close recording of one hooked trout at the surface of a quiet pond. Two quick wet tail slaps, a brief quiet gap, then one uneven smaller tail slap. Individual short splashes separated by silence. No flowing water, waterfall, surf or continuous roar.\"],[\"047\",0.5,0.75,false,\"Dry hardwood branch snapped sharply across the grain by two hands. A single abrupt loud brittle wooden fracture, sharp crack and tiny splinters, then silence. No mechanical movement, pedal, creak or rubbing.\"],[\"104\",2,0.55,true,\"One small fish swimming near the surface, irregular light sideways water strokes, two close swishes then a short gap and a softer swish. Natural varying strength and timing, quiet water between strokes, seamless loop.\"],[\"106\",2,0.6,true,\"One medium fish swimming near the surface, uneven distinct sideways water strokes, a pair of moderately strong wet swishes then a pause and a softer stroke. Quiet gaps, natural changing rhythm, seamless loop.\"],[\"107\",1.2,0.6,false,\"One medium fish suddenly darting sideways at the surface, three uneven quick wet strokes, first strong then two lighter, distinct gaps and short decay. No falling object or continuous water flow.\"],[\"110\",0.7,0.65,false,\"A small but substantial fish lands broadside on a calm pond after jumping. A clearly audible punchy wet body slap, compact outward splash and droplets, short decay. Not a tiny plip or coin.\"],[\"111\",0.9,0.65,false,\"A medium fish lands broadside after jumping, a strong rounded wet body slap and outward splash, scattered droplets, short settling ripples.\"],[\"112\",1.2,0.65,false,\"A heavy large fish lands broadside in the sea after a leap, a forceful low wet impact and wide outward spray, short turbulent decay.\"],[\"113\",1.7,0.65,false,\"A very large fish crashes broadside into seawater after jumping, dense powerful wet impact, broad displaced water and heavy scattered spray, then settling ripples.\"],[\"114\",2.2,0.65,false,\"A massive fish lands broadside in the ocean, deep forceful water impact with a wide burst of spray and rolling displaced water that quickly subsides. No explosion or waterfall.\"],[\"115\",0.55,0.6,false,\"A clean modern game catch confirmation, a short warm two-tone electronic UI accent with a soft rounded attack and immediate resolution. Understated, fresh, no piano, bells, sparkle or fanfare.\"],[\"116\",0.7000000000000001,0.6,false,\"A clean modern game catch confirmation, a warm rounded two-tone electronic accent with a slightly fuller resolving tone. Compact, understated, no piano, bells or fanfare.\"],[\"117\",0.8500000000000001,0.6,false,\"A modern game reward confirmation, a confident warm electronic chord accent with a compact rising resolution and clean decay. No melody, orchestral instruments or glitter.\"],[\"118\",1,0.6,false,\"A premium modern game reward confirmation, a warm layered electronic chord with a satisfying compact upward resolution, restrained and clean. No fanfare or piano.\"],[\"119\",1.15,0.6,false,\"A rare catch confirmation, a full warm electronic harmonic accent with a short uplifting resolution and controlled decay. Refined and satisfying, no orchestral fanfare, piano or sparkle.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e)
        state['edits'][i]=e
        if i in custom: custom[i].update(e)
    occupied=set(items)|set(custom)|set(state.get('hidden_items',[]))|{r['id'] for r in state['records']}
    if '053' in items:
        i=next(f'{n:03d}' for n in range(120,1000) if f'{n:03d}' not in occupied)
        a=dict(items['053'],id=i,title='수면 밖으로 들어 올린 물고기가 퍼덕일 때',name='Fish_Air_Flutter',duration=1.2,influence=.6,loop=False,prompt='One wet fish suspended in the air wriggling rapidly. Irregular soft fleshy fin flutter and wet body flex, two short bursts with a pause, tiny droplets. No surface contact, water splash or flowing water.',reuse='053 물 빠지는 소리와 별도로 재생')
        custom[i]=a.copy(); items[i]=a; occupied.add(i)
    if '046' in items:
        for n in (2,3):
            i=next(f'{j:03d}' for j in range(120,1000) if f'{j:03d}' not in occupied)
            a=dict(items['046'],id=i,title='낚싯대가 부러지기 직전 금이 갈 때 (변형 '+str(n)+')',name='Rod_Crack_Alt'+str(n),reuse='046과 무작위 교대 재생')
            custom[i]=a.copy(); items[i]=a; occupied.add(i)
    state['review_v115']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v116: approved routing and experimental prompts, preserve original files.
if not state.get('review_v116'):
    custom=state.setdefault('custom_items',{})
    def find_review_record(i,name):
        return next((r for r in state['records'] if r['id']==i and pathlib.Path(r['file']).name==name and (BASE/r['file']).is_file()),None)
    a=find_review_record('113','SFX_113_Fish_Landing_V4_01.mp3')
    b=find_review_record('114','SFX_114_Fish_Landing_V5_01.mp3')
    c=find_review_record('121','SFX_121_Rod_Crack_Alt2_01.mp3')
    t=find_review_record('016','SFX_016_Line_Tension_Loop_04.mp3')
    if a and b:
        a['id']='114'; b['id']='113'; a['status']=b['status']='승인'
    if c:
        for r in state['records']:
            if r['id']=='047' and r['status']=='승인': r['status']='검수 대기'
        c['id']='047'; c['status']='승인'
        state.setdefault('hidden_items',[]).append('121'); items.pop('121',None)
    if t:
        for r in state['records']:
            if r['id']=='016' and r['status']=='승인': r['status']='검수 대기'
        t['status']='승인'
    if '016' in items:
        items['016']['reuse']='최신 승인 음원 짧게 비반복 재생, 반복 루프 금지'
        custom['016']=items['016'].copy()
    for i,d,f,l,p in json.loads("[[\"027\",0.8,0.65,false,\"A short tape-speed slowdown effect: a clear pitched electronic tone rapidly bends downward and stretches, then settles into silence. Clean action-game time manipulation, no wind or impact.\"],[\"011\",0.5,0.7,false,\"A close recording of a sudden burst of air released through submerged tubing, a dense rapid guttural blub-blub-blub, abruptly cut off.\"],[\"013\",1.2,0.65,false,\"Close Foley of a single wet fish wriggling at the surface of still water: two brief sideways sweeps of water separated by quiet, then a smaller third sweep. Only water and soft wet movement.\"],[\"046\",0.7,0.7,false,\"A dry branch slowly bending until its wood fibers split longitudinally, a distinct short tearing woody crack, then silence. The branch remains connected.\"],[\"104\",1.5,0.6,false,\"A small fish swimming sideways through still shallow water, three uneven short watery strokes, with quiet gaps and changing strength.\"],[\"106\",1.8,0.6,false,\"A medium fish swimming sideways through still water, three uneven wet swishes of moderate strength, separated by quiet gaps.\"],[\"107\",1.2,0.6,false,\"A medium fish darts sideways through still water, two strong short watery sweeps and a softer third, irregular gaps.\"],[\"110\",0.8,0.65,false,\"A small fish returning to water after a jump, a substantial wet body splash with a compact outward surge and droplets.\"],[\"111\",1,0.65,false,\"A medium fish returning to water after a jump, a firm broad wet body splash and outward surge.\"],[\"112\",1.3,0.65,false,\"A large fish returning to water after a jump, a heavy broad wet body splash and a short surge of displaced water.\"],[\"115\",0.6,0.6,false,\"A restrained tactile survival-game confirmation: a soft wooden tap and a quiet warm resolving tonal accent, intimate and understated.\"],[\"116\",0.75,0.6,false,\"A restrained survival-game catch confirmation: a rounded wooden tap and a warm low tonal resolution, intimate and understated.\"],[\"117\",0.8999999999999999,0.6,false,\"A satisfying survival-game catch confirmation: a firm wooden accent and a warm brief harmonic resolution, grounded and restrained.\"],[\"118\",1.0499999999999998,0.6,false,\"A substantial survival-game catch confirmation: a deep rounded wooden accent and a fuller warm harmonic resolution, no celebration fanfare.\"],[\"119\",1.2,0.6,false,\"A rare survival-game catch confirmation: a deep tactile accent and a rich but restrained warm harmonic resolution, conveying relief and achievement.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e); state['edits'][i]=e
        if i in custom: custom[i].update(e)
    state['review_v116']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
if state.get('review_v116') and '016' in items:
    items['016']['reuse']='최신 승인 음원 짧게 비반복 재생, 반복 루프 금지'
# v117: preserve liked slowdown character, warning timing, dry raft Foley.
if not state.get('review_v117'):
    for i,d,f,l,p in json.loads("[[\"027\",1.5,0.65,false,\"A tape-speed slowdown effect: a clear pitched electronic tone bends downward and stretches gradually over the entire clip, lingering in the slowed low register before settling into silence. Clean action-game time manipulation, no wind or impact.\"],[\"011\",0.6,0.7,false,\"A forceful compact underwater bubbling warning. Several large overlapping deep gurgles, buh-luh-luh-luh, erupt immediately and grow more urgent across the entire six-tenths of a second, ending sharply at peak intensity. Continuous clustered boiling-like bubbles, not a single pop, no splash, no machinery.\"],[\"120\",1.2,0.65,false,\"A single fish flopping on dry rough wooden raft planks. Irregular soft fleshy body thuds and rapid fin flutter against the boards, two short bursts separated by a pause. Dry close Foley, no water sounds, no splashes, no dripping.\"],[\"115\",0.65,0.55,false,\"A quiet moment of relief after surviving a difficult task, a single warm muted plucked string note resolving softly, intimate and earthy, no UI beep or fanfare.\"],[\"116\",0.8,0.55,false,\"A restrained warm acoustic two-note resolution, conveying relief at securing food, soft muted strings, no bright chime or fanfare.\"],[\"117\",0.95,0.55,false,\"A grounded survival-game success cue, a brief warm low acoustic string harmony resolving with quiet confidence, no percussion or fanfare.\"],[\"118\",1.1,0.55,false,\"A brief expressive low acoustic string harmony, conveying earned relief after a hard struggle, fuller resonance but restrained, no triumphant fanfare.\"],[\"119\",1.25,0.55,false,\"A deeply satisfying brief warm acoustic string resolution, earned relief after a dangerous struggle, rich low resonance, intimate and restrained, no orchestral fanfare or bright chimes.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e); state['edits'][i]=e
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    if '120' in items:
        items['120'].update(title='뗏목 위에서 물고기가 파닥거릴 때',reuse='뗏목 위 물고기 몸부림, 053과 별도')
        state.setdefault('custom_items',{})['120']=items['120'].copy()
    state['review_v117']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v118: consistent reward family and separate raft contact / ongoing movement.
if not state.get('review_v118'):
    custom=state.setdefault('custom_items',{})
    for i,d,f,l,p in json.loads("[[\"011\",0.6,0.7,false,\"A forceful compact underwater bubbling warning. A dense barrage of many rapid overlapping deep bubble bursts, buh-luh-luh-luh-luh-luh, with numerous distinct small bubble pops layered over the deep gurgles throughout the entire six-tenths of a second. Immediate onset, increasing urgency, sharp ending at peak intensity. No single isolated pop, splash or machinery.\"],[\"115\",0.8,0.65,false,\"A grounded post-apocalyptic survival game catch confirmation. The same two-note rising motif played on a muted nylon-string acoustic guitar, warm dry intimate recording, short natural decay, quiet earned relief. No bells, electronic UI tones, piano, percussion or fanfare. Very soft single guitar voice, lightest attack.\"],[\"116\",0.9500000000000001,0.65,false,\"A grounded post-apocalyptic survival game catch confirmation. The same two-note rising motif played on a muted nylon-string acoustic guitar, warm dry intimate recording, short natural decay, quiet earned relief. No bells, electronic UI tones, piano, percussion or fanfare. Same single guitar voice, slightly firmer attack and longer resonance.\"],[\"117\",1.1,0.65,false,\"A grounded post-apocalyptic survival game catch confirmation. The same two-note rising motif played on a muted nylon-string acoustic guitar, warm dry intimate recording, short natural decay, quiet earned relief. No bells, electronic UI tones, piano, percussion or fanfare. Same guitar motif, fuller attack and subtle octave doubling.\"],[\"118\",1.25,0.65,false,\"A grounded post-apocalyptic survival game catch confirmation. The same two-note rising motif played on a muted nylon-string acoustic guitar, warm dry intimate recording, short natural decay, quiet earned relief. No bells, electronic UI tones, piano, percussion or fanfare. Same guitar motif, stronger octave doubling and fuller resonance.\"],[\"119\",1.4,0.65,false,\"A grounded post-apocalyptic survival game catch confirmation. The same two-note rising motif played on a muted nylon-string acoustic guitar, warm dry intimate recording, short natural decay, quiet earned relief. No bells, electronic UI tones, piano, percussion or fanfare. Same guitar motif, strongest warm octave doubling and longest natural resonance.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e); state['edits'][i]=e
        if i in custom: custom[i].update(e)
    if '120' in items:
        items['120'].update(title='물고기를 처음 뗏목 위에 올렸을 때',reuse='뗏목 최초 접촉 시 1회, 기존 음원 유지')
        custom['120']=items['120'].copy()
        occupied=set(items)|set(custom)|set(state.get('hidden_items',[]))|{r['id'] for r in state['records']}
        i=next(f'{n:03d}' for n in range(123,1000) if f'{n:03d}' not in occupied)
        a=dict(items['120'],id=i,title='보관하지 않은 물고기가 뗏목 위에서 계속 파닥거릴 때',name='Fish_Raft_Flop_Loop',duration=3.0,influence=.65,loop=True,prompt='A single fish already lying on dry rough wooden raft planks, repeatedly flopping in place. Rapid irregular soft fleshy body taps and fin flutter in several uneven clusters, brief quiet gaps, varying strength. No initial landing impact, no water, splashes, dripping, wood cracking or rhythmic machinery. Seamless quiet loop boundary.',reuse='최초 접촉음 120 이후, 물고기 보관 완료까지 불규칙 반복, 보관 시 정지')
        custom[i]=a.copy(); items[i]=a
    state['review_v118']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v119: dense bubbles, brisk bittersweet rewards, two approved landing variants.
if not state.get('review_v119'):
    for i,d,f,l,p in json.loads("[[\"011\",0.6,0.7,false,\"Dozens of small and medium air bubbles rapidly bubbling and bursting together at the water surface. A dense continuous fast bubbling sound, blubblubblubblubblub, from the first instant to the end. Many overlapping bubble bursts with virtually no gaps.\"],[\"118\",1.25,0.65,false,\"A grounded post-apocalyptic survival game catch confirmation. Two quick rising notes on muted nylon-string acoustic guitar, brisk light articulation, warm dry intimate recording, bittersweet harmony with an uplifting finish. No bells, electronic UI tones, piano, percussion or fanfare. Fuller guitar harmony, lively upward motion, never descending or slowing.\"],[\"119\",1.4,0.65,false,\"A grounded post-apocalyptic survival game catch confirmation. Two quick rising notes on muted nylon-string acoustic guitar, brisk light articulation, warm dry intimate recording, bittersweet harmony with an uplifting finish. No bells, electronic UI tones, piano, percussion or fanfare. Richest layered guitar harmony, lively upward motion and satisfying bittersweet resolution, never descending or slowing.\"],[\"123\",3,0.65,true,\"A live fish lying on a wooden deck, repeatedly flopping its soft body from side to side. Irregular soft fleshy flaps and gentle dull body slaps against the floor. Several quick flops, a pause, then more flopping. Natural animal movement. No metallic clicks, mechanical sounds, weapons or water.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e); state['edits'][i]=e
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    if '120' in items:
        items['120']['reuse']='뗏목 최초 접촉 시 승인된 03, 04 중 하나를 동일 확률로 무작위 재생'
        state.setdefault('custom_items',{})['120']=items['120'].copy()
        for r in state['records']:
            if r['id']=='120' and pathlib.Path(r['file']).name in ('SFX_120_Fish_Air_Flutter_03.mp3','SFX_120_Fish_Air_Flutter_04.mp3') and (BASE/r['file']).is_file():
                r['status']='승인'
    state['review_v119']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v120: short guitar rewards and deck impact Foley based on documented wet-cloth techniques.
if not state.get('review_v120'):
    for i,d,f,l,p in json.loads("[[\"118\",0.8,0.65,false,\"A brief upbeat yet bittersweet survival game success cue. Two brisk ascending notes strummed on a muted steel-string acoustic guitar, audible finger and fret texture, compact warm chord accent, immediately damped strings. No harp, arpeggio, piano, bells or lingering resonance.\"],[\"119\",0.9,0.65,false,\"A brief upbeat yet bittersweet survival game success cue. Two brisk ascending notes strummed on a muted steel-string acoustic guitar, audible finger and fret texture, a fuller warm chord accent, immediately damped strings. No harp, arpeggio, piano, bells or lingering resonance.\"],[\"123\",3,0.65,true,\"Close Foley of a freshly caught fish violently writhing on a wooden boat deck. Its whole body bends and repeatedly smacks flat against the boards, like a damp folded washcloth slapped rapidly against a hard surface. Sharp broad fleshy slaps alternating with heavier body thuds, frantic uneven bursts and short pauses. No standing water or splashes.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e); state['edits'][i]=e
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['review_v120']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v121: stationary fish body contact and short chord-based rewards.
if not state.get('review_v121'):
    for i,d,f,l,p in json.loads("[[\"118\",0.65,0.65,false,\"A compact bittersweet acoustic game reward sting, a brisk pair of warm muted guitar chord strums with a lightly syncopated rhythm, bright attack and immediate stop. A small moment of earned joy in a lonely world.\"],[\"119\",0.75,0.65,false,\"A compact bittersweet acoustic game reward sting, a brisk pair of warm muted guitar chord strums with a lightly syncopated rhythm, fuller second chord with a hopeful suspended harmony, bright attack and immediate stop. A small moment of earned joy in a lonely world.\"],[\"123\",2.5,0.7,false,\"Extreme close-up of one freshly caught fish lying in one spot, twisting its slippery body sideways and flicking its tail against the surface. Rapid sticky fleshy slaps in uneven clusters: flap-flapflap, pause, flapflap-flap. Light squelchy skin contact, no heavy thuds, footsteps, running, shoes, splashing or mechanical clicks.\"]]"):
        if i not in items: continue
        e=dict(duration=d,influence=f,loop=l,prompt=p)
        items[i].update(e); state['edits'][i]=e
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    if '123' in items:
        items['123']['reuse']='120 이후 보관 완료까지 짧은 비루프 몸부림 클립을 불규칙 간격으로 반복, 보관 시 정지'
        state.setdefault('custom_items',{})['123']=items['123'].copy()
    state['review_v121']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v122: fish market group thrashing; preserve all existing audio.
if not state.get('review_v122') and '123' in items:
    e=dict(duration=2.5,influence=0.7,loop=False,prompt="Several live fish thrashing together on a fish market sorting table, out of water. Dense, overlapping wet slaps as their bodies and tails repeatedly strike the solid surface. Rapid irregular bursts of fleshy impacts with varying strength. Isolated close-up recording, without market chatter or background ambience.")
    items['123'].update(e); state['edits']['123']=e
    state.setdefault('custom_items',{})['123']=items['123'].copy()
    state['review_v122']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v123: isolated fish impacts; no market location or human ambience.
if not state.get('review_v123') and '123' in items:
    e=dict(duration=2.5,influence=0.8,loop=False,prompt="Multiple live fish writhing on a solid surface. Dense overlapping wet body and tail impacts, rapid irregular fleshy slaps of varying strength. Only the physical impacts of the fish, isolated in silence.")
    items['123'].update(e); state['edits']['123']=e
    state.setdefault('custom_items',{})['123']=items['123'].copy()
    state['review_v123']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v124: match measured approved 115-117 pitch centers and compact envelope.
if not state.get('review_v124'):
    for i,p in [('118',"A very short, clear, buoyant acoustic reward chime made from a single crisp low plucked G3 attack followed immediately by bright ringing A4 and E5 together. Light, clean string resonance, a cheerful yet gently bittersweet character, compact natural decay. No strummed chord sequence, harp glissando, percussion or cinematic swell. A slightly richer upper harmonic shimmer, with the same compact rhythm."),('119',"A very short, clear, buoyant acoustic reward chime made from a single crisp low plucked G3 attack followed immediately by bright ringing A4 and E5 together. Light, clean string resonance, a cheerful yet gently bittersweet character, compact natural decay. No strummed chord sequence, harp glissando, percussion or cinematic swell. A fuller luminous upper harmonic shimmer, with the same compact rhythm and a stronger sense of reward.")]:
        if i not in items: continue
        e=dict(duration=1.0,influence=0.75,loop=False,prompt=p)
        items[i].update(e); state['edits'][i]=e
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['review_v124']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# One-time correction for the sea breeze generation preset only.
if not state.get('sea_breeze_v1211') and '128' in items and items['128'].get('name') == 'Sea_Breeze':
    e = dict(duration=5.0, influence=0.7, loop=True, prompt="Clearly audible coastal wind blowing steadily across an exposed wooden raft on the open ocean. Distinct full-bodied rushing air with natural gusts and continuous wind texture from beginning to end. Moderate wind strength, seamless loop. No silence, waves, birds, music or microphone distortion.")
    items['128'].update(e)
    state['edits'].setdefault('128', {}).update(e)
    if '128' in state.get('custom_items', {}):
        state['custom_items']['128'].update(e)
    state['sea_breeze_v1211'] = True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Combat preset correction, once per local state; preserve audio and approval records.
if not state.get('combat_presets_v1213'):
    corrections = {"132":"One fast clean forward air whoosh from a wooden spear thrust, a narrow forceful rush of displaced air, immediate stop. Air movement only, no scraping, rubbing, wall contact, impact or voice.","137":"Realistic weighty handgun reload Foley for a grounded game, firm metallic handling and solid mechanical clacks, close dry recording. No toy plastic rattles, electronic sounds or gunshot.","138":"Two unmistakable sharp dry metallic clicks, tick-tick, close and distinct empty weapon feedback. No shot, toy squeak, voice or music.","139":"One immediate compact punchy wet thup as a projectile hits soft tissue, dense fleshy impact with a short abrupt stop. No splash, gore, voice or gunshot.","140":"One solid compact low-mid thup of a projectile striking concrete, brief gritty impact tail, no long crumbling, ringing or gunshot.","142":"One realistic hard steel projectile ricochet, sharp metallic strike followed by a very brief fast deflection zing, grounded and dry. No cartoon boing, toy laser, exaggerated whistle or music.","144":"One crisp satisfying two-part mechanical shotgun pump Foley, a forceful backward and forward movement, distinct chunky chack-chick, clean metallic sliding and firm stops. No shot or voice.","146":"Two unmistakable sharp dry metallic clicks, tick-tick, close and distinct empty weapon feedback, slightly heavier hollow mechanical tone. No shot, toy squeak or music.","147":"One clearly audible empty shotgun shell dropping onto hard ground, distinct hollow plastic clack and brass-base tick with a short bounce, close dry recording. No gunshot or background."}
    for i,p in corrections.items():
        if i not in items: continue
        e=dict(prompt=p,influence=.7)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['combat_presets_v1213']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Revised isolated impact Foley presets.
if not state.get('impact_presets_v1216'):
    corrections = {"139":"Single close-miked dense flesh penetration Foley. Compact deep muffled thump with a tiny fibrous tearing transient, abrupt decay, isolated dry studio recording.","140":"Single small hard object striking solid dry concrete at high speed. Tight blunt knock with a sharp mineral crack and a tiny gritty stone-chip scatter, isolated dry studio Foley."}
    for i,p in corrections.items():
        if i not in items or any(x.get('id')==i and x.get('status')=='승인' for x in state['records']): continue
        e=dict(prompt=p,duration=.5,influence=.7,loop=False)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['impact_presets_v1216']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Combat review v1.2.17; retain all existing recordings, including old 171 siren takes.
if not state.get('combat_review_v1217'):
    corrections = {"139":[0.5,"A dense piece of raw meat pierced sharply by a small hard object, one punchy wet fup, thick fleshy resistance, immediate cutoff."],"140":[0.7,"Loud close-up hard pebble striking a dry concrete slab at speed, one distinct solid tok with a tiny gritty crack, dry isolated Foley."],"144":[0.8,"Fast snappy shotgun pump mechanical Foley, bright chunky chack-chack, two closely spaced crisp metallic stops, dry isolated action sound."],"146":[0.5,"Two loud distinct dry metallic mechanical ticks, tick-tick, sharp attack, short gap, immediate silence."],"160":[0.6,"One shoe stepping into a very shallow puddle outdoors, crisp small chlap and scattered droplets, dry close recording without echo."],"162":[0.5,"Young male game character, one extremely short stylized uhk pain grunt, abrupt cutoff, no prolonged groan."],"163":[0.5,"Young male game character, one clipped agh pain grunt, abrupt cutoff."],"164":[0.5,"Young male game character, one tiny ik pain grunt, abrupt cutoff."],"166":[0.5,"One brief restrained unvoiced male hff exhalation during effort, close dry breath Foley."],"167":[0.5,"One short soft unvoiced male shh exhalation, close dry breath Foley."],"168":[0.5,"One clipped unvoiced male hh breath of effort, close dry Foley."],"169":[0.7,"Fast body tumble Foley, quick cloth swish, uneven soft ground thump, then a brief lighter scuff, abrupt stop."],"170":[0.5,"A tiny fast object zipping past the ear, isolated sharp airy fzip with immediate fade, only the passing air sound."],"171":[1,"Small focused electronic zzzzz warning buzz, fine rapid electric vibration, restrained steady tone, dry isolated sci-fi cue."],"172":[0.8,"Single crisp sci-fi energy pulse, bright descending pyoong electronic chirp, quick clean decay."]}
    for i,(d,p) in corrections.items():
        if i not in items or any(x.get('id')==i and x.get('status')=='승인' for x in state['records']): continue
        e=dict(prompt=p,duration=d,influence=.7,loop=False)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    # Preserve old targeting recordings in a separate held item, without copying or deleting audio.
    if '173' not in items and '173' not in state.get('hidden_items',[]) and not any(x.get('id')=='173' for x in state['records']):
        old=[x for x in state['records'] if x.get('id')=='171' and x.get('status')!='승인' and x.get('file') and (BASE/x['file']).is_file()]
        if old:
            a=dict(old[-1]['settings'],id='173',title='안드로이드 사이렌 (보관)',name='Android_Siren',reuse='별도 보관, 적용 조건 미확정')
            items['173']=a
            state.setdefault('custom_items',{})['173']=a
            for x in old:
                x['id']='173'
                x['settings']=dict(x['settings'],id='173',title=a['title'],name=a['name'],reuse=a['reuse'])
                x['status']='보류'
    state['combat_review_v1217']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Combat review v1.2.18.
if not state.get('combat_review_v1218'):
    corrections = {"139":[0.5,"Isolated hunting game bullet hit on animal flesh, a single dense soft wet punch, muffled low thud with a moist pop, impact only, no gun report."],"140":[0.7,"Isolated bullet impact against solid rock, a clearly audible short dry hard tick and blunt stone knock, impact only, no gun report."],"141":[0.5,"One tiny high-speed bullet contact with water surface, a crisp tick with a minuscule splash, isolated impact only."],"160":[0.6,"One boot stepping down into a shallow rain puddle on pavement, a short natural splash and wet foot slap, outdoors, dry recording."],"162":[0.5,"Male arcade game damage voice, one abrupt clipped spoken 'uh!', about 0.15 seconds, hard stop."],"163":[0.5,"Male arcade game damage voice, one abrupt clipped spoken 'ak!', about 0.15 seconds, hard stop."],"164":[0.5,"Male arcade game damage voice, one abrupt clipped spoken 'ik!', about 0.15 seconds, hard stop."],"166":[0.7,"One quiet controlled nasal inhale, a man drawing in a small breath to concentrate, unvoiced, close dry recording."],"169":[0.7,"Fast forward shoulder roll on firm ground, two uneven short body contact thumps with a brief shoe scuff, quick stop."],"170":[0.5,"Single cinematic bullet near-miss flyby past the listener's ear, a brief high-pitched whistling phew with rapid Doppler pitch drop, isolated flyby only, no gun report."],"171":[1,"Low-pitched steady electronic warning buzz, soft fine zzz vibration, constant pitch, clean synthesized tone."],"172":[0.5,"Single thin sci-fi laser beam pulse, clean narrow high-frequency electronic pew, fast attack and short decay, restrained energy discharge."]}
    for i,(d,p) in corrections.items():
        if i not in items or any(x.get('id')==i and x.get('status')=='승인' for x in state['records']): continue
        e=dict(prompt=p,duration=d,influence=.7,loop=False)
        if i=='166': e.update(title='집중하는 숨소리',reuse='집중 시 단일 들숨, 적용 조건 미확정')
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    for i in ('167','168'):
        if not any(x.get('id')==i and x.get('status')=='승인' for x in state['records']):
            items.pop(i,None)
            state['hidden_items']=sorted(set(state.get('hidden_items',[]))|{i})
    state['combat_review_v1218']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Combat review v1.2.19.
if not state.get('combat_review_v1219'):
    corrections = {"146":[0.5,"Close-up empty shotgun trigger dry fire, two distinct short metallic firing-pin clicks from the trigger mechanism, click-click, isolated mechanical Foley."],"162":[0.5,"Young male action game damage voice, clenched teeth, one tightly restrained sharp 'ngh!' lasting a fraction of a second."],"163":[0.5,"Young male action game damage voice, closed lips, one abrupt compressed 'mph!' as he braces against a hit."],"164":[0.5,"Young male action game damage voice, clenched jaw, one clipped strained 'kh!' as he withstands impact."],"166":[0.7,"Close microphone human breathing, one controlled quiet inward breath through the nose before a precision shot, natural inhalation only."],"169":[0.7,"Third-person action game dodge roll Foley, one rapid forward shoulder tumble, a compact rolling body impact against ground and abrupt recovery, no footsteps."],"170":[0.5,"Realistic cinematic single bullet whizz past the microphone, brief sharp ballistic air whistle with a rapid falling pitch, isolated near miss, no gunshot."],"171":[1,"Quiet low electronic energy charge, smooth continuous fine electrical hum with subtle rapid modulation, stable pitch, no clicks or mechanical movement."],"172":[0.5,"Exactly one isolated narrow laser beam discharge, one short clean focused electronic pew pulse followed by silence."]}
    for i,(d,p) in corrections.items():
        if i not in items or any(x.get('id')==i and x.get('status')=='승인' for x in state['records']): continue
        e=dict(prompt=p,duration=d,influence=.7,loop=False)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['combat_review_v1219']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Combat review v1.2.20.
if not state.get('combat_review_v1220'):
    corrections = {"162":[0.5,"One adult male short forceful closed-throat effort grunt, a sharp compressed ngh, as bracing the abdomen against a blow. Immediate silence."],"163":[0.5,"One adult male closed-mouth muffled mmph, sudden muscular effort, clipped consonant-like sound, immediate silence."],"164":[0.5,"One adult male abrupt guttural kkh effort grunt, clenched jaw, very short percussive voice, immediate silence."],"166":[3,"Close-miked adult male taking one deep continuous audible inhalation, drawing air steadily into his lungs through slightly parted lips for two seconds, then holding his breath in silence."],"169":[0.8,"One human performing a fast somersault on firm ground, shoulder and back contacting the ground in a rapid connected sequence of weighted muffled body thuds, ending with a short landing."],"171":[1,"A soft low-pitched synthesized electrical buzz, continuous fine rapid vibration, steady volume and pitch, clean electronic tone."],"172":[0.5,"One short focused sci-fi laser beam firing pulse, thin bright electronic tone with a sharp onset and rapid downward pitch sweep, immediate silence."]}
    for i,(d,p) in corrections.items():
        if i not in items or any(x.get('id')==i and x.get('status')=='승인' for x in state['records']): continue
        e=dict(prompt=p,duration=d,influence=.7,loop=False)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['combat_review_v1220']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Combat review v1.2.21: preserve approved zombie take and reopen player slot.
if not state.get('combat_review_v1221'):
    approved=[x for x in state['records'] if x.get('id')=='163' and x.get('status')=='승인']
    occupied=set(items)|set(state.get('custom_items',{}))|set(state.get('hidden_items',[]))|{x['id'] for x in state['records']}
    if approved and all(x.get('file') and (BASE/x['file']).is_file() for x in approved):
        zid=str(next(i for i in range(174,1000) if str(i) not in occupied))
        z=dict(items['163'],id=zid,title='좀비 피격음',name='Zombie_Hurt',reuse='좀비 피격 시')
        items[zid]=z
        state.setdefault('custom_items',{})[zid]=z
        for x in approved:
            x['id']=zid
            x['settings']=dict(x['settings'],id=zid,title=z['title'],name=z['name'],reuse=z['reuse'])
    corrections={
        '162':(.5,"Same young adult male game protagonist, mid-low natural speaking register, restrained dry close voice. One sharp clenched-jaw uh effort syllable, 0.15 seconds, silence."),
        '163':(.5,"Same young adult male game protagonist, mid-low natural speaking register, restrained dry close voice. One sharp closed-mouth mmph effort syllable, 0.15 seconds, silence."),
        '164':(.5,"Same young adult male game protagonist, mid-low natural speaking register, restrained dry close voice. One sharp clenched-jaw kuh effort syllable, 0.15 seconds, silence."),
        '169':(1.2,"Real human body rolling sideways on a gym mat once, continuous weighted shoulder-back-hip contact, one connected tumbling rumble, stationary feet, no steps."),
        '172':(.5,"One synthesized arcade laser shot: PYOOONG. Pure pitched electronic oscillator chirp, instantaneous onset, fast falling pitch and short decay, one pulse only, silence.")
    }
    for i,(d,p) in corrections.items():
        if i not in items or any(x.get('id')==i and x.get('status')=='승인' for x in state['records']): continue
        e=dict(prompt=p,duration=d,influence=.7,loop=False)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['combat_review_v1221']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Combat review v1.2.22.
if not state.get('combat_review_v1222'):
    corrections = {"162":[0.5,"Young adult male action game protagonist, natural mid-low voice. One percussive spoken syllable 'UK!' in a firm clipped staccato delivery, 0.12 seconds, then silence. No moaning, groaning, sighing or trailing breath."],"163":[0.5,"Young adult male action game protagonist, natural mid-low voice. One percussive closed-mouth syllable 'MP!' in a firm clipped staccato delivery, 0.12 seconds, then silence. No moaning, groaning, sighing or trailing breath."],"164":[0.5,"Young adult male action game protagonist, natural mid-low voice. One percussive spoken syllable 'KUK!' in a firm clipped staccato delivery, 0.12 seconds, then silence. No moaning, groaning, sighing or trailing breath."],"166":[3,"Close microphone recording of a man taking one deep deliberate breath IN through his open mouth before aiming. Continuous inward airflow through parted lips, filling lungs, then silence. No exhale, nose breathing, voice or other sound."],"169":[1.2,"Live Foley recording of a clothed person performing one forward shoulder roll on a floor. Jacket and trousers brush the floor as the shoulder, back and hips sweep across it in one continuous motion. Soft padded human body contact and close fabric friction. No walking, footsteps, stones or voice."]}
    for i,(d,p) in corrections.items():
        if i not in items or any(x.get('id')==i and x.get('status')=='승인' for x in state['records']): continue
        e=dict(prompt=p,duration=d,influence=.7,loop=False)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['combat_review_v1222']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v1.2.23: local-first combat Foley; never overwrite approved takes.
LOCAL_FIRST = {'162','163','164','166','169'}
if not state.get('combat_review_v1223'):
    for i in LOCAL_FIRST:
        if i not in items or any(r.get('id')==i and r.get('status')=='승인' for r in state['records']): continue
        usage = '동일 인물 녹음본에서 개별 발성 분리: 윽 / 읍 / 큭' if i in ('162','163','164') else '입으로 한 번 들숨, 날숨 전 구간만 추출 (최대 3초)' if i=='166' else '실제 인체 어깨-등-골반 접촉과 의복 마찰 Foley'
        e=dict(reuse=usage)
        items[i].update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    state['combat_review_v1223']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v1.2.24: approved ground-combat candidate list; IDs allocated after legacy migrations.
GROUND_COMBAT_ROWS = [["2~4","단검 강공격 베기","Dagger_Heavy_Slash",0.5,"One quick light short blade cutting through air, crisp directional swish, no impact.","각 타격 개별 재생"],
    ["9","360도 회전 베기","Spin_Slash",0.8,"One broad circular heavy blade air sweep, continuous arc with a clean stop, no impact.","회전 모션 0.8초"],
    ["12","해머 강공격 들어올리기","Hammer_Lift",0.7,"Heavy hammer rising in a compact upward arc, low weighted air displacement, no impact.","들어올리기 모션"],
    ["13,76","타격 생체 적중","Blunt_Flesh",0.5,"Single dense blunt body impact, deep soft thump with restrained damp tissue texture, no voice.","해머 및 로봇 박치기 생체"],
    ["14,77","타격 금속 적중","Blunt_Metal",0.5,"Single heavy blunt strike against rigid steel, compact low clang, short metallic decay.","해머 및 로봇 박치기 금속"],
    ["15","찌르기 생체 적중","Pierce_Flesh",0.5,"One compact narrow puncture into dense damp tissue, short fibrous resistance, immediate stop.","찌르기 Hit"],
    ["16","찌르기 금속 적중","Pierce_Metal",0.5,"One focused sharp metal point striking steel, tight high tick and brief metallic ring.","찌르기 Hit"],
    ["17,51","베기 생체 적중","Slash_Flesh",0.5,"One clean short slicing contact through dense wet fibrous tissue, crisp cut and compact soft impact.","베기 및 좀비 할퀴기 Hit"],
    ["18","베기 금속 적중","Slash_Metal",0.5,"One angled blade strike across rigid metal, bright short scrape and clang, no prolonged grinding.","베기 Hit"],
    ["19~20","약점·매우 약한 상성 강조","Weakness_Accent",0.5,"One sharp compact punchy impact accent, tight low-mid transient with bright attack, no water or musical cue.","일반 적중음과 조합, 상성 Variation"],
    ["21~22","저항 상성 적중","Resistance_Impact",0.5,"One muted hard deflected impact, dull short knock and restrained rebound tick, no long ring.","강한 저항은 Variation"],
    ["23","그로기 추가 피해 1","Groggy_Bonus_V1",0.5,"One isolated compact nonmetallic impact accent, dense low punch, audible event 0.15 to 0.25 seconds, then silence. No chime or parry ring.","일반 적중에 중첩, 실재생 0.15~0.25초, 3종 Variation"],
    ["23","그로기 추가 피해 2","Groggy_Bonus_V2",0.5,"One isolated compact nonmetallic impact accent, short compressed mid-low knock, audible event 0.15 to 0.25 seconds, then silence. No chime or parry ring.","일반 적중에 중첩, 실재생 0.15~0.25초, 3종 Variation"],
    ["23","그로기 추가 피해 3","Groggy_Bonus_V3",0.5,"One isolated compact nonmetallic impact accent, tight dry low thud, audible event 0.15 to 0.25 seconds, then silence. No chime or parry ring.","일반 적중에 중첩, 실재생 0.15~0.25초, 3종 Variation"],
    ["25,29","생체 공격 막기","Guard_Flesh",0.5,"One muted heavy padded body strike stopped abruptly by a held guard, 0.15 to 0.25 seconds of contact, no voice.","일반 막기 및 생체 패링 충돌 레이어"],
    ["26,30","금속 공격 막기","Guard_Metal",0.5,"One damped heavy metallic guard collision, compact 0.15 to 0.25 second contact, no bright victory ring.","일반 막기 및 금속 패링 충돌 레이어"],
    ["27","투사체 막기","Guard_Projectile",0.5,"One small fast projectile stopped against a rigid guard, sharp compact knock with muted deflection, 0.15 to 0.25 seconds.","투사체 막기"],
    ["28","패링 성공 공통음 1","Parry_Success_V1",0.6,"One decisive sharp metal clash with a clear resonant tail, bright centered clang, total audible 0.4 to 0.6 seconds, no melody or impact sequence.","패링 성공 공통음+재질별 충돌, 3종 Variation"],
    ["28","패링 성공 공통음 2","Parry_Success_V2",0.6,"One decisive sharp metal clash with a clear resonant tail, slightly lower steel ring, total audible 0.4 to 0.6 seconds, no melody or impact sequence.","패링 성공 공통음+재질별 충돌, 3종 Variation"],
    ["28","패링 성공 공통음 3","Parry_Success_V3",0.6,"One decisive sharp metal clash with a clear resonant tail, crisp high steel overtone, total audible 0.4 to 0.6 seconds, no melody or impact sequence.","패링 성공 공통음+재질별 충돌, 3종 Variation"],
    ["31","패링 실패","Parry_Fail",0.5,"One compact off-balance defensive impact, dull interrupted clank, audible 0.2 to 0.4 seconds, no success ring.","패링 실패"],
    ["32","가드 브레이크","Guard_Break",0.5,"One heavy guard collision followed by a short collapsing rattle, 0.3 to 0.5 seconds, no voice.","가드 브레이크"],
    ["42","플레이어 사망","Player_Death",1,"One short restrained adult male final strained breath and fading throat sound, no scream, no body impact.","162~164와 동일 인물 녹음 원본 필요"],
    ["44","파손 무기 사용 실패","Broken_Weapon_Fail",0.5,"One short dry loose handle clack on attempted movement, immediate stop, no new break or attack impact.","파손된 무기 사용 실패"],
    ["45","좀비 대기 울음","Kelp_Zombie_Idle",1.5,"Low mutated human throat rumble, irregular damp airway resonance with subtle wet kelp fiber movement, restrained single call, no words.","동일 개체 발성 원본"],
    ["46~47","좀비 발걸음","Kelp_Zombie_Step",0.6,"One weighted humanoid foot contact on concrete with subtle damp kelp fiber friction, no puddle splash or voice.","일반 2.2m/s 및 추적 Variation"],
    ["48","좀비 플레이어 발견","Kelp_Zombie_Alert",0.8,"One abrupt alert call from a low mutated human throat, damp rough resonance, sharply rising attention, no words.","동일 개체 발성 원본"],
    ["49","좀비 할퀴기 전조","Kelp_Zombie_Claw_Tell",0.5,"One brief tense low mutated human growl with faint damp kelp tension, sharp cutoff at half a second, no swing or impact.","전조 0.5초, 취소 시 중단"],
    ["50","좀비 할퀴기 휘두르기","Kelp_Zombie_Claw_Swing",0.5,"One fast narrow sweep of taut wet kelp fibers through air, crisp flexible swish, no voice or hit.","공격 실행"],
    ["52","좀비 물기 전조","Kelp_Zombie_Bite_Tell",0.8,"One low rough mutated human throat growl with damp airway resonance, sustained tense rise ending at 0.8 seconds, no bite or impact.","전조 0.8초, 취소 시 중단"],
    ["53","좀비 턱 움직임","Kelp_Zombie_Jaw",0.5,"One short heavy jaw closing movement with damp fibrous joint tension and compact organic click, no voice or bite impact.","턱 모션"],
    ["54,58","좀비 물기 적중","Kelp_Zombie_Bite_Hit",0.5,"One strong compact jaw compression into damp fibrous tissue, dense moist crunch, no vocal or repeated bites.","일반 물기 및 잡기 후 단일 물기"],
    ["55","좀비 도약 잡기 준비 울음","Kelp_Zombie_Leap_Tell",0.8,"One forceful sustained low mutated human throat call as body crouches, damp resonance and tightening kelp fibers, ends at 0.8 seconds, no landing.","전조 0.8초, 취소 시 중단"],
    ["56","좀비 도약","Kelp_Zombie_Leap",0.8,"One forceful bodily push off the ground, short damp fibrous swish and air displacement, no landing or vocal.","공중 0.8초, 높이 2.5m"],
    ["57","좀비 잡기 성공","Kelp_Zombie_Grab",0.5,"One compact forceful body grab with damp kelp fibers tightening around clothing, no bite or voice.","성공 후 1.5초 구속"],
    ["59","좀비 도약 실패 착지","Kelp_Zombie_Fall",1,"One heavy humanoid landing followed by a short uneven body tumble, damp fibrous contact on firm ground, no voice.","실패 후 그로기 2초"],
    ["61","좀비 그로기 발생","Kelp_Zombie_Stagger_In",0.6,"One interrupted low mutated human throat rasp with a brief loss of tension, damp resonant texture, no impact.","그로기 시작, 2초"],
    ["62","좀비 그로기 종료","Kelp_Zombie_Stagger_Out",0.6,"One short recovering rough inward throat sound from the same mutated human creature, damp resonance, no words.","그로기 종료"],
    ["63","좀비 사망","Kelp_Zombie_Death",1.2,"One low mutated human throat rumble weakening into silence with slack damp fibrous movement, no body impact.","사망 발성"],
    ["64","좀비 시체 지면 충돌","Kelp_Zombie_Body_Fall",0.8,"One heavy humanoid body collapsing onto concrete, damp kelp fibers slumping, compact soft thud, no voice.","사망 지면 접촉"],
    ["66,86","시체 침몰","Body_Sink",1.2,"One submerged heavy body slowly slipping beneath the water surface, compact displacement and a few small bubbles, no initial large splash.","수면 추락과 분리, 좀비/로봇 공용 후보"],
    ["67","로봇 대기 기계 구동음","Quad_Robot_Idle",2,"Quiet continuous four-legged robot servo idle hum, restrained electric motor and subtle mechanical vibration, seamless loop, no voice.","대기 루프"],
    ["68,75","로봇 4족 보행","Quad_Robot_Step",0.5,"One isolated weighted metallic robotic foot contacting concrete with a short servo joint movement, no human footsteps or voice.","4족 접촉마다 재생, 돌진 Variation"],
    ["69","로봇 플레이어 발견","Quad_Robot_Alert",0.5,"One compact dry electronic detection cue with a restrained mechanical relay click, no voice or alarm loop.","발견 시"],
    ["70","로봇 권총 조준 준비음","Quad_Robot_Aim",1.2,"One measured electric servo repositioning and locking sequence, smooth focused motor motion ending in a short mechanical stop, no firing.","조준 1.2초, 취소 시 중단"],
    ["74","로봇 박치기 준비 모터음","Quad_Robot_Charge",0.8,"One rising electric motor torque sound as four robotic legs brace, compact mechanical tension, no footsteps or collision.","전조 0.8초, 취소 시 중단"],
    ["78","로봇 박치기 실패 넘어짐","Quad_Robot_Tumble",1,"One heavy quadruped metal frame losing balance and tumbling onto ground, short asymmetric mechanical clatter, no wall hit.","실패 회복 2초 또는 그로기 2.5초"],
    ["79","로봇 박치기 벽 충돌","Quad_Robot_Wall_Hit",0.7,"One heavy steel chassis striking rigid concrete, blunt mineral impact and compact metal resonance, no tumble.","벽 충돌"],
    ["81","로봇 그로기 발생","Quad_Robot_Stagger_In",0.6,"One brief servo power interruption and mechanical instability, short uneven motor stutter, no impact.","그로기 2.5초"],
    ["82","로봇 그로기 종료","Quad_Robot_Stagger_Out",0.6,"One short electric servo restart and stabilization sound, clean mechanical recovery, no voice.","그로기 종료"],
    ["83","로봇 사망 및 구동 정지","Quad_Robot_Shutdown",1,"One electric motor power-down with falling mechanical vibration and final relay stop, no body impact.","사망 구동 정지"],
    ["84","로봇 시체 지면 충돌","Quad_Robot_Body_Fall",0.8,"One heavy steel quadruped frame collapsing as legs fold, compact metallic ground collision, no motor or voice.","시체 지면 접촉"]]
if not state.get('ground_combat_v1224'):
    occupied=set(items)|set(state.get('custom_items',{}))|set(state.get('hidden_items',[]))|{r['id'] for r in state['records']}
    custom=state.setdefault('custom_items',{})
    mapping={}
    for event,label,name,duration,description,usage in GROUND_COMBAT_ROWS:
        existing=next((i for i,a in items.items() if a.get('name')==name),None)
        if existing is not None:
            mapping[name]=existing
            continue
        i=next(str(n) for n in range(175,1000) if str(n) not in occupied)
        occupied.add(i)
        folder='Zombie' if name.startswith('Kelp_Zombie') else 'Robot' if name.startswith('Quad_Robot') else 'Combat'
        a=dict(id=i,title=label,folder=folder,name=name,duration=duration,loop=name=='Quad_Robot_Idle',prompt=description,reuse='지상 전투 임시 '+event+' / '+usage,influence=.5)
        items[i]=a
        custom[i]=a.copy()
        mapping[name]=i
    state['ground_combat_v1224']=mapping
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# Voice identity is not guaranteed by independent SFX API calls.
LOCAL_FIRST.update(i for i,a in items.items() if a.get('name') in {'Player_Death','Kelp_Zombie_Idle','Kelp_Zombie_Alert','Kelp_Zombie_Claw_Tell','Kelp_Zombie_Bite_Tell','Kelp_Zombie_Leap_Tell','Kelp_Zombie_Stagger_In','Kelp_Zombie_Stagger_Out','Kelp_Zombie_Death'})
# Do not automatically spend credits on the new review queue.
GROUND_REVIEW_IDS=set(state.get('ground_combat_v1224',{}).values())
# v1.2.25: reviewed source-specific prompts, protected by actual local records.
GROUND_PROMPTS_V1225 = {
  "Dagger_Heavy_Slash": "Close dry Foley of a short thin blade snapping sideways through still air. A narrow high-frequency zip with a tiny low air push at the start, one pass, dead stop. Air only.",
  "Spin_Slash": "A broad heavy blade passing around the listener in one uninterrupted arc. Rising rush, broad low-mid air displacement at the middle, falling thin edge hiss, clean end. No contact.",
  "Hammer_Lift": "A weighted hammer head accelerating upward from rest. Short low air push swelling into a tight midrange swish as the head rises. One lift, no strike.",
  "Blunt_Flesh": "A padded mallet hitting a tightly packed damp leather sack once. Hard initial knock followed immediately by a dense chesty thump, rapidly damped. No cracking or voice.",
  "Blunt_Metal": "A heavy hammer hitting a thick steel plate backed by solid mass. Low solid knock with a brief metallic overtone that dies quickly. One contact.",
  "Pierce_Flesh": "A narrow point penetrating tightly stretched damp leather over dense soft material. Tiny sharp entry tick, short compressed fibrous resistance, abrupt end. No withdrawal.",
  "Pierce_Metal": "A pointed steel tip meeting a rigid steel plate once. Pinpoint hard tick, brief high metallic vibration, immediate stop. No scraping.",
  "Slash_Flesh": "A blade slicing across taut wet fibrous material in one stroke. Thin cutting transient immediately followed by a short dense wet tear. No swing, splash or voice.",
  "Slash_Metal": "A steel blade striking a steel surface at a shallow angle. Bright edge contact followed by a very short abrasive skid and damped ring. One contact.",
  "Weakness_Accent": "An isolated tightly compressed impact sweetener: very fast hard midrange crack over a rounded low punch, both simultaneous, immediate decay. No pitch melody or splash.",
  "Resistance_Impact": "A hard strike glancing off dense resistant material. Muted compact knock followed by a small dry rebound click, no sustained resonance.",
  "Groggy_Bonus_V1": "One short low-mid pressure knock, rounded attack with dense compressed body, 0.18 seconds then silence. No metal ring.",
  "Groggy_Bonus_V2": "One short low-mid pressure knock, slightly firmer initial tap and dense compact body, 0.20 seconds then silence. No metal ring.",
  "Groggy_Bonus_V3": "One short low-mid pressure knock, slightly deeper compact body and dry cutoff, 0.22 seconds then silence. No metal ring.",
  "Guard_Flesh": "A heavy padded forearm striking a braced rigid guard once. Short broad thump with a restrained hard contact edge, damped within 0.2 seconds. No vocal.",
  "Guard_Metal": "A thick steel bar meeting a firmly braced metal guard once. Heavy short clonk with immediately choked resonance, 0.2 seconds. No bright ringing.",
  "Guard_Projectile": "One small fast hard object hitting a braced rigid plate. Pinpoint sharp tick followed by a compact muted knock, 0.2 seconds, no outgoing whistle.",
  "Parry_Success_V1": "Two steel edges meeting at speed in one decisive clash. Immediate bright crack, clear centered steel resonance fading naturally within 0.5 seconds. No melody.",
  "Parry_Success_V2": "Two steel edges meeting at speed in one decisive clash. Immediate bright crack with a slightly lower resonant steel body, decay within 0.5 seconds. No melody.",
  "Parry_Success_V3": "Two steel edges meeting at speed in one decisive clash. Immediate bright crack with a slightly higher steel overtone, decay within 0.5 seconds. No melody.",
  "Parry_Fail": "A glancing defensive collision that slips off the guard. Short dull metal knock and a tiny interrupted scrape, total 0.3 seconds, no clear ringing.",
  "Guard_Break": "A heavy object forcing a braced guard backward. Deep blunt impact followed by a brief loose hardware rattle dropping in pitch, 0.4 seconds, no voice.",
  "Player_Death": "One restrained final involuntary voiced breath from the established player performer, mid-low natural register, rapidly losing pressure and ending in silence. No scream or body fall.",
  "Broken_Weapon_Fail": "A loose broken handle shifting under one attempted swing. One dry hollow mechanical clack and immediate stop. No fresh fracture.",
  "Kelp_Zombie_Idle": "Single low human-derived creature throat sound at rest, uneven short vocal pulses with a damp constricted resonance, then silence. Close dry recording, no speech or other creature.",
  "Kelp_Zombie_Step": "One heavy bare humanoid foot planting on firm concrete, dense sole slap and a tiny wet kelp-frond peel at release. No water splash, no sequence.",
  "Kelp_Zombie_Alert": "One sudden human-derived creature alert bark, low constricted rough throat resonance opening abruptly into a short higher rasp, then hard stop. No words.",
  "Kelp_Zombie_Claw_Tell": "One short human-derived creature growl tightening rapidly from a low damp throat rasp to a sharp clipped peak, exactly 0.5 seconds. No swing or hit.",
  "Kelp_Zombie_Claw_Swing": "One wet flexible kelp bundle whipped rapidly sideways through air, narrow sharp swish with a faint elastic fiber snap, no contact or vocal.",
  "Kelp_Zombie_Bite_Tell": "One human-derived creature growl rising slowly from a low constricted damp throat into a tense rough open resonance, 0.8 seconds, ends before bite. No contact.",
  "Kelp_Zombie_Jaw": "One thick damp organic hinge closing, short elastic tissue creak followed by a small hard tooth click. No chewing or vocal.",
  "Kelp_Zombie_Bite_Hit": "One jaw closing forcefully on a dense damp fibrous target, single compact crunch with muted body thud, no chewing or vocal.",
  "Kelp_Zombie_Leap_Tell": "One sustained human-derived creature preparation call, low compressed throat pressure rising into a forceful rough open rasp over 0.8 seconds, hard stop at launch. No impact.",
  "Kelp_Zombie_Leap": "One forceful two-foot push from firm ground, short weighted sole release and ascending damp flexible fabric-like swish. No landing.",
  "Kelp_Zombie_Grab": "One heavy body making a sudden close grab, compact clothing compression and tight wet fibrous friction stopping abruptly. No bite.",
  "Kelp_Zombie_Fall": "One heavy humanoid body landing badly on concrete: strong first body thud followed by one lower shoulder-hip contact and short damp fiber scuff. No footsteps.",
  "Kelp_Zombie_Stagger_In": "One human-derived creature throat rasp cut off suddenly as breath pressure collapses, damp low resonance, no strike or body fall.",
  "Kelp_Zombie_Stagger_Out": "One short recovering inward throat rasp from a low human-derived creature, pressure gradually returning, then stop. No speech or footsteps.",
  "Kelp_Zombie_Death": "One low human-derived creature vocal pulse losing strength and breaking into a short fading rough breath, damp constricted resonance, no fall.",
  "Kelp_Zombie_Body_Fall": "One heavy limp humanoid body dropping onto concrete, shoulder and torso contact in one compact deep thud with brief wet kelp-frond settling. No vocal.",
  "Body_Sink": "One body already floating slipping below the water surface, small downward water displacement followed by a few isolated submerged bubbles, no entry splash.",
  "Quad_Robot_Idle": "Continuous quiet brushless electric motor holding torque, low steady hum and fine servo vibration with no obvious pulses or changing pitch. Seamless dry loop.",
  "Quad_Robot_Step": "One quadruped robotic foot planting on concrete: small servo adjustment, dense metal foot clack, very short chassis vibration. One contact only.",
  "Quad_Robot_Alert": "One abrupt compact electronic detection chirp, short two-part tonal pulse with a crisp relay stop, no melody or alarm.",
  "Quad_Robot_Aim": "One electric servo rotating a small mechanical assembly smoothly into alignment, steady rising motor pitch then precise locking click at 1.2 seconds. No gunshot.",
  "Quad_Robot_Charge": "One electric drivetrain loading against resistance, low motor hum rising in torque and pitch over 0.8 seconds, clean cutoff before movement. No steps.",
  "Quad_Robot_Tumble": "One heavy four-legged metal chassis losing balance and falling onto concrete, asymmetric joint clacks followed by a broad low metal body impact and short settling rattle. No wall.",
  "Quad_Robot_Wall_Hit": "One heavy steel chassis hitting a solid concrete wall, simultaneous deep mineral knock and brief damped steel vibration, no tumble or debris sequence.",
  "Quad_Robot_Stagger_In": "One electric servo abruptly losing power, motor pitch stutters downward twice then stops. Short dry mechanical interruption, no collision.",
  "Quad_Robot_Stagger_Out": "One electric servo restarting from rest, brief rising motor whirr stabilizing into a clean steady tone then ending. No alarm.",
  "Quad_Robot_Shutdown": "One electric drivetrain shutting down, smooth descending motor whirr ending in a small relay click and silence. No body drop.",
  "Quad_Robot_Body_Fall": "One heavy quadruped metal chassis collapsing as joints fold, short paired joint clacks and one deep steel body contact with concrete, no motor or voice."
}
LEGACY_PROMPTS_V1225 = {
  "146": "Close dry Foley of an unloaded mechanical trigger actuating twice: two separate crisp metal sear clicks with a short silent gap, no discharge or other mechanism.",
  "160": "One shoe sole pressing into a very shallow puddle on hard pavement, immediate wet slap and a tiny scattering of droplets, then silence. No other step.",
  "162": "One single abrupt unvoiced-to-voiced Korean 윽 (euk) effort burst from the established adult male performer, clenched jaw, about 0.15 seconds, hard cutoff. No trailing breath.",
  "163": "One single abrupt closed-lip Korean 읍 (eup) effort burst from the established adult male performer, about 0.15 seconds, hard cutoff. No trailing breath.",
  "164": "One single abrupt Korean 큭 (keuk) effort burst from the established adult male performer, restrained throat compression, about 0.15 seconds, hard cutoff. No trailing breath.",
  "166": "One close dry recording of air drawn inward through an open mouth, a continuous broad airy intake swelling gently for about two seconds, followed by silent breath hold. No voiced sound or outgoing breath.",
  "169": "One clothed adult performing one rapid shoulder roll on firm ground: shoulder contact, back pressure, hip contact in one connected 0.6-second movement. Short jacket and trouser friction follows the body, then silence. No footsteps.",
  "170": "One fast projectile passing the listener once without contact, a narrow sharp air whistle with an immediate downward Doppler sweep, silence before and after. No discharge.",
  "171": "One steady low electronic oscillator tone with fine rapid amplitude modulation, soft focused zzz texture, stable pitch for one second. No motor motion or firing.",
  "172": "One pure electronic oscillator discharge, instant onset followed by a narrow rapidly descending pitched chirp, short exponential decay into silence. No broadband sweep, charging or repeat."
}
if not state.get('prompt_review_v1225'):
    protected={r['id'] for r in state['records'] if r.get('status') in ('승인','보류')}
    for i,a in items.items():
        if i in protected or i in state.get('hidden_items',[]): continue
        p=GROUND_PROMPTS_V1225.get(a.get('name'),LEGACY_PROMPTS_V1225.get(i))
        if p is None: continue
        a['prompt']=p
        state['edits'].setdefault(i,{})['prompt']=p
        if i in state.get('custom_items',{}): state['custom_items'][i]['prompt']=p
    state['prompt_review_v1225']=True
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v1.2.26: local approval-aware combat revision. Original files are never renamed.
GROUND_PROMPTS_V1226 = {
  "Dagger_Heavy_Slash": "Three very short light blade air cuts in rapid succession: shak-shak-shak, each a distinct thin dry zip with a tiny silent separation. All three within 0.6 seconds. No contact, no heavy whoosh.",
  "Spin_Slash": "One light wooden axe sweeping a full circle in a compact stylized voxel-game attack. Soft thin airy shaa, even motion, modest force, no cinematic bass or heavy wind.",
  "Hammer_Lift": "One wooden-handled hammer already embedded in packed earth being pulled free. Short dry soil suction, gritty release and a few small grains dropping, no fresh strike or swing.",
  "Blunt_Flesh": "One firm arcade melee body hit, a short low punch and soft dense tissue contact together, crisp and compact, no long bass.",
  "Blunt_Metal": "One blunt tool hitting a small steel chassis, a solid tok with a short low metallic clink, no huge gong or ringing.",
  "Pierce_Flesh": "Two quick soft punctures into dense flesh, distinct muffled puk-puk with tiny wet entry clicks and short separation, no ripping or withdrawal.",
  "Pierce_Metal": "One pointed weapon tip tapping rigid metal, sharp tik with a small hard resonance, no long scrape.",
  "Slash_Flesh": "One fast audible SHAK slice through taut damp fibers, sharp thin blade edge cutting sound first and a very brief soft tissue tail, no heavy thud.",
  "Slash_Metal": "One quick blade-edge contact across metal, sharp shik followed by a short bright tick, no grinding.",
  "Weakness_Accent": "One satisfying critical melee accent: tight bright crack and compact low body punch at the same instant, immediate stop, not a musical cue.",
  "Resistance_Impact": "One weapon deflected off resistant material, short dull tuk with a tiny springy rebound, no long ring.",
  "Groggy_Bonus_V1": "One decisive critical riposte impact sweetener: sharp piercing crack fused with a powerful dense low-mid slam, short wet crunch accent, 0.18 seconds, no second hit or ring.",
  "Groggy_Bonus_V2": "One decisive critical riposte impact sweetener: crisp hard entry crack fused with a thick punch and brief fibrous crunch, 0.20 seconds, no second hit or ring.",
  "Groggy_Bonus_V3": "One decisive critical riposte impact sweetener: bright blade-entry snap and compact bass-heavy body impact at once, 0.22 seconds, no second hit or ring.",
  "Guard_Flesh": "One braced guard receiving a soft-body strike, compact padded tok, slightly hard edge, 0.2 seconds, no success chime.",
  "Guard_Metal": "One braced guard receiving a metal strike, dry clonk with choked resonance, 0.2 seconds, no success chime.",
  "Guard_Projectile": "One tiny fast contact stopped by a guard, crisp tick and short muted knock, 0.2 seconds, no outgoing whistle.",
  "Parry_Success_V1": "One exceptionally clear satisfying perfect deflect cue: bright instantaneous steel CHING, tiny hard attack and clean high metallic resonance fading in 0.5 seconds. No bass boom or melody.",
  "Parry_Success_V2": "One exceptionally clear satisfying perfect deflect cue: crisp steel KLANG with a bright narrow ringing overtone fading in 0.5 seconds, no bass boom or melody.",
  "Parry_Success_V3": "One exceptionally clear satisfying perfect deflect cue: sharp sparkling steel TING with a firm contact edge and clean resonance fading in 0.5 seconds, no bass boom or melody.",
  "Parry_Fail": "One failed guard contact: short off-center dull clack and interrupted scrape, 0.3 seconds, no bright success ring.",
  "Guard_Break": "One guard forced out of position, compact heavy knock and two small loose hardware clicks, 0.4 seconds, no scream.",
  "Player_Death": "One brief final exertion sound from the same established male performer, a clipped weakening throat release ending cleanly, no drawn-out moan or impact.",
  "Broken_Weapon_Fail": "One loose broken wooden handle shifting once, dry hollow tuk and small rattle, no fresh break.",
  "Kelp_Zombie_Idle": "One short stylized low humanoid zombie groan, rounded nasal-throaty vowel, coarse but simple game-like character, slight damp resonance, no monstrous roar.",
  "Kelp_Zombie_Step": "One heavy humanoid foot planting on concrete, soft flat slap with a tiny damp fiber peel, no puddle or vocal.",
  "Kelp_Zombie_Alert": "One short distinct stylized zombie recognition groan, low rounded hoarse open vowel with a small upward inflection, simple voxel-game creature character, no scream or human words.",
  "Kelp_Zombie_Claw_Tell": "One low compact humanoid creature growl tightening into a short sharp rasp, 0.5 seconds, no attack or contact.",
  "Kelp_Zombie_Claw_Swing": "One rapid rake of several hard fingernails through air, thin sharp scratchy SHRAK with a tiny nail-edge rasp, no cloth swish or target hit.",
  "Kelp_Zombie_Bite_Tell": "One low rough humanoid creature warning growl rising for 0.8 seconds, no bite contact.",
  "Kelp_Zombie_Jaw": "One jaw snapping shut, small dry tooth clack and a short damp hinge movement, no chewing.",
  "Kelp_Zombie_Bite_Hit": "One forceful bite tearing a mouthful of tough damp flesh free, sharp KRAJAK fibrous rip with compact wet crunch, one bite only, no chewing or vocal.",
  "Kelp_Zombie_Leap_Tell": "One excited aggressive dog-like growl, continuous low vibrating krrrrrrrr throat rattle, tense and eager for 0.8 seconds, no bark, no howl, no impact.",
  "Kelp_Zombie_Leap": "One short powerful push-off from the ground, compact foot release and light ascending air swish, no landing.",
  "Kelp_Zombie_Grab": "One sudden body grab, brief clothing compression and wet fiber tightening, short stop, no bite.",
  "Kelp_Zombie_Fall": "One heavy humanoid landing on firm ground followed immediately by one small dry bone-like crack, tok, then a short body settling thud, no repeated fractures or scream.",
  "Kelp_Zombie_Stagger_In": "One short interrupted zombie throat groan losing force abruptly, restrained low rasp, no impact.",
  "Kelp_Zombie_Stagger_Out": "One short recovering zombie groan, low rough vowel regaining pressure, then silence, no retching.",
  "Kelp_Zombie_Death": "One short weakening stylized zombie groan falling into silence, no body drop.",
  "Kelp_Zombie_Body_Fall": "One limp heavy body dropping on concrete, compact low thud and brief damp fiber settling, no vocal.",
  "Body_Sink": "One floating body slipping beneath the water, small suction-like water displacement and a few bubbles, no entry splash.",
  "Quad_Robot_Idle": "Quiet stylized game robot idle mechanism, soft small electric wiiing with two restrained intermittent metal clicks, chlk chlk, low and unobtrusive, seamless loop, no industrial roar.",
  "Quad_Robot_Step": "One small robotic paw contact, quiet compact metal tik with a tiny servo whirr, no heavy industrial stomp or long ring.",
  "Quad_Robot_Alert": "One short soft game robot detection chirp, clear two-note-like electronic blip and tiny relay click, no alarm or loud buzz.",
  "Quad_Robot_Aim": "One quiet small servo aligning a mechanism, gentle wiiing then one precise click at 1.2 seconds, no industrial noise.",
  "Quad_Robot_Charge": "One compact game robot charge cue, soft motor pitch rising over 0.8 seconds with a tiny lock click, no engine roar or footsteps.",
  "Quad_Robot_Tumble": "One small four-legged robot stumbling, two light mechanical clicks and a compact metal body thud, no huge crash.",
  "Quad_Robot_Wall_Hit": "One small steel chassis contacting concrete, short solid tok and muted metal clink, no explosion or long debris.",
  "Quad_Robot_Stagger_In": "One small game robot briefly losing balance, soft descending servo chirp and one interrupted click, no harsh distortion.",
  "Quad_Robot_Stagger_Out": "One small game robot recovering, gentle rising servo chirp and a tidy lock click, no alarm.",
  "Quad_Robot_Shutdown": "One small electric mechanism powering down, soft falling wiiing and a final quiet tick, no industrial motor roar.",
  "Quad_Robot_Body_Fall": "One small quadruped robot folding down, two compact joint clicks and a short muted metal body thud, no long crash."
}
LEGACY_PROMPTS_V1226 = {
  "146": "Two short distinct dry metallic trigger clicks, tik-tik, with a brief gap. Close compact game Foley, no firing, no switch-like plastic sound.",
  "160": "One natural shoe step in a thin puddle, sharp chalpak wet sole contact followed by tiny droplets, no mechanical whine.",
  "162": "One clipped Korean 윽 from the established male performer, a firm abrupt effort syllable, 0.15 seconds, no moan or trailing breath.",
  "163": "One clipped Korean 읍 from the same established male performer, tightly closed lips and sudden effort, 0.15 seconds, no moan or trailing breath.",
  "164": "One clipped Korean 큭 from the same established male performer, short clenched throat effort, 0.15 seconds, no moan or trailing breath.",
  "166": "One deep audible inward mouth breath, broad warm open-throat HOOOO air texture, low soft breath noise with no tonal whistle. Draw air IN continuously for about two seconds, then hold silently. No exhale, no voiced vowel, no wind whistle.",
  "169": "Start of one quick human dodge roll on firm ground: clothed shoulder meets floor with a soft compact body thump and short jacket friction, then stop. No footstep, no landing recovery.",
  "170": "One narrow fast projectile flyby, brief sharp phew with falling pitch, no shot or impact.",
  "171": "One soft low zzz electronic aiming tone, steady narrow oscillator with subtle rapid modulation, no motor or firing.",
  "172": "One short thin pitched electronic pew, instantaneous attack and steep downward pitch sweep into silence, no friction or charge."
}
def combat_review_save():
    tmp=STATE.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(STATE)

def combat_new_item(name,title,folder,duration,prompt,reuse):
    existing=next((i for i,a in items.items() if a.get('name')==name),None)
    if existing is not None: return existing
    occupied=set(items)|set(state.get('custom_items',{}))|set(state.get('hidden_items',[]))|{r['id'] for r in state['records']}
    i=next(str(n) for n in range(227,1000) if str(n) not in occupied)
    a=dict(id=i,title=title,folder=folder,name=name,duration=duration,loop=False,prompt=prompt,reuse=reuse,influence=.5)
    items[i]=a
    state.setdefault('custom_items',{})[i]=a.copy()
    return i

def combat_approved(i):
    return [r for r in state['records'] if r.get('id')==i and r.get('status')=='승인' and r.get('file') and (BASE/r['file']).is_file()]

def combat_transfer(r,target):
    old=r['id']
    a=items[target]
    r['id']=target
    r['settings']=dict(r['settings'],id=target,title=a['title'],name=a['name'],reuse=a['reuse'])
    changes=state.setdefault('approved_reassign_v1226',{})
    key=pathlib.Path(r['file']).name
    original=changes.get(key,[old,old])[0]
    changes[key]=[original,target]
    history=state.setdefault('approved_reassign_history',{}).setdefault(key,[])
    for prior in (original,old):
        if prior not in history: history.append(prior)

def combat_requested_moves():
    mapping=state.get('ground_combat_v1224',{})
    claw=mapping.get('Kelp_Zombie_Claw_Tell')
    bite=mapping.get('Kelp_Zombie_Bite_Tell')
    recover=mapping.get('Kelp_Zombie_Stagger_Out')
    if not state.get('tell_swap_v1226') and claw in items and bite in items:
        cr,br=combat_approved(claw),combat_approved(bite)
        if len(cr)==1 and len(br)==1:
            combat_transfer(cr[0],bite)
            combat_transfer(br[0],claw)
            state['tell_swap_v1226']=True
    if not state.get('vomit_move_v1226') and recover in items:
        rr=combat_approved(recover)
        if len(rr)==1:
            zid=combat_new_item('Kelp_Zombie_Ranged_Vomit','원거리 좀비 토하는 소리','Zombie',rr[0]['settings']['duration'],'One short forceful wet creature retch and expulsion.','원거리 좀비 토하기, 기존 승인 원본 재사용')
            combat_transfer(rr[0],zid)
            state['vomit_move_v1226']=zid
    combat_review_save()

if not state.get('prompt_review_v1226'):
    combat_requested_moves()
if not state.get('prompt_review_v1226'):
    protected={r['id'] for r in state['records'] if r.get('status') in ('승인','보류')}
    for i,a in list(items.items()):
        name=a.get('name')
        if i in protected or i in state.get('hidden_items',[]): continue
        if name in {'Kelp_Zombie_Claw_Tell','Kelp_Zombie_Bite_Tell'}: continue
        if name=='Kelp_Zombie_Stagger_Out' and not state.get('vomit_move_v1226'): continue
        p=GROUND_PROMPTS_V1226.get(name,LEGACY_PROMPTS_V1226.get(i))
        if p is None: continue
        e=dict(prompt=p)
        if name=='Dagger_Heavy_Slash': e.update(duration=.6,reuse='강공격 3연속 베기 전체 0.6초에 1회 재생, 적중음은 각 Hit 별도')
        if name=='Hammer_Lift': e.update(reuse='해머 강공격, 땅에 박힌 해머를 뽑을 때')
        if i=='169': e.update(title='플레이어 구르기 시작음',duration=.5,reuse='구르기 시작 어깨 접촉, 전체 모션 0.6초')
        a.update(e)
        state['edits'].setdefault(i,{}).update(e)
        if i in state.get('custom_items',{}): state['custom_items'][i].update(e)
    if '169' in items and '169' not in protected:
        end_id=combat_new_item('Player_Roll_End','플레이어 구르기 도달음','Player',.5,'End of one fast human dodge roll: clothed hip and back finish contacting firm ground, a compact soft body thump and short trouser friction, then stop. No walking or extra roll.','구르기 도달 시 1회, 시작음과 전체 0.6초 동기화')
        LOCAL_FIRST.add(end_id)
    state['prompt_review_v1226']=True
    combat_review_save()
LOCAL_FIRST.update(i for i,a in items.items() if a.get('name')=='Player_Roll_End')
GROUND_REVIEW_IDS.update(i for i,a in items.items() if a.get('name') in {'Player_Roll_End','Kelp_Zombie_Ranged_Vomit'})
# v1.2.27: explicitly requested approved-take moves, no audio edits.
GROUND_PROMPTS_V1227 = {
  "Dagger_Heavy_Slash": "Three distinct short knife-edge slashes through air: SAK, SHAK, SAK. Each has a crisp narrow cutting edge, not a thrust or broad wind. Three evenly separated cuts within 0.6 seconds, dry and light.",
  "Spin_Slash": "A small wooden axe making one continuous gentle circular sweep, light dry air brushing past its edge, no bass swell or impact.",
  "Hammer_Lift": "A heavy hammer head deeply wedged in compacted dry earth is violently wrenched free in one upward pull. Strong gritty soil resistance builds briefly, sudden solid ripping release, a dense burst of loose dirt and small stones falling. Dry earthy mechanical Foley, no combustion.",
  "Blunt_Flesh": "A compact hard fist-like impact on a dense padded body, one firm low thump with a short tactile slap, no echo.",
  "Blunt_Metal": "A blunt steel tool striking a thick metal frame, one solid knock and a brief muted steel vibration.",
  "Pierce_Flesh": "Two separate deep soft puncture contacts, PUK PUK, each a compressed wet entry pop with dense body underneath, no long tear.",
  "Pierce_Metal": "A narrow steel point making one hard contact on a steel plate, short bright tick and tiny metallic resonance.",
  "Slash_Flesh": "One sharp SAK blade cut across taut damp tissue, thin crisp cutting edge followed by a tiny fibrous release, no blunt punch.",
  "Slash_Metal": "A hard steel blade drawn very quickly across another steel edge once: KISHIK. Short dry bright abrasive metal-on-metal scrape, immediate cutoff, no clang or long grinding.",
  "Weakness_Accent": "One precise concentrated melee hit accent, a sharp hard transient and dense compact punch together, no melody.",
  "Resistance_Impact": "A strike absorbed by a dense resistant surface, short deadened knock and a small hard rebound, no voice or ringing.",
  "Groggy_Bonus_V1": "A critical blade-entry accent, sharp hard crack and deep compact body punch fused into one 0.18-second impact.",
  "Groggy_Bonus_V2": "One critical riposte sweetener, tight piercing snap with dense low-mid pressure and brief fibrous crunch, 0.20 seconds.",
  "Groggy_Bonus_V3": "One powerful critical hit sweetener, crisp entry crack and compact rounded bass impact in 0.22 seconds.",
  "Guard_Flesh": "A braced shield catching a soft body strike, short padded thud with hard contact edge, 0.2 seconds.",
  "Guard_Metal": "Two rigid metal surfaces meeting under a braced guard, one short damped clonk, 0.2 seconds.",
  "Guard_Projectile": "One small hard projectile contacting a braced guard, crisp tick and muted stop, 0.2 seconds.",
  "Parry_Success_V1": "One decisive bright steel deflect, crisp CHING attack and clean sparkling metallic decay, 0.5 seconds, light and satisfying.",
  "Parry_Success_V2": "One decisive bright sword deflect, firm sharp CLING and clear short steel resonance, 0.5 seconds, no bass boom.",
  "Parry_Success_V3": "One clean perfect deflect feedback, bright metallic snap with a brief clear ringing tail, 0.5 seconds, no musical notes.",
  "Parry_Fail": "A small thick steel plate buckling under force once, short ugly metallic crumpling crunch with a dry kink at the end, 0.3 seconds. No successful ringing clash.",
  "Guard_Break": "A braced guard suddenly yielding, heavy compact knock and brief loose hardware clatter, 0.4 seconds.",
  "Player_Death": "One brief final weakening vocal release from the established male performer, restrained and clipped, no long moan.",
  "Broken_Weapon_Fail": "A loose broken wooden handle shifting against its fitting once, dry small clack, no new fracture.",
  "Kelp_Zombie_Idle": "One low human zombie groan with rounded hoarse open vowel, subdued wet throat resonance, no animal voice.",
  "Kelp_Zombie_Step": "One heavy humanoid footfall on concrete with a tiny damp kelp peel, short flat contact.",
  "Kelp_Zombie_Alert": "One sudden short recognition groan from a human-derived zombie, low coarse open vowel and abrupt rise, no animal vocalization.",
  "Kelp_Zombie_Claw_Tell": "One short tightening human zombie throat rasp, 0.5 seconds, ends before contact.",
  "Kelp_Zombie_Claw_Swing": "One fast rake of hard fingernails, sharp dry scratch-like SHRAK through air, no cloth or target impact.",
  "Kelp_Zombie_Bite_Tell": "One low human zombie warning growl, rising rough throat pressure for 0.8 seconds, no bite.",
  "Kelp_Zombie_Jaw": "One quick jaw closure, small tooth clack and short wet hinge movement, no vocal.",
  "Kelp_Zombie_Bite_Hit": "One sharp KRAJAK tearing bite through tough damp tissue, compact fibrous rip and wet crunch, no chewing afterward.",
  "Kelp_Zombie_Leap_Tell": "A mutated HUMAN zombie preparing to leap. Low hoarse human throat growl with irregular dry rattling glottal pulses, krrak-drrrk, teeth-like creaks and damp constricted resonance, increasingly tense over 0.8 seconds. Clearly undead humanoid voice, not an animal call.",
  "Kelp_Zombie_Leap": "One powerful human body push off from firm ground, compact foot release and short rising air movement.",
  "Kelp_Zombie_Grab": "Repeated frantic zombie jaw snaps, two or three distinct KARDEUK KARDEUK wet tooth-and-fiber crunches during the grab. Tight close organic chewing contacts, no animal bark or vocal.",
  "Kelp_Zombie_Fall": "One heavy humanoid landing followed by one small dry bone-like tok and short settling body contact.",
  "Kelp_Zombie_Stagger_In": "One interrupted low zombie groan, vocal pressure suddenly collapses, no impact.",
  "Kelp_Zombie_Stagger_Out": "One short recovering human zombie throat sound, low hoarse vowel regains pressure, no retch or bite.",
  "Kelp_Zombie_Death": "One low human zombie groan weakening to silence, rough damp resonance, no body contact.",
  "Kelp_Zombie_Body_Fall": "One limp humanoid torso dropping onto concrete, broad compact thud with subtle damp kelp settling.",
  "Body_Sink": "A body already afloat descending under water, small downward suction and brief submerged bubbles, no surface-entry splash.",
  "Quad_Robot_Idle": "Soft small game servo motor hum with two restrained mechanical clicks, seamless quiet loop.",
  "Quad_Robot_Step": "One small robot paw contact, light metal tik and tiny servo movement, short and dry.",
  "Quad_Robot_Alert": "One short gentle electronic recognition blip with a tiny mechanical relay tick.",
  "Quad_Robot_Aim": "Small servo motor smoothly aligning a mechanism, soft whirr and precise lock click at 1.2 seconds.",
  "Quad_Robot_Charge": "A restrained small electric motor increasing pitch for 0.8 seconds, tiny mechanical lock at end.",
  "Quad_Robot_Tumble": "Small quadruped robot losing balance, two uneven joint clicks followed by a short chassis-on-ground clunk.",
  "Quad_Robot_Wall_Hit": "One small steel chassis hitting rigid concrete, firm short metal-and-stone tok, no extended crash.",
  "Quad_Robot_Stagger_In": "One short descending game servo chirp interrupted by a small mechanical click.",
  "Quad_Robot_Stagger_Out": "One gentle rising servo chirp and tidy lock click, short and clear.",
  "Quad_Robot_Shutdown": "Two short distinct soft electronic bell-like beeps, ding-ding, immediately followed by a smooth descending electronic motor tone, dweeeee-woong, fading all the way into silence. One clear game robot shutdown sequence.",
  "Quad_Robot_Body_Fall": "A small metal quadruped folding down, two short joint clacks and one muted body contact."
}
LEGACY_PROMPTS_V1227 = {
  "146": "Two distinct metallic dry trigger ticks, tik tik, separated by a short gap, clean mechanical contact only.",
  "160": "One shoe sole lands in a thin puddle, short chalpak wet contact and tiny droplets.",
  "162": "One abrupt restrained Korean 윽 from the established male voice, clipped 0.15 seconds, no trailing breath.",
  "163": "One abrupt closed-lip Korean 읍 from the established male voice, clipped 0.15 seconds.",
  "164": "One abrupt compressed Korean 큭 from the established male voice, clipped 0.15 seconds.",
  "166": "Close-miked calm human mouth inhalation. One continuous low soft broadband breath, like a deep airy hoo-ooo with the mouth comfortably wide open and the throat relaxed. Smooth quiet low-frequency air texture, no pitched tone. Draw air IN for about two seconds, then silent hold; no outgoing breath.",
  "169": "One short human dodge roll, clothed shoulder contacts firm ground with a compact soft body thump and short jacket friction, a single natural movement.",
  "170": "One brief narrow projectile air pass, short descending whistle, isolated flyby.",
  "171": "A soft low steady electronic zzz aiming tone, fine restrained vibration for one second.",
  "172": "One short narrow pure pitched electronic discharge, quick falling pitch and clean silence."
}

def review27_update(i,e):
    items[i].update(e)
    state['edits'].setdefault(i,{}).update(e)
    if i in state.get('custom_items',{}): state['custom_items'][i].update(e)

def review27_protected(i):
    return any(r.get('id')==i and r.get('status') in ('승인','보류') for r in state['records'])

def review27_moves():
    done=state.setdefault('approved_moves_v1227',{})
    mapping=state.get('ground_combat_v1224',{})
    def move(source,key,target_name,title,folder,usage,prompt):
        if key in done or source not in items: return
        rr=combat_approved(source)
        if len(rr)!=1: return
        target=next((i for i,a in items.items() if a.get('name')==target_name),None)
        if target is None:
            target=combat_new_item(target_name,title,folder,rr[0]['settings']['duration'],prompt,usage)
        if target==source or review27_protected(target): return
        combat_transfer(rr[0],target)
        done[key]=target
    def src(name): return mapping.get(name)
    move(src('Dagger_Heavy_Slash'),'spear','Spear_Heavy_Approved','창 강공격','Combat','창 강공격 승인 원본 재사용','Approved spear heavy attack source.')
    move(src('Kelp_Zombie_Alert'),'chase','Kelp_Zombie_Chase_Voice','좀비 추적소리','Zombie','좀비 추적 울음','Approved zombie chase vocal.')
    if 'chase' in done or not review27_protected(src('Kelp_Zombie_Alert')):
        move(src('Resistance_Impact'),'alert','Kelp_Zombie_Alert','좀비 플레이어 발견','Zombie','좀비 플레이어 발견','Approved zombie alert vocal.')
    move(src('Parry_Success_V3'),'deflect','Weapon_Bounce','무기 튕기는 소리','Combat','무기 튕김','Approved weapon bounce.')
    move(src('Kelp_Zombie_Stagger_Out'),'hurt','Zombie_Hurt','좀비 피격소리','Zombie','좀비 피격 시','Approved zombie hurt vocal.')
    move(src('Body_Sink'),'splash','Kelp_Zombie_Water_Fall','좀비 물에 빠질 때 소리','Zombie','좀비 수면 추락','Approved zombie water entry.')
    move(src('Quad_Robot_Tumble'),'wall','Quad_Robot_Wall_Hit','로봇 벽 충돌','Robot','로봇 벽 충돌','Approved robot wall impact.')
    combat_review_save()

if not state.get('prompt_review_v1227'):
    review27_moves()
if not state.get('prompt_review_v1227'):
    for i,a in list(items.items()):
        name=a.get('name')
        if name=='Player_Roll_End':
            if not review27_protected(i):
                if i not in state.setdefault('hidden_items',[]): state['hidden_items'].append(i)
                items.pop(i)
            continue
        if i=='169':
            review27_update(i,dict(title='플레이어 구르기',reuse='구르기 동작 0.6초, 시작음 원본 사용'))
        if review27_protected(i): continue
        p=GROUND_PROMPTS_V1227.get(name,LEGACY_PROMPTS_V1227.get(i))
        if p is None: continue
        e=dict(prompt=p)
        if name=='Dagger_Heavy_Slash': e.update(duration=.6,reuse='단검 강공격 3타 전체에 1회 재생, 적중음 개별')
        if name=='Kelp_Zombie_Grab': e.update(reuse='잡기 성공 시 반복 깨무는 소리, 실제 피해 판정 변경 금지')
        if name=='Quad_Robot_Shutdown': e.update(duration=1.8)
        review27_update(i,e)
    state['prompt_review_v1227']=True
    combat_review_save()
# Newly reassigned slots are reopened with their new prompt only after a real approval is moved.
for name,key in [('Dagger_Heavy_Slash','spear'),('Resistance_Impact','alert'),('Parry_Success_V3','deflect'),('Kelp_Zombie_Stagger_Out','hurt'),('Body_Sink','splash'),('Quad_Robot_Tumble','wall')]:
    i=state.get('ground_combat_v1224',{}).get(name)
    if key in state.get('approved_moves_v1227',{}) and i in items and not review27_protected(i) and key not in state.setdefault('reopened_v1227',[]):
        review27_update(i,dict(prompt=GROUND_PROMPTS_V1227[name]))
        state['reopened_v1227'].append(key)
combat_review_save()
GROUND_REVIEW_IDS.update(i for i,a in items.items() if a.get('name') in {'Spear_Heavy_Approved','Kelp_Zombie_Chase_Voice','Weapon_Bounce','Zombie_Hurt','Kelp_Zombie_Water_Fall'})
# v1.2.28: latest user-directed sound reuse and targeted revisions.
# Resolve by stable item name, not guessed locally allocated numeric IDs.
def review28_apply():
    done=state.setdefault('review_v1228',{})
    mapping=state.get('ground_combat_v1224',{})
    def src(name):
        return mapping.get(name)
    def take(i,approved_only=False):
        if i not in items: return None
        rr=combat_approved(i)
        if len(rr)==1: return rr[0]
        if rr or approved_only: return None
        if review27_protected(i): return None
        candidates=[r for r in state['records'] if r.get('id')==i and r.get('status')=='검수 대기' and r.get('file') and (BASE/r['file']).is_file()]
        return candidates[0] if len(candidates)==1 else None
    def update(i,e):
        if i in items and not review27_protected(i):
            review27_update(i,e)
    def revise(key,i,e):
        if key in done or i not in items: return
        if review27_protected(i):
            done[key]='보호'
        else:
            update(i,e)
            done[key]=True
    def reuse(key,source,name,title,folder,usage,prompt):
        if key in done or source not in items: return
        r=take(source)
        if r is None: return
        target=combat_new_item(name,title,folder,r['settings']['duration'],prompt,usage)
        if target==source or review27_protected(target): return
        combat_transfer(r,target)
        GROUND_REVIEW_IDS.add(target)
        done[key]=target
    # New heartbeat: generation candidate only; threshold and final cadence not decided.
    if 'heartbeat' not in done:
        heartbeat=combat_new_item('Player_Low_Health_Heartbeat','저체력 심장 두근거림','Player',4.0,
            'Close internal human heartbeat, repeated paired lub-DUB pulses, rounded low chest thumps with a soft mid-low attack, steady urgent rhythm, clearly audible, seamless loop with natural gaps. Heart only.',
            '저체력 상태에서 반복 재생, 발동 체력 기준 및 최종 재생 속도 미확정')
        update(heartbeat,dict(loop=True))
        GROUND_REVIEW_IDS.add(heartbeat)
        done['heartbeat']=heartbeat
    revise('166','166',dict(prompt='One calm deep open-mouth inhalation. Begin almost silent, gradually swell in volume into a low, soft, broad HOOO breath with relaxed throat and no tonal whistle. A single inward airflow for about two seconds, then silent breath hold. No exhale.'))
    revise('176',src('Spin_Slash'),dict(duration=.8,prompt='Three distinct light wooden-axe air sweeps in a single circular attack: shaa, shaa, shaa. Three separate gentle thin air cuts within 0.8 seconds, even weight, short gaps, no contact or heavy bass.',reuse='회전 강공격 3회 휘두르기, 기존 실행시간 0.8초'))
    reuse('steel_farm_1',src('Hammer_Lift'),'Steel_Farming_V1','철골 파밍소리 1','Gathering','철골 파밍 충격음 1, 기존 음원 재사용','Existing steel gathering take.')
    # Reopen the hammer slot only after the specifically selected source is moved.
    if 'steel_farm_1' in done:
        revise('hammer_lift_reopen',src('Hammer_Lift'),dict(prompt='A heavy hammer head deeply wedged in packed earth, wrenched free with a sudden powerful gritty release and falling dirt fragments. No combustion.'))
    revise('178',src('Blunt_Flesh'),dict(prompt='One very satisfying heavy melee body impact: PWHACK. A fast hard slap fused with a compact dense low-mid punch and short fleshy pressure burst. Single sharply defined impact, no long tail.'))
    reuse('hammer_heavy',src('Resistance_Impact'),'Hammer_Heavy_Approved','해머 강공격 소리','Combat','해머 강공격 실행음, 기존 음원 재사용','Existing heavy hammer attack take.')
    reuse('structure_hit',src('Groggy_Bonus_V3'),'Monster_Structure_Attack','몬스터 설치물 공격 소리','Combat','몬스터가 설치물을 공격할 때, 기존 음원 재사용','Existing monster structure attack take.')
    reuse('wood_piece',src('Parry_Fail'),'Wood_Plank_Piece_Attack','나무판자 조각 공격 소리','Combat','나무판자 조각 공격 시, 기존 음원 재사용','Existing wood plank piece attack take.')
    bite,grab=src('Kelp_Zombie_Bite_Hit'),src('Kelp_Zombie_Grab')
    if 'grab_loop' not in done and bite in items and grab in items:
        rr=take(bite,approved_only=True)
        if rr is not None and not review27_protected(grab):
            update(grab,dict(loop=True,reuse='좀비 잡기 성공 중 반복 재생, 기존 승인 물기 원본 사용, 구속 종료 시 중단, 피해 판정 변경 금지'))
            combat_transfer(rr,grab)
            rr['settings']['loop']=True
            state.setdefault('handoff_loop_overrides_v1228',{})[pathlib.Path(rr['file']).name]=True
            done['grab_loop']=grab
    if 'grab_loop' in done or not review27_protected(bite):
        revise('206',bite,dict(prompt='One frightening close organic biting impact: KAR-DDEU-DEUK. A hard tooth contact immediately grinding through tough wet fibrous tissue with three tightly connected jagged crunch pulses, ending in a short tear. One bite event, no voice or repeated chewing.'))
    revise('207',src('Kelp_Zombie_Leap_Tell'),dict(duration=1.1,prompt='A clearly recognizable undead human zombie warning vocal, not an animal. Low hoarse human throat opens with an immediate rough alert rasp, builds into a sustained chilling irregular rattling growl, with dry glottal crackles over damp resonance. Strong readable warning from the very first moment, then abrupt stop.',reuse='도약 잡기 준비 경고음. 생성 길이 1.1초, 기존 전조 0.8초에 맞춰 실행 전 중단; 공격 시간 변경 금지'))
    reuse('steel_farm_2',src('Kelp_Zombie_Body_Fall'),'Steel_Farming_V2','철골 파밍소리 2','Gathering','철골 파밍 충격음 2, 기존 음원 재사용','Existing second steel gathering take.')
    # Swap exactly the selected existing takes, not unrelated historical recordings.
    x,y=src('Quad_Robot_Tumble'),src('Quad_Robot_Stagger_In')
    if 'robot_swap' not in done and x in items and y in items:
        a,b=take(x),take(y)
        if a is not None and b is not None:
            combat_transfer(a,y)
            combat_transfer(b,x)
            done['robot_swap']=True
    revise('225',src('Quad_Robot_Shutdown'),dict(duration=1.8,prompt='A compact game robot powers off. Exactly two short identical dry electronic diagnostic pulses, bip bip, each sharply gated with a tiny silent gap. Immediately a continuous electric motor oscillator winds down in pitch and amplitude, falling smoothly to complete silence. Electronic square-like pulses, not bell strikes, not a melody, no reverberation.'))
    # Exclude newly registered candidates from automatic paid batches.
    GROUND_REVIEW_IDS.update(i for i,a in items.items() if a.get('name') in {'Player_Low_Health_Heartbeat','Steel_Farming_V1','Steel_Farming_V2','Hammer_Heavy_Approved','Monster_Structure_Attack','Wood_Plank_Piece_Attack'})
    combat_review_save()

review28_apply()
# v1.2.29: preserve original required event slots, expose review counts.
def review29_apply():
    done=state.setdefault('review_v1229',{})
    mapping=state.setdefault('ground_combat_v1224',{})
    required_repair=[]
    for event,label,name,duration,description,usage in GROUND_COMBAT_ROWS:
        i=mapping.get(name)
        if i in items: continue
        # Explicitly hidden items remain hidden; report rather than override user choice.
        if i in state.get('hidden_items',[]): continue
        existing=next((j for j,a in items.items() if a.get('name')==name),None)
        if existing is not None:
            mapping[name]=existing
            continue
        j=combat_new_item(name,label,'Zombie' if name.startswith('Kelp_Zombie') else 'Robot' if name.startswith('Quad_Robot') else 'Combat',duration,GROUND_PROMPTS_V1227.get(name,description),'지상 전투 임시 '+event+' / '+usage)
        mapping[name]=j
        required_repair.append(j)
    state['required_repair_v1229']=required_repair
    def src(name): return mapping.get(name)
    def change(key,name,prompt,**kw):
        i=src(name)
        if key in done or i not in items: return
        if review27_protected(i): return
        review27_update(i,dict(prompt=prompt,**kw))
        done[key]=True
    change('176','Spin_Slash','One single substantial weighted weapon swing through air: a deep rounded HWOONG, broad low-mid air displacement with a short clean acceleration and decay. Dry close Foley, no impact, no three-swing sequence.',reuse='회전 베기 휘두르기, 기존 0.8초 실행시간 유지')
    change('177','Hammer_Lift','A heavy hammer head embedded in tightly packed dry soil is ripped free with force. Start with gritty stones and packed dirt dragging, then one powerful PWHUFF of dry dust and loose earth expelled as the head releases, followed by a few tiny falling stones. Earth and air displacement only, no combustion or gunshot.')
    for k in range(1,4):
        change('groggy'+str(k),'Groggy_Bonus_V'+str(k),
            'One compact cannon-like melee critical impact accent: immediate sharp punchy attack and a round substantial low-frequency thump together, crisp and satisfying, fast dry decay. Audible '+str(.16+.02*k)+' seconds, one hit only. No actual cannon firing, explosive crack, long rumble or metallic ring.')
    # Retain the wood-plank event and the parry-failure event, independently of reuse.
    if 'energy_empty' not in done:
        i=src('Parry_Fail')
        if i in items:
            approved=combat_approved(i)
            pending=[r for r in state['records'] if r.get('id')==i and r.get('status')=='검수 대기' and r.get('file') and (BASE/r['file']).is_file()]
            r=approved[0] if len(approved)==1 else pending[0] if not review27_protected(i) and len(pending)==1 else None
            if r is not None:
                target=combat_new_item('Work_Machine_Energy_Empty','작업기계 에너지 없음','Machine',r['settings']['duration'],'Existing energy empty take.','작업기계 에너지 소진 시')
                if not review27_protected(target):
                    combat_transfer(r,target)
                    done['energy_empty']=target
    if 'energy_empty' in done:
        change('195_reopen','Parry_Fail','One short steel plate buckling under pressure, dry metallic crumpling with a compact kink, no successful ringing clash.')
    change('206','Kelp_Zombie_Bite_Hit','One forceful grinding of clenched hard human-like zombie teeth against each other: KRA-DDEU-DEUK. Several tightly connected coarse tooth-on-tooth grinding clicks under strong jaw pressure, dry hard enamel scrape with slight damp organic texture. One short continuous grind, no animal growl or voice.')
    change('225','Quad_Robot_Shutdown','A clean tonal electronic shutdown sequence, beginning immediately with two clearly audible separate high pitched pure sine-like PING sounds. First ping at 0.00 seconds, second at 0.22 seconds, both short and identical. At 0.44 seconds begin a smooth lower pitched electronic motor tone gliding steadily downward and fading to complete silence. Only these three tonal events, clean silence between the first two. No noise, static, crackle, bell resonance or music.',duration=1.8)
    GROUND_REVIEW_IDS.update(mapping.values())
    GROUND_REVIEW_IDS.update(i for i,a in items.items() if a.get('name')=='Work_Machine_Energy_Empty')
    combat_review_save()

review29_apply()
# v1.2.30: review only unapproved/unheld slots; preserve required original events.
REVIEW30_PROMPTS = {
  "Dagger_Heavy_Slash": "Three individually audible razor-like air cuts from a short knife, SAK SHAK SAK, three narrow crisp transients separated by short silence, total 0.6 seconds. Light blade movement only.",
  "Spin_Slash": "One substantial weighted weapon swing: rounded low-mid HWOONG air displacement, accelerates and decays naturally in one clean arc. Dry close movement.",
  "Hammer_Lift": "A heavy hammer head deeply lodged in compacted soil is forcefully pulled out. Gritty stone drag builds resistance, then one powerful dry PWHUFF of displaced dust and earth, tiny falling stone tail. Earth Foley, not a blast.",
  "Blunt_Flesh": "One immediate PWHACK melee body hit, sharp broad slap and dense low-mid punch fused into one short tactile burst.",
  "Blunt_Metal": "A weighted steel tool strikes a thick steel frame once: hard low clonk with a short damped metallic vibration.",
  "Pierce_Flesh": "Two closely spaced deep soft punctures, PUK PUK, each a compact wet entry pop against dense tissue.",
  "Pierce_Metal": "One focused steel point striking a rigid metal plate, hard pinpoint tick and rapidly damped metallic resonance.",
  "Slash_Flesh": "One crisp SAK blade edge cut through taut damp fibrous tissue, thin sharp slicing transient and tiny soft release.",
  "Slash_Metal": "One rapid KISHIK stroke of hard steel scraping across a steel edge, bright dry abrasion and immediate cutoff.",
  "Weakness_Accent": "One precisely focused impact sweetener: a sharp midrange crack tightly fused with a rounded powerful low punch, dry short decay.",
  "Resistance_Impact": "One weapon blow losing its energy against a resistant surface, dense muted tok with a tiny hard rebound click.",
  "Groggy_Bonus_V1": "One compact cannon-weight melee accent, crisp immediate punch over a rounded deep thump, 0.18 seconds, fast dry decay, no actual weapon discharge.",
  "Groggy_Bonus_V2": "One compact cannon-weight melee accent, firm sharp leading crack and substantial rounded bass body, 0.20 seconds, fast dry decay, no actual weapon discharge.",
  "Groggy_Bonus_V3": "One compact cannon-weight melee accent, tightly fused hard attack and deep body punch, 0.22 seconds, no actual weapon discharge.",
  "Guard_Flesh": "One braced guard absorbing a padded body strike: short dense dull thud with a hard edge, damped at 0.2 seconds.",
  "Guard_Metal": "One ordinary steel guard contact: solid muted clonk, short choked metal resonance at 0.2 seconds.",
  "Guard_Projectile": "One small fast hard object stopped by a rigid guard, crisp pinpoint tick and short muted knock, 0.2 seconds.",
  "Parry_Success_V1": "One clean perfect deflection: bright immediate steel CHING, clear narrow high resonance, satisfying natural decay within 0.5 seconds.",
  "Parry_Success_V2": "One clean perfect deflection: firm bright steel CLING with clear upper-mid ring decaying within 0.5 seconds.",
  "Parry_Success_V3": "One clean perfect deflection: sharp steel attack and brief sparkling resonance, 0.5 seconds, no melody.",
  "Parry_Fail": "A missed-timing sword defense. Two steel blades collide off-center once with a dull low KLANG, then the defending blade slips under pressure with a brief dry rough metallic skid. The vibration is choked immediately. Total audible 0.25 to 0.35 seconds; a clear unsuccessful defense, not a broken weapon, no bright ringing.",
  "Guard_Break": "A braced guard gives way under one heavy blow: blunt deep knock and a short loose hardware rattle, 0.4 seconds.",
  "Player_Death": "One restrained final weakening effort from the established adult male performer, short voiced throat release fading cleanly, no long moan.",
  "Broken_Weapon_Fail": "One loose broken wooden handle shifting against its fitting, compact hollow click and small rattle, no fresh fracture.",
  "Kelp_Zombie_Idle": "A short low human-derived undead groan, rounded hoarse vowel with a subtle damp throat vibration, restrained.",
  "Kelp_Zombie_Step": "One heavy humanoid foot plants on concrete, broad flat contact and a tiny damp kelp-fiber peel.",
  "Kelp_Zombie_Alert": "One distinct low hoarse human zombie recognition groan, sudden opening of the vowel and firm cutoff.",
  "Kelp_Zombie_Claw_Tell": "One short tightening hoarse humanoid zombie throat rasp, clear warning from onset, 0.5 seconds.",
  "Kelp_Zombie_Claw_Swing": "One rapid dry SHRAK rake of hard fingernails, sharp scratchy edge through air, no target contact.",
  "Kelp_Zombie_Bite_Tell": "One low human zombie warning growl gathering rough throat pressure for 0.8 seconds, stops before contact.",
  "Kelp_Zombie_Jaw": "One compact human-like jaw snap, hard tooth clack followed by a tiny damp hinge movement.",
  "Kelp_Zombie_Bite_Hit": "A single forceful undead humanoid bite: hard teeth clamp down, one sharp enamel fracture tick immediately followed by a dense KRA-DDEU-DEUK grinding crunch as the fractured teeth bite through tough wet fibrous tissue. Tight connected pressure pulses, short tearing release, no chewing afterward.",
  "Kelp_Zombie_Leap_Tell": "One unmistakable humanoid zombie warning call, immediate low hoarse alert rasp expanding into sustained irregular glottal rattles with a damp throat resonance. Chilling and readable from onset; no animal voice.",
  "Kelp_Zombie_Leap": "One powerful humanoid push off firm ground, compact foot release followed by short ascending air displacement.",
  "Kelp_Zombie_Grab": "Repeated close undead jaw crunches, KARDEUK KARDEUK, wet hard tooth and fibrous compression, suitable for the grab interval.",
  "Kelp_Zombie_Fall": "One heavy humanoid landing, compact body thud followed immediately by a small dry bone-like TOK and brief settling contact.",
  "Kelp_Zombie_Stagger_In": "One interrupted low human zombie groan, throat pressure collapsing abruptly into silence.",
  "Kelp_Zombie_Stagger_Out": "One short recovering hoarse human zombie vocal, low vowel slowly regains pressure then stops.",
  "Kelp_Zombie_Death": "One low hoarse humanoid zombie vocal weakening into silence, damp resonance, no body fall.",
  "Kelp_Zombie_Body_Fall": "One limp heavy humanoid torso collapsing on concrete, compact broad thud and subtle wet kelp settling.",
  "Body_Sink": "One body already afloat sinking below the water surface, small downward displacement and brief submerged bubbles.",
  "Quad_Robot_Idle": "Quiet stylized small servo idle: a low soft electric whirr and two restrained intermittent mechanical clicks, seamless and unobtrusive.",
  "Quad_Robot_Step": "One small robotic paw contact, quiet compact metal tik with a tiny servo adjustment.",
  "Quad_Robot_Alert": "One short gentle electronic recognition blip, distinct compact tone and a small relay click.",
  "Quad_Robot_Aim": "One small electric servo aligns a mechanism with a gentle whirr and one precise lock click at 1.2 seconds.",
  "Quad_Robot_Charge": "One restrained small electric motor pitch rise over 0.8 seconds, ends with a tiny mechanical lock.",
  "Quad_Robot_Tumble": "One small quadruped robot stumbles, two asymmetric joint clicks and a short chassis-on-ground clunk.",
  "Quad_Robot_Wall_Hit": "One small metal chassis hits concrete, firm short stone knock fused with a muted metallic clink.",
  "Quad_Robot_Stagger_In": "One short descending game servo tone interrupted by a small mechanical click.",
  "Quad_Robot_Stagger_Out": "One short gentle rising servo tone and tidy mechanical lock click.",
  "Quad_Robot_Shutdown": "Two separate short identical high electronic pings, then a smooth downward electronic power-off tone fading to silence. Clean tonal events only, no static or bell resonance.",
  "Quad_Robot_Body_Fall": "One small four-legged metal chassis folds down, two compact joint clacks and one muted body thud.",
  "Player_Low_Health_Heartbeat": "Internal heartbeat, repeated paired lub-DUB chest pulses with rounded low body and a clear soft mid-low attack, consistent spacing and seamless loop.",
  "Steel_Farming_V1": "One firm mining-tool strike against a thick steel structural beam, compact solid metallic impact and brief frame vibration.",
  "Steel_Farming_V2": "One alternate mining-tool strike on a steel structural beam, firm hard contact and a short metallic body, no long ring.",
  "Hammer_Heavy_Approved": "One heavy hammer attack execution, weighted low-mid air displacement with a firm accelerating swing, no separate target impact.",
  "Monster_Structure_Attack": "One strong monster blow against a rigid built structure, compact weighty impact and brief material vibration.",
  "Wood_Plank_Piece_Attack": "One rough wooden plank fragment swung as a weapon, short dry woody swish and subtle flexible edge.",
  "Work_Machine_Energy_Empty": "One brief work-machine energy-empty signal, two compact dry electronic ticks followed by a stopped mechanism.",
  "Spear_Heavy_Approved": "Two fast straight spear thrust air movements, narrow pointed swishes with separate starts and clean stops.",
  "Kelp_Zombie_Chase_Voice": "One urgent short humanoid zombie pursuit groan, low rough vowel with rising breath pressure, no animal call.",
  "Weapon_Bounce": "One weapon glancing off a hard surface, sharp steel contact and a short bright rebound tick.",
  "Zombie_Hurt": "One abrupt clipped humanoid zombie pain rasp, low coarse throat vibration and immediate stop.",
  "Kelp_Zombie_Water_Fall": "One heavy humanoid body enters seawater, dense single splash and a short settling water tail.",
  "Kelp_Zombie_Ranged_Vomit": "One forceful short undead humanoid retch with a compact wet expulsion, isolated event."
}
REVIEW30_LEGACY = {
  "146": "Two separate crisp metal trigger ticks, tik tik, close dry mechanical contact with a tiny silent gap.",
  "160": "One shoe presses into a shallow puddle on hard ground, a compact chalpak sole splash and tiny droplets.",
  "162": "One clipped natural Korean 윽 effort burst from the established adult male performer, abrupt onset and stop, about 0.15 seconds.",
  "163": "One clipped Korean 읍 effort burst from the same established male performer, tight closed lips, about 0.15 seconds.",
  "164": "One clipped Korean 큭 effort burst from the same established male performer, brief throat compression, about 0.15 seconds.",
  "166": "One calm deep inward mouth breath. Almost silent at first, slowly swells into a broad low warm HOOO airflow with relaxed open throat, then silent hold. Continuous inward airflow, no pitched whistle or outward breath.",
  "169": "One compact clothed human dodge roll on firm ground, shoulder contact with connected jacket friction and body weight, one 0.6-second motion.",
  "170": "One sharp narrow projectile air flyby, short downward Doppler sweep and immediate silence.",
  "171": "One low steady soft electronic zzz aiming tone, restrained narrow oscillator vibration.",
  "172": "One thin clean electronic pew discharge, steep falling pitch, short decay and immediate silence."
}
def review30_apply():
    done=state.setdefault('review_v1230',{})
    mapping=state.get('ground_combat_v1224',{})
    source=mapping.get('Hammer_Lift')
    if 'hammer_normal' not in done and source in items:
        approved=combat_approved(source)
        pending=[r for r in state['records'] if r.get('id')==source and r.get('status')=='검수 대기' and r.get('file') and (BASE/r['file']).is_file()]
        r=approved[0] if len(approved)==1 else pending[0] if not review27_protected(source) and len(pending)==1 else None
        if r is not None:
            target=combat_new_item('Hammer_Normal_Alternate','해머 일반 공격 (차지 없음)','Combat',r['settings']['duration'],'One uncharged normal hammer strike, existing reviewed take.','일반 공격, 차지 없음, 기존 177 음원 재사용; 기존 134 및 177 항목 유지')
            if not review27_protected(target):
                combat_transfer(r,target)
                done['hammer_normal']=target
                GROUND_REVIEW_IDS.add(target)
    # New/reopened slots are updated once. Existing approval or hold always wins.
    revised=done.setdefault('revised',[])
    for i,a in list(items.items()):
        if i in revised or i in state.get('hidden_items',[]) or review27_protected(i): continue
        name=a.get('name')
        p=REVIEW30_PROMPTS.get(name,REVIEW30_LEGACY.get(i))
        if p is None: continue
        e=dict(prompt=p)
        if name=='Parry_Fail': e.update(duration=.5,influence=.65,reuse='패링 실패, 실제 청취 0.2~0.4초, 성공 공명 및 가드 브레이크와 구분')
        if name=='Kelp_Zombie_Bite_Hit': e.update(influence=.7)
        if name=='Quad_Robot_Shutdown': e.update(duration=1.8,loop=False,reuse='삥 2회 뒤 전원 정지, 로컬 WAV 생성 지원 (API 미사용)')
        review27_update(i,e)
        revised.append(i)
    combat_review_save()
review30_apply()


# v1.2.31: material-aware Foley review. Never change an approved/held event
# or a recorded take; new prompts take effect only on the next manual generation.
REALISM31_EXACT = {
    "Male_Hurt_V2": "Close natural adult male effort voice, a quick involuntary Korean 읍 sound through tightly closed lips: sudden compressed diaphragm and chest pressure, a slight rough throat catch, then immediate breath cutoff. About 0.15 seconds of voice, no words, screaming, impact, or theatrical reverb.",
    "Hammer_Lift": "Heavy steel hammer head stuck deep in compacted soil. A strained gritty scrape of stone against the head, a sudden forceful PWHUFF as dry earth and dust are ripped free, then several tiny pebbles scatter and gritty grains fall. A connected heavy upward pull, not an explosion or a swing.",
    "Groggy_Bonus_V1": "Weighty jaunty cannon-like melee bonus: a crisp explosive pressure crack locks into a deep rounded punch, then a tiny tight air-pressure release with a clean dry cutoff. One satisfying compact hit accent; no firearm mechanism, projectile, ringing or long tail.",
    "Groggy_Bonus_V3": "A punchy cannon-like melee accent with a slightly deeper compressed body: a rapid sharp pop, strong low pressure bloom, and short clean air release. Weighty and brisk, not a literal gunshot, no echo or metal ring.",
    "Guard_Break": "A heavy blow overwhelms a braced weapon guard: a blunt solid impact, a strained metallic or wooden guard flex, then a rough sliding release and loose grip hardware rattling as the stance gives way. One abrupt connected loss of resistance, no weapon shattering or second attack.",
    "Kelp_Zombie_Body_Fall": "A limp heavy humanoid collapses onto concrete. Knees and torso contact in quick succession within one fall, a hollow dense body thud with a small joint clack, wet kelp and clothing slap and drag briefly against the floor, then stillness. No death cry or water entry.",
    "Body_Sink": "A heavy body already floating slips beneath seawater: low inward slosh, water folds over the body with a hollow submerged glug, a few trapped bubbles escape and rise, gentle surface ripples settle. No falling impact or fresh splash.",
    "Water_Column_Green": "A small focused upward jet of seawater: tight pressurized pop, a thin rising column of actual water with a bright fine spray, then delicate droplets patter back. Compact fresh wet detail, no explosion, wind or magic.",
    "Water_Column_Yellow": "A medium forceful upward seawater column: pronounced wet pressure burst, a thicker rushing sheet of ascending water and scattered spray, followed by several distinct falling drops. More mass than the small jet, not an explosion.",
    "Water_Column_Red": "A powerful large seawater column punches upward: deep wet displacement under an immediate broad splash, thick rushing water and dense high spray, then heavier droplets cascading back to the surface. Powerful natural water, no fiery explosion or synthetic boom.",
    "Jump_Body_Drips": "Water running off a wet fish body after it leaves the sea: several irregular small streams peel off scales, separate droplets flick loose and patter down. Brief movement-linked wet Foley, no new water entry, no huge splash.",
    "Charge_Start": "The beginning of a held melee charge: a short restrained low pressure cue swells as the grip tightens, a tiny dry friction edge and a rising airy tonal body, then remains unresolved. Clear anticipation only, no hit, full-charge confirmation or melody.",
    "Charge_Full": "A confident short full-charge confirmation: concentrated low energy resolves into a crisp brighter snap with a compact resonant body and immediate decay. Distinct completed cue, no attack impact, no long power-up sweep.",
    "Equip_Hammer": "A heavy hammer being brought into ready position: rough handle shifts against glove, weighty steel head and attachment briefly clack against carrying hardware, then a firm grip settles. Heavy but natural close equipment Foley, no swing or target hit.",
    "Knockback_Wall_Hit": "A body thrown against a rough concrete wall: dense cloth-covered torso impact, a sharp gritty contact with concrete and a short scraping cloth and loose dust tail as momentum stops. One hard wall collision, no extra attack or falling footsteps.",
    "Parry_Dagger_Flick": "One brief fast defensive wrist flick with a short dagger: narrow clean blade air cut, tiny handle and glove shift as direction changes, abrupt aerodynamic release. Not a successful blade collision, no metallic chime or target impact.",
    "Player_Land_Raft": "A player lands on a wooden raft: two close sole contacts read as one landing, damp boards compress and creak, rope lashings briefly strain, then the floating platform settles with a small water lap. No footsteps after landing.",
    "Pistol_Signal": "A short isolated pistol signal report: immediate dry pressure crack, compact low-mid report, tiny air tail. Distinct alerting report without music, voice or extra shots.",
    "Fishing_HitLow": "A compact underwater low-frequency hit accent for an ordinary fishing strike: dense rounded water pressure pulse, soft wet attack and short muffled bubble texture, quick decay. No separate splash, musical note or long cinematic rumble.",
    "Fishing_CritLow": "A stronger compact underwater critical-hit accent: fast hard pressure onset, weighty low-end water compression and a short turbulent wet release. More immediate and powerful than the ordinary hit, no long rumble or separate second splash.",
}
REALISM31_ID = {"163":"Male_Hurt_V2","177":"Hammer_Lift","186":"Groggy_Bonus_V1","188":"Groggy_Bonus_V3","196":"Guard_Break","214":"Kelp_Zombie_Body_Fall","215":"Body_Sink","249":"Water_Column_Green","250":"Water_Column_Yellow","251":"Water_Column_Red","252":"Jump_Body_Drips","254":"Charge_Start","255":"Charge_Full","265":"Equip_Hammer","266":"Knockback_Wall_Hit","270":"Parry_Dagger_Flick","272":"Player_Land_Raft","301":"Pistol_Signal","315":"Fishing_HitLow","316":"Fishing_CritLow"}
# Match actual local names and labels, not guessed numeric IDs for unknown custom slots.
REALISM31_FAMILIES = [
    (("partbreak_robot","robot_partbreak","로봇 부위","로봇부위","로봇 파괴","기계 부위"), [
        "A robot limb is violently damaged: heavy denting steel impact, buckling and crunch of layered scrap panels, several taut copper wires snap with dry ticks, then a strained glitching electronic pain yelp mixed with brief real electrical arcing. Short broken servo rattle resolves as the damaged limb stops, no human cry or generic explosion.",
        "Mechanical joint failure from a hard blow: sharp chassis fracture and folding sheet metal, a gritty gear skid, cable strands tear under tension with bright electrical snaps, followed by a painful modulated electronic shriek that breaks into a brief servo stutter. Compact connected destruction, no music or static bed.",
        "A robot appendage breaks loose: dense scrap-metal crushing and twisting, a distinct bracket crack followed by ripping cable insulation and tiny sparking pops, then a descending distressed electronic vocal squeal and abrupt dead mechanical cutoff. Not a clean clang or full-machine shutdown."]),
    (("partbreak_zombie","zombie_partbreak","좀비 부위","좀비부위","좀비 파괴"), [
        "A zombie limb suffers a heavy localized break: tough damp flesh compresses with a wet slap, underlying bones crack sharply and crush in a short dense crunch, ligaments and sinew tear with a fibrous wet pull. Tiny damp release and a clipped hoarse undead pain rasp. One connected break, no prolonged chewing or gore ambience.",
        "A violent localized zombie bone fracture: a thick wet body impact, two close irregular brittle bone cracks followed by grinding fragments under pressure, taut flesh and tendons rip with a sticky fibrous tear, then a short strained undead throat rasp. No separate repeated attack.",
        "A zombie joint breaks with heavy flesh compression, a distinct sharp bone snap, a rough cascading crush of smaller brittle fragments and a short wet tendon tear, ending in a brief ragged pain exhalation. Close tactile anatomical Foley, not a dry wood crack or generic thump."]),
    (("partbreak_creature","creature_partbreak","생명체 부위","생물 부위","생명체부위","물고기 부위","어류 부위"), [
        "A large fish or wet creature body part breaks: dense wet impact through slippery skin, distinct internal bone or cartilage crack, compressed flesh crunch and fibrous tissue separation, a small wet release. Natural localized marine-animal Foley, no human cry or metallic clash.",
        "A forceful localized fracture in a wet creature: taut skin stretches, firm cartilage and bone snap irregularly, wet fibrous flesh tears and recoils, a brief spray of moisture. Compact and organic, not a generic water splash.",
        "Heavy crushing break in a thick wet marine creature limb: deep gelatinous body compression, loud brittle internal bone crack and crunchy fragments, short tearing sinew and wet scale friction ending abruptly. No human voice, wood splitting or huge splash."]),
    (("impact_pierce","pierce_flesh","찌르기 적중","찌르기 타격","찌르기 피격","찌르기 명중","찌르기 충돌"), [
        "A sharp point impacts a target: quick focused entry snap with dense localized resistance, a short material-specific friction and release. Keep the original target material; close single stabbing impact, not a swing or a second hit.",
        "A firm precise piercing hit: narrow hard onset, compressed material under the point and a tiny dragging release as penetration stops. Match the specified target rather than adding an unrelated clang.",
        "A forceful pointed melee impact with a tight sharp entry pop, substantial body force and a short tactile scrape or fibrous friction within the same contact. Target material stays as specified; no air swing or long tail."]),
    (("impact_slash","slash_flesh","베기 적중","베기 타격","베기 피격","베기 명중","베기 충돌"), [
        "A sharp moving edge hits and slices the target: distinct narrow cutting attack, rough sustained contact through the specified material, then a crisp release. For flesh, use damp fibrous tearing and a tiny wet slap; for metal, dry abrasive scrape and shavings. Only the stated target, one cut.",
        "A decisive diagonal blade contact: quick edge bite followed by a dense short slicing texture through the target and a clean material-specific release. Match flesh, metal or other material stated in the original event; no long whoosh or blunt-only thump.",
        "A fast forceful blade strike that bites into material: sharp SRAK onset, a brief ragged cut and friction with tactile body weight, then cutoff. Preserve the actual target; no extra strike or ringing unless metal warrants it."]),
    (("impact_blunt","blunt_flesh","둔기 적중","둔기 타격","둔기 피격","둔기 명중","둔기 충돌","타격 적중"), [
        "A heavy blunt strike: broad sharp contact, dense compression of the specified target and a short tactile residual vibration. Flesh has a wet slap and body thump; metal has a denting clunk and damped vibration; use only the stated material. One blow, no fracture unless specified.",
        "A forceful close blunt hit with a crisp front edge and substantial low-mid weight, followed by short target deformation and settling. The material is audible rather than a generic bass drum. No additional attack.",
        "A weighted impact: compact hard leading crack, deep force transfer into the stated target, tiny material-specific rattle or compression release. Short and physical, no unrelated effect."]),
    (("impact_weak","weakness_","약점 적중","약점 타격","약점 보조"), [
        "A precise weakness-hit accent: tight bright contact crack, deep concentrated force pulse and brief compressed material vibration. Fast satisfying release, reads above normal impact without adding a second blow or a musical chime.",
        "A strong precise weakness accent: hard bright snap over a dense rounded low punch, short air pressure release and rapid cutoff. Keep the base hit distinct; no long boom.",
        "A sharp rewarding weak-point hit layer with crisp upper-mid attack, tightly compressed low pressure and a brief tactile decay. No separate strike or melody."]),
    (("pieceland","piece_land","파괴 조각","파편 착지","부위 착지","부위 낙하","파편 떨어","조각 떨어"), [
        "A detached piece falls and contacts the stated ground: distinct first impact, one small irregular rebound or secondary contact, then short realistic friction and settling. Flesh is damp and heavy, metal clanks and rattles, stone or wood scrapes; use only the actual piece and ground specified. No new fracture or attack.",
        "A detached fragment lands from a short fall: material-specific solid contact, a lighter follow-up bounce or flop and trailing scrape before it settles. Preserve the described fragment material and surface, not a generic debris avalanche.",
        "A single detached fragment lands heavily, briefly shifts or rolls, then comes to rest. Audible substrate contact and a small texture-specific tail; match the actual metal, organic, stone or wood piece, no new break."]),
    (("impact_metal","pierce_metal","slash_metal","blunt_metal","금속 적중","금속 타격","강철 타격","로봇 적중","로봇 피격"), [
        "Close weapon contact against rigid metal: a hard initial attack followed by real deformation or abrasion appropriate to the attack, a compact damped chassis vibration and a tiny loose hardware tick. No flesh sound, prolonged bell ring or complete part break."]),
    (("impact_resist","resistance_impact","저항 적중","저항 타격","저항음","내성"), [
        "A melee hit is resisted: hard initial contact, force dies into the dense surface with a muted compressed knock, followed by a brief realistic rebound or scrape. No break or triumphant chime."]),
    (("impact_guard","guard_","막기","가드"), [
        "A defensive contact transfers force into the stated guard: sharp contact, braced material flex and short damped vibration or slip depending on whether the original event succeeds or fails. No additional attack; preserve the original defense outcome."]),
    (("impact_armor","armor_impact","장갑 타격","갑옷","방어구 적중"), [
        "A strike meets protective hard armor: a sharp surface contact, short strained plate flex or dense damped vibration with tiny fastener rattle. Energy stays at the armor, no flesh cut or armor destruction unless the original event requires it."]),
    (("impact_groggy","groggy_bonus","그로기"), [
        "A brisk heavy cannon-like hit accent: immediate crisp pressure crack, deep rounded punch and a short satisfying compressed air release. No extra attack, no firearm mechanics or extended reverb."]),
    (("impact_flesh","hit_flesh","살 타격","살 적중","생명체 적중","생명체 피격"), [
        "A close hit on dense organic tissue: sharp wet contact, weighted flesh compression or cutting friction corresponding to the stated attack, and a small fibrous release. No bone break unless part destruction is specified."]),
    (("impact_","타격","적중","피격","충돌"), [
        "A close physical impact with a distinct onset, material-specific deformation or friction under force, then the short natural residual vibration or settling of that exact target. Match the existing attack and target, do not add a fracture or voice unless specified."]),
]
def realism31_prompt(i,a):
    name=str(a.get('name',''))
    title=str(a.get('title',''))
    usage=str(a.get('reuse',''))
    old=str(a.get('prompt','')).strip()
    key=name if name in REALISM31_EXACT else REALISM31_ID.get(i) if name==REALISM31_ID.get(i) else None
    if key:
        return REALISM31_EXACT[key], 'exact'
    # Prefer names and title, then usage, to identify families of locally added events.
    context=(name+' '+title).casefold()
    import re
    version=re.search(r'(?:_v|variation\s*|[ _-])([123])(?:\b|$)',name,re.I)
    if not version: version=re.search(r'\s([123])\s*$',title)
    n=int(version.group(1))-1 if version else 0
    for text in (context,(context+' '+usage.casefold())):
        for tokens,prompts in REALISM31_FAMILIES:
            if any(token in text for token in tokens):
                # The new compound-break direction supersedes old simplistic prompts;
                # preserve the locally configured duration and loop outside the text.
                if tokens[0].startswith('partbreak_'):
                    return prompts[n%len(prompts)], 'family'
                # Unknown local definitions retain their exact event/material/timing in the prompt.
                return ('Event reference (identify material and action; use the revised execution below): '+old+'\nRealistic execution: '+prompts[n%len(prompts)]+' Preserve the event timing and stated material; no unrelated sound, music or ambient bed.'), 'family'
    # For other locally defined events, keep source semantics and add physical recording direction
    # instead of inventing an event based on ID. No audio or status changes.
    if a.get('loop'):
        detail='Make the described source continuous and physically plausible: overlapping fine natural texture, small irregular changes in force and material, consistent perspective, smooth seamless loop without a distinct start or stop.'
    elif any(t in context for t in ('ui','signal','alert','warning','알림','경고','신호','전자','beep')):
        detail='Make the described signal read clearly with a precise onset, distinct tonal or mechanical body appropriate to the source, and a short clean decay; retain the specified pulse count, timing and pitch direction.'
    elif any(t in context for t in ('voice','hurt','groan','breath','vocal','울음','목소리','호흡','숨소리','신음')):
        detail='Use a believable close voice or breath: natural airflow, throat or mechanical resonance appropriate to this exact character, pressure change and realistic release. Match the specified performer, expression and timing.'
    else:
        detail='Record this exact physical action as connected realistic Foley: the initial movement or contact, the audible force on the specified source and materials, and their natural short release or settling. Include genuinely relevant simultaneous and successive textures, not a generic single effect; do not invent extra actions.'
    return (old+'\nRealistic execution: '+detail+' Preserve the original event, target, material, timing and exclusions. No unrelated music or ambience.'), 'context'

def realism31_apply():
    if state.get('realism_review_v1231') is not None: return
    report={'exact':[], 'family':[], 'context':[]}
    for i,a in list(items.items()):
        if i in state.get('hidden_items',[]) or review27_protected(i): continue
        p,kind=realism31_prompt(i,a)
        # Preserve duration, loop, label, usage and all original generation records.
        # Stronger prompt adherence, except for procedural shutdown whose generator ignores it.
        review27_update(i,{'prompt':p,'influence':max(float(a.get('influence',.3)),.55)})
        report[kind].append(i)
    state['realism_review_v1231']=report
    combat_review_save()

realism31_apply()

def shutdown_local_wav(path):
    import math, wave, struct
    sr=44100
    samples=[]
    for n in range(round(sr*1.8)):
        t=n/sr
        y=0.0
        for start in (0.0,.22):
            x=t-start
            if 0<=x<.12:
                env=min(1,x/.006,(.12-x)/.012)
                y+=.40*env*(math.sin(2*math.pi*1120*x)+.12*math.sin(2*math.pi*2240*x))
        x=t-.44
        if 0<=x<1.25:
            # Continuous phase with a falling frequency, no random noise.
            phase=2*math.pi*(760*x-290*x*x/1.25)
            env=min(1,x/.025)*max(0,1-x/1.25)**1.5
            y+=.26*env*(math.sin(phase)+.10*math.sin(2*phase))
        samples.append(round(max(-1,min(1,y))*32767))
    with path.open('xb') as raw:
        with wave.open(raw,'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes(struct.pack('<'+'h'*len(samples),*samples))
def save():
    tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(STATE)
# v125: source-derived previews, no paid generation.
def build_reward_previews():
    import array, wave, math
    if state.get('review_v128'): return
    sr=44100
    for i,duration,notes in [('118',1.22,[(196,.0),(440,.10),(659.255,.20),(880,.30)]),('119',1.36,[(196,.0),(440,.10),(659.255,.20),(880,.30),(987.767,.40)])]:
        a=items[i].copy()
        dst=DATA/'Processed'/('SFX_'+i+'_New_Motif_v128.wav')
        dst.parent.mkdir(parents=True,exist_ok=True)
        y=[0.0]*round(sr*duration)
        for freq,onset in notes:
            offset=round(onset*sr)
            for k in range(offset,len(y)):
                t=(k-offset)/sr
                env=(1-math.exp(-t/.028))*math.exp(-t/.24)*min(1,(len(y)-1-k)/(.075*sr))
                p=2*math.pi*freq*t
                y[k]+=env*(math.sin(p)+.16*math.sin(2*p)*math.exp(-t/.13)+.045*math.sin(3*p)*math.exp(-t/.08))
        peak=max(abs(v) for v in y)
        pcm=array.array('h',(round(v/peak*8191) for v in y))
        with wave.open(str(dst),'wb') as w:
            w.setparams((1,2,sr,0,'NONE','not compressed')); w.writeframes(pcm.tobytes())
        with wave.open(str(dst),'rb') as w:
            if w.getnframes()!=len(y) or w.getsampwidth()!=2: raise ValueError('WAV 검증 실패')
        a.update(duration=duration,loop=False,prompt='New synthesized ascending motif; soft onset, no copied waveform.')
        rel=str(dst.relative_to(BASE))
        if not any(r['file']==rel for r in state['records']):
            state['records'].append(dict(id=i,file=rel,status='미검토',settings=a,cost=0,time=datetime.datetime.now().isoformat(),request={'notes':notes,'method':'synthesis'}))
    state['review_v128']=True
    save()
def reward_preview_start():
    try:
        build_reward_previews()
        refresh()
        status.set('118·119 신규 음원 제작 완료')
    except Exception as e:
        status.set('118·119 제작 실패: '+str(e))
def records(i): return [r for r in state['records'] if r['id']==i]
def filename(a,v): return f"SFX_{a['id']}_{a['name']}{'_Loop' if a['loop'] else ''}_{v:02d}.mp3"
def request(a,key):
    body=dict(text=a['prompt'],duration_seconds=a['duration'],prompt_influence=a['influence'],loop=a['loop'],model_id='eleven_text_to_sound_v2' if a['loop'] else 'eleven_text_to_sound_v3')
    req=urllib.request.Request('https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128',data=json.dumps(body).encode(),headers={'xi-api-key':key,'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=180) as res:
        audio=res.read(); cost=res.headers.get('character-cost','미확인')
        if not audio or not (audio.startswith(b'ID3') or (len(audio)>2 and audio[0]==255 and audio[1]&224==224)): raise ValueError('MP3 응답 확인 실패')
        return audio,cost,body
root=tk.Tk(); root.title('SeApocalypse | SFX Manager v1.2.31'); root.geometry('1080x760'); root.minsize(900,650)
style=ttk.Style(); style.theme_use('clam')
key=tk.StringVar(value=os.getenv('ELEVENLABS_API_KEY','')); rate=tk.StringVar(value='40'); status=tk.StringVar(value='대기 — API 호출 없음'); dur=tk.StringVar(); inf=tk.StringVar(); loop=tk.BooleanVar(); title=tk.StringVar(); reuse=tk.StringVar(); busy=False; stop=threading.Event(); events=queue.Queue(); current=None
head=ttk.Frame(root,padding=12); head.pack(fill='x'); ttk.Label(head,text='SeApocalypse SFX Manager',font=('Segoe UI',20,'bold')).pack(anchor='w'); ttk.Label(head,text='ElevenLabs 전용 · Claude 호출 없음 · MP3 원본 보존').pack(anchor='w')
try:
    stored=read_key()
    if stored: key.set(stored)
except Exception:
    status.set('저장된 API 키를 불러오지 못했습니다. 직접 입력하세요.')
def store_clicked():
    value=key.get().strip()
    if not value.startswith('sk_'): messagebox.showwarning('API 키','sk_로 시작하는 실제 API 키를 입력하세요.'); return
    try: write_key(value); status.set('API 키 저장 완료 — 다음 실행 시 자동 입력')
    except Exception: messagebox.showerror('저장 실패','Windows 자격 증명 관리자에 저장하지 못했습니다.')
def delete_clicked():
    if not messagebox.askyesno('API 키 삭제','저장된 API 키를 삭제할까요?'): return
    try: delete_key(); key.set(''); status.set('저장된 API 키 삭제 완료')
    except Exception: messagebox.showerror('삭제 실패','Windows 자격 증명 관리자에서 삭제하지 못했습니다.')
bar=ttk.Frame(root,padding=8); bar.pack(fill='x'); ttk.Label(bar,text='API 키').pack(side='left'); ttk.Entry(bar,textvariable=key,show='*',width=34).pack(side='left',padx=8)
ttk.Button(bar,text='API 키 저장/변경',command=store_clicked).pack(side='left',padx=3)
ttk.Button(bar,text='저장 키 삭제',command=delete_clicked).pack(side='left',padx=3)
ttk.Label(bar,text='예상 초당 크레딧').pack(side='left',padx=5); ttk.Entry(bar,textvariable=rate,width=7).pack(side='left')
main=ttk.Panedwindow(root,orient='horizontal'); main.pack(fill='both',expand=True,padx=12); left=ttk.Frame(main); right=ttk.Frame(main,padding=10); main.add(left,weight=1); main.add(right,weight=2)
tree=ttk.Treeview(left,columns=('name','status'),show='headings',height=25); tree.heading('name',text='효과음'); tree.heading('status',text='상태'); tree.column('name',width=330); tree.column('status',width=85); tree_scroll=ttk.Scrollbar(left,orient='vertical',command=tree.yview); tree.configure(yscrollcommand=tree_scroll.set); tree_scroll.pack(side='right',fill='y'); tree.pack(side='left',fill='both',expand=True)
review_counts=tk.StringVar(value='목록 집계 대기')
ttk.Label(root,textvariable=review_counts,padding=4).pack(fill='x')
for i,a in items.items(): tree.insert('', 'end',iid=i,values=(i+' '+a['title'],'미생성'))
ttk.Label(right,textvariable=title,font=('Segoe UI',16,'bold')).pack(anchor='w'); ttk.Label(right,textvariable=reuse,wraplength=580).pack(anchor='w',pady=5)
prompt=tk.Text(right,height=7,wrap='word',font=('Segoe UI',11)); prompt.pack(fill='x')
opts=ttk.Frame(right); opts.pack(fill='x',pady=8)
for label,var in [('길이(초)',dur),('Influence 0~1',inf)]: ttk.Label(opts,text=label).pack(side='left'); ttk.Entry(opts,textvariable=var,width=7).pack(side='left',padx=5)
ttk.Checkbutton(opts,text='Loop (v2)',variable=loop).pack(side='left')
variants=ttk.Treeview(right,columns=('file','status','cost'),show='headings',height=7)
for c,t,w in [('file','생성 파일',300),('status','상태',90),('cost','청구 헤더',80)]: variants.heading(c,text=t); variants.column(c,width=w)
variants.pack(fill='both',expand=True)
def refresh():
    stop_audio()
    if 'review_counts' in globals():
        approved=sum(any(r.get('status')=='승인' for r in records(i)) for i in items)
        held=sum(not any(r.get('status')=='승인' for r in records(i)) and any(r.get('status')=='보류' for r in records(i)) for i in items)
        missing=sum(i not in items for i in state.get('ground_combat_v1224',{}).values())
        review_counts.set(f'전체 {len(items)} | 승인 {approved} | 보류 {held} | 미완료 {len(items)-approved-held} | 전투 목록 누락 {missing}')
    for i,a in items.items():
        rr=records(i); s='승인' if any(r['status']=='승인' for r in rr) else '보류' if any(r['status']=='보류' for r in rr) else rr[-1]['status'] if rr else '미생성'; tree.item(i,values=(i+' '+a['title'],s))
    # Only approved items move down; generation does not change pending order.
    def order(i):
        rr=records(i)
        return (1 if any(r['status']=='승인' for r in rr) else 0, int(i))
    for pos,i in enumerate(sorted(items,key=order)):
        if tree.index(i)!=pos: tree.move(i,'',pos)
    variants.delete(*variants.get_children())
    if current:
        for r in records(current): variants.insert('','end',iid=r['file'],values=(pathlib.Path(r['file']).name,r['status'],r.get('cost','')))
        if variants.get_children(): variants.selection_set(variants.get_children()[-1])
def select(event=None):
    global current
    if not tree.selection(): return
    current=tree.selection()[0]; a=items[current]; title.set(current+' · '+a['title']); reuse.set('적용 후보: '+a['reuse']); prompt.delete('1.0','end'); prompt.insert('1.0',a['prompt']); dur.set(str(a['duration'])); inf.set(str(a['influence'])); loop.set(a['loop']); refresh()
tree.bind('<<TreeviewSelect>>',select)
def edit():
    a=items[current]; p=prompt.get('1.0','end').strip(); d=float(dur.get()); f=float(inf.get())
    if not p or not .5<=d<=30 or not 0<=f<=1: raise ValueError('프롬프트, 길이 또는 Influence 확인')
    e=dict(prompt=p,duration=d,influence=f,loop=loop.get()); a.update(e); state['edits'][current]=e; save()
def save_edit():
    try: edit(); status.set('설정 저장 완료')
    except Exception as e: messagebox.showerror('설정 오류',str(e))
def generate(mode):
    global busy
    if busy:return
    if mode!='batch' and current in items and items[current].get('name')=='Quad_Robot_Shutdown':
        generate_shutdown_local(); return
    try:
        edit(); k=key.get().strip(); price=float(rate.get()); assert k.startswith('sk_') and price>=0,'sk_로 시작하는 실제 API 키와 요율 확인'
        targets=[a.copy() for i,a in items.items() if not records(i) and i not in LOCAL_FIRST and i not in GROUND_REVIEW_IDS] if mode=='batch' else [items[current].copy()]
        if mode=='single' and records(current): raise ValueError('이미 기록이 있습니다. 재생성 버튼을 사용하세요.')
        if not targets:return
        if any(a['id'] in LOCAL_FIRST for a in targets):
            if not messagebox.askyesno('반복 실패 항목','동일 음색이나 들숨 방향이 보장되지 않습니다. 로컬 음원 가져오기/구간 추출을 먼저 권장합니다. 그래도 유료 SFX 생성을 진행할까요?'):return
        if not messagebox.askyesno('유료 생성 승인',f'{len(targets)}건 / 예상 {sum(a["duration"] for a in targets)*price:.0f} 크레딧\n요율은 사용자 입력 추정치이며 실제 과금과 다를 수 있습니다.\n실행할까요?'):return
    except Exception as e: messagebox.showerror('확인',str(e));return
    busy=True; stop.clear(); status.set('생성 중…'); jobs=[]
    for a in targets:
        v=len(records(a['id']))+1; path=DATA/'Original'/a['folder']/filename(a,v); path.parent.mkdir(parents=True,exist_ok=True)
        used={r.get('file') for r in state['records']}
        while path.exists() or str(path.relative_to(BASE)) in used: v+=1; path=path.with_name(filename(a,v))
        jobs.append((a,path))
    def worker():
        for a,path in jobs:
            if stop.is_set():break
            r=dict(id=a['id'],file=str(path.relative_to(BASE)),status='요청 중',settings=a,cost='미확인',time=datetime.datetime.now().isoformat())
            events.put(('start',r));
            try:
                audio,cost,body=request(a,k)
                with path.open('xb') as f:f.write(audio)
                r=dict(r,status='검수 대기',cost=cost,request=body); events.put(('result',r))
            except Exception as e:
                detail=type(e).__name__+' '+str(e)
                if isinstance(e, urllib.error.HTTPError):
                    try: detail += ' / '+e.read(4096).decode('utf-8',errors='replace')
                    except Exception: detail += ' / 응답 본문 읽기 실패'
                detail=detail.replace(k,'[REDACTED]')
                r=dict(r,status='실패/과금 확인',error=detail); events.put(('result',r));break
        events.put(('end',None))
    threading.Thread(target=worker,daemon=True).start()
def generate_shutdown_local():
    if busy or current not in items: return
    a=items[current].copy()
    if a.get('name')!='Quad_Robot_Shutdown': return
    if not messagebox.askyesno('225 로컬 생성','삥 2회 + 전원 정지 WAV를 로컬에서 생성할까요? API 및 크레딧 사용 없음.'): return
    a.update(duration=1.8,loop=False)
    v=len(records(current))+1
    folder=DATA/'Processed'/a['folder']; folder.mkdir(parents=True,exist_ok=True)
    path=folder/(pathlib.Path(filename(a,v)).stem+'.wav')
    # Failed requests can have no file yet; never reuse a recorded path.
    used={r.get('file') for r in state['records']}
    while path.exists() or str(path.relative_to(BASE)) in used:
        v+=1; path=folder/(pathlib.Path(filename(a,v)).stem+'.wav')
    try:
        shutdown_local_wav(path)
        state['records'].append(dict(id=current,file=str(path.relative_to(BASE)),status='검수 대기',settings=a,cost=0,time=datetime.datetime.now().isoformat(),request=dict(method='local_tonal_shutdown',pings=[0.0,.22],shutdown=.44)))
        save(); refresh(); status.set('225 로컬 WAV 생성 완료 — 크레딧 0 / 청취 검수 필요')
    except Exception as e:
        messagebox.showerror('로컬 생성 실패',str(e))
def poll():
    global busy
    try:
        while True:
            kind,r=events.get_nowait()
            if kind=='start':state['records'].append(r);save();refresh()
            elif kind=='result':
                state['records']=[r if x['file']==r['file'] else x for x in state['records']];save();refresh();status.set(r['status']+' '+r['id']+' / '+str(r.get('error','')))
                if r.get('error'): messagebox.showerror('생성 실패 — 상세 오류',r['error'])
            else:
                busy=False
                if not status.get().startswith('실패/과금 확인'): status.set('작업 종료 — 파일을 선택하여 청취하세요')
    except queue.Empty:pass
    root.after(150,poll)
def selected():
    sel=variants.selection(); return next((r for r in state['records'] if sel and r['file']==sel[0]),None)
audio_open=False
audio_file=None
def mci(command):
    api=ctypes.windll.winmm
    result=api.mciSendStringW(command,None,0,None)
    if result:
        buf=ctypes.create_unicode_buffer(512)
        api.mciGetErrorStringW(result,buf,len(buf))
        raise OSError(f'MCI {result}: {buf.value}')
def stop_audio():
    global audio_open,audio_file
    if audio_open:
        try:
            if audio_file and pathlib.Path(audio_file).suffix.lower()=='.wav':
                import winsound
                winsound.PlaySound(None,0)
            else:
                mci('close sea_sfx_preview')
        except (OSError,RuntimeError):
            pass
    audio_open=False; audio_file=None
def play():
    global audio_open,audio_file
    r=selected()
    if not r or not (BASE/r['file']).is_file():
        messagebox.showinfo('재생','생성된 음원을 선택하세요.');return
    stop_audio()
    try:
        src=(BASE/r['file']).resolve()
        if src.suffix.lower()=='.wav':
            import winsound
            winsound.PlaySound(str(src),winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            audio_open=True; audio_file=r['file']
        else:
            mci(f'open "{src}" type mpegvideo alias sea_sfx_preview')
            audio_open=True; audio_file=r['file']
            mci('play sea_sfx_preview from 0')
    except Exception as e:
        stop_audio();messagebox.showerror('내부 재생 오류',str(e))
def preview_selection(event=None):
    r=selected()
    if audio_open and (not r or r['file']!=audio_file): stop_audio()
variants.bind('<<TreeviewSelect>>',preview_selection)
def import_combat_audio(trim=False):
    if busy or current not in LOCAL_FIRST:return
    from tkinter import filedialog, simpledialog
    import wave, subprocess
    a=items[current].copy()
    if trim:
        r=selected()
        if not r or not (BASE/r['file']).is_file():return
        src=(BASE/r['file']).resolve()
    else:
        chosen=filedialog.askopenfilename(filetypes=[('Audio','*.wav *.mp3')])
        if not chosen:return
        src=pathlib.Path(chosen)
    start=end=None
    if trim or src.suffix.lower()=='.wav':
        if trim:
            start=simpledialog.askfloat('구간 시작','청취로 확인한 시작 초',minvalue=0,parent=root)
            if start is None:return
            end=simpledialog.askfloat('구간 끝','청취로 확인한 종료 초 (166: 날숨 시작 전)',minvalue=0,parent=root)
            if end is None:return
            if end<=start or (current=='166' and end-start>3):
                messagebox.showerror('구간 오류','종료는 시작보다 커야 하며 166번은 최대 3초입니다.');return
    elif current=='166':
        messagebox.showinfo('들숨 확인','166번은 WAV 또는 기존 MP3의 구간 추출을 사용하세요.');return
    stop_audio()
    dst_dir=DATA/'Processed'/a['folder']; dst_dir.mkdir(parents=True,exist_ok=True)
    v=len(records(current))+1
    ext='.wav' if trim else src.suffix.lower()
    dst=dst_dir/(pathlib.Path(filename(a,v)).stem+ext)
    while dst.exists():
        v+=1; dst=dst_dir/(pathlib.Path(filename(a,v)).stem+ext)
    tmp=dst.with_suffix('.tmp'+ext)
    try:
        if trim and src.suffix.lower()=='.wav':
            with wave.open(str(src),'rb') as w:
                rate=w.getframerate(); first=round(start*rate); last=round(end*rate)
                if not 0<=first<last<=w.getnframes():raise ValueError('원본 길이 밖의 구간')
                w.setpos(first); data=w.readframes(last-first); params=w.getparams()
            with wave.open(str(tmp),'wb') as w:
                w.setparams(params); w.writeframes(data)
        elif trim:
            exe=shutil.which('ffmpeg')
            if not exe:raise ValueError('MP3 구간 추출에는 로컬 FFmpeg가 필요합니다. WAV는 설치 없이 가능합니다.')
            subprocess.run([exe,'-nostdin','-v','error','-ss',str(start),'-i',str(src),'-t',str(end-start),'-c:a','pcm_s16le',str(tmp)],check=True,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        else:
            shutil.copyfile(src,tmp)
        if ext=='.wav':
            with wave.open(str(tmp),'rb') as w:
                duration=w.getnframes()/w.getframerate()
                if duration<=0 or (current=='166' and duration>3):raise ValueError('음원 길이 오류')
                a['duration']=duration
        if not tmp.stat().st_size:raise ValueError('빈 음원')
        tmp.replace(dst)
        state['records'].append(dict(id=current,file=str(dst.relative_to(BASE)),status='검수 대기',settings=a,cost=0,time=datetime.datetime.now().isoformat(),request=dict(method='local_trim' if trim else 'local_import',source=src.name,start=start,end=end)))
        save(); refresh(); status.set('로컬 후보 추가 완료 — 원본 보존 / API 호출 없음 / 청취 검수 필요')
    except Exception as e:
        tmp.unlink(missing_ok=True); messagebox.showerror('로컬 음원 오류',str(e))

def send_chatgpt():
    r=selected()
    if not r or not (BASE/r['file']).is_file():
        messagebox.showinfo('첨부 준비','생성된 음원을 먼저 선택하세요.');return
    a=r['settings']; src=(BASE/r['file']).resolve()
    msg=(f"씨포칼립스 효과음 {r['id']} {a['title']} 검토 요청\n"
         f"파일: {src.name}\n생성 프롬프트: {a['prompt']}\n"
         f"길이: {a['duration']}초 / Influence: {a['influence']} / Loop: {a['loop']}\n"
         "첨부 음원의 분석 가능한 특성을 확인하고, 실제 청취 가능 여부를 구분하여 개선 프롬프트를 제안해줘.")
    root.clipboard_clear();root.clipboard_append(msg);root.update_idletasks()
    import subprocess
    subprocess.Popen(['explorer.exe','/select,',str(src)])
    status.set('검토 문구 복사 완료. 탐색기에서 선택된 MP3를 현재 ChatGPT 대화에 드래그하고 Ctrl+V로 문구를 붙여넣어 전송하세요.')

def mark(s):
    if busy:return
    r=selected()
    if not r or not (BASE/r['file']).is_file():return
    if s=='승인' and r['id']!='120':
        for old in records(r['id']):
            if old['status']=='승인':old['status']='보류'
    before=list(tree.get_children())
    pos=before.index(r['id'])
    r['status']=s;save();refresh()
    if s=='승인':
        # Continue from the approved item's former position; wrap only at the end.
        pending=[i for i in before[pos+1:]+before[:pos] if not any(x['status']=='승인' for x in records(i))]
        if pending:
            target=pending[0]
            tree.selection_set(target)
            tree.focus(target)
            tree.see(target)
            select()
def export():
    if busy:return
    out=DATA/'Exports'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');out.mkdir(parents=True)
    with (out/'Approved.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['ID','파일','적용 후보','Loop','길이','Prompt'])
        for r in state['records']:
            if r['status']!='승인' or r['id'] not in items:continue
            a=dict(r['settings'],reuse=items[r['id']]['reuse']) if r['id'] in items else r['settings']; src=BASE/r['file']; dst=out/a['folder']/src.name;dst.parent.mkdir(exist_ok=True);shutil.copy2(src,dst);w.writerow([r['id'],str(dst.relative_to(out)),a['reuse'],False if r['id']=='016' else a['loop'],a['duration'],a['prompt']])
    (out/'Claude.txt').write_text('Approved.csv와 음원만 확인하여 기존 Unity 구조에 적용안을 작성하라. 기존 기획 변경 및 플레이 테스트 금지. 적용 후보는 실제 구현 확인 후 사용. 018 릴 조작음과 087 이동 제압음은 일반 저항 정답 입력 시 동시 재생, 086 저항 시작 장력음, 029 약점 타격 물 파열음. 032 및 033 제작·적용 보류. 087 입력 정확도별 음량 차등 후보는 사용자 승인 후 적용. 021은 승인된 0.1초 편집본 확보 전 적용 보류. 확보 후 체력 한 칸 감소 보조음으로 연결. 011 연속 전조 0.6초 유지. 사용자 승인 후 적용.',encoding='utf-8');os.startfile(str(out))
def manage_item(add=False):
    if busy:return
    if not add and not current:return
    from tkinter import simpledialog
    i=simpledialog.askstring('항목 추가','새 3자리 ID',parent=root) if add else current
    if not i:return
    if add and (len(i)!=3 or not i.isascii() or not i.isdigit() or i in items or i in state.get('hidden_items',[]) or records(i)):
        messagebox.showerror('ID 오류','사용하지 않은 3자리 숫자 ID를 입력하세요.');return
    a=items[i].copy() if not add else dict(id=i,title='',folder='Fishing',name='Custom_'+i,duration=.8,loop=False,influence=.3,prompt='',reuse='')
    for field,label in [('title','항목 이름'),('reuse','재생 시점 / 용도'),('prompt','영문 프롬프트')]:
        v=simpledialog.askstring('항목 설정',label,initialvalue=a[field],parent=root)
        if v is None:return
        if not v.strip():return
        a[field]=v.strip()
    state.setdefault('custom_items',{})[i]=a; state['edits'].pop(i,None); items[i]=a;save()
    if add:tree.insert('','end',iid=i,values=(i+' '+a['title'],'미생성'))
    tree.selection_set(i);select()
def hide_item():
    global current
    if busy or not current:return
    if not messagebox.askyesno('항목 숨기기','목록에서 제외합니다. 기존 음원과 기록은 삭제하지 않습니다.'):return
    i=current;state.setdefault('hidden_items',[]).append(i);items.pop(i);tree.delete(i);current=None;save();refresh()
    if items:tree.selection_set(next(iter(items)));select()
    else:title.set('항목 없음');reuse.set('');prompt.delete('1.0','end')
for row in [[('항목 추가',lambda:manage_item(True)),('항목 수정',manage_item),('항목 숨기기',hide_item)],[('설정 저장',save_edit),('개별 생성',lambda:generate('single')),('미생성 일괄',lambda:generate('batch')),('재생성',lambda:generate('retry')),('추가 호출 중단',stop.set)],[('재생 / 다시 듣기',play),('정지',stop_audio),('승인',lambda:mark('승인')),('반려',lambda:mark('반려')),('보류',lambda:mark('보류')),('승인 음원 내보내기',export)],[('로컬 음원 가져오기',import_combat_audio),('선택 음원 구간 추출',lambda:import_combat_audio(True))],[('음원 위치 열기 + 검토 문구 복사',send_chatgpt)]]:
    frame=ttk.Frame(right);frame.pack(fill='x',pady=4)
    for label,fn in row:ttk.Button(frame,text=label,command=fn).pack(side='left',padx=2)
ttk.Label(root,textvariable=status,wraplength=1000,padding=10).pack(fill='x');tree.selection_set(next(iter(items))) if items else None;select();poll()
# Publish only generation metadata, never credentials or audio.
import subprocess, base64
sync_results=queue.Queue()
sync_busy=False
sync_last=None
sync_label=tk.StringVar(value='기록 동기화 대기')
ttk.Label(root,textvariable=sync_label,padding=5).pack(fill='x')
def sync_status():
    global sync_busy,sync_last
    try:
        while True:
            ok,payload=sync_results.get_nowait()
            sync_busy=False
            if ok: sync_last=payload
            sync_label.set('기록 동기화 완료' if ok else '기록 동기화 실패 — '+payload+' (자동 재시도)')
    except queue.Empty: pass
    if not sync_busy:
        rows=[dict(id=i, name=items[i].get('name',''), title=items[i].get('title',''), generated=any((BASE/r['file']).is_file() for r in records(i) if r.get('file')), records=[dict(name=pathlib.Path(r.get('file','')).name,status=r.get('status',''),exists=bool(r.get('file') and (BASE/r['file']).is_file())) for r in records(i)]) for i in sorted(items)]
        payload=json.dumps(dict(schema=3,initialized=True,items=rows,hidden=state.get('hidden_items',[]),realism_review_v1231=state.get('realism_review_v1231',{})),ensure_ascii=False,sort_keys=True)
        if payload!=sync_last:
            sync_busy=True
            def publish():
                try:
                    endpoint='repos/GogiGoGi111/SeApocalypse-SFX-Approved/contents/local-status.json'
                    def gh(args,input_data=None):
                        return subprocess.check_output(['gh','api']+args,input=input_data,timeout=60,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    old=json.loads(gh([endpoint]))
                    encoded=base64.b64encode(payload.encode('utf-8')).decode('ascii')
                    if ''.join(old['content'].split())!=encoded:
                        body=json.dumps(dict(message='Sync SFX generation status',content=encoded,sha=old['sha'])).encode('utf-8')
                        gh(['--method','PUT',endpoint,'--input','-'],body)
                    sync_results.put((True,payload))
                except Exception as e:
                    msg=type(e).__name__
                    if isinstance(e,subprocess.CalledProcessError): msg+=' / exit '+str(e.returncode)
                    sync_results.put((False,msg))
            threading.Thread(target=publish,daemon=True).start()
    root.after(5000 if sync_busy else 15000,sync_status)
root.after(100,sync_status)
def close():
    if busy:messagebox.showinfo('작업 중','추가 호출 중단 후 현재 요청이 끝날 때까지 기다려 주세요.');return
    stop_audio()
    root.destroy()
root.protocol('WM_DELETE_WINDOW',close);root.after(500,reward_preview_start)

# Approved handoff: private repository only, no API generation.
import hashlib, re
handoff_results=queue.Queue()
handoff_busy=False
handoff_done=None
handoff_label=tk.StringVar(value='승인 음원 전달 대기')
ttk.Label(root,textvariable=handoff_label,padding=5).pack(fill='x')
def handoff_tick():
    global handoff_busy,handoff_done
    try:
        ok,signature,message=handoff_results.get_nowait()
        handoff_busy=False
        if ok: handoff_done=signature
        handoff_label.set(message)
    except queue.Empty: pass
    if not handoff_busy and not busy:
        snapshot=tuple(sorted((r['id'],r['file']) for r in state['records'] if r.get('status')=='승인' and r['id'] in items))
        if snapshot and snapshot!=handoff_done:
            handoff_busy=True
            def worker():
                try:
                    repo='GogiGoGi111/SeApocalypse-SFX-Approved'
                    def gh(*args,input_data=None):
                        return subprocess.check_output(['gh','api',*args],input=input_data,timeout=120,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if json.loads(gh('repos/'+repo)).get('private') is not True: raise ValueError('비공개 저장소 확인 실패')
                    prefix='repos/'+repo+'/contents/'
                    def get(name):
                        return json.loads(gh(prefix+name))
                    def put(name,data,old=None):
                        body=dict(message='Sync approved SFX',content=base64.b64encode(data).decode('ascii'))
                        if old: body['sha']=old['sha']
                        gh('--method','PUT',prefix+name,'--input','-',input_data=json.dumps(body).encode())
                    approved=json.loads(base64.b64decode(get('AudioManifest.json')['content']))
                    expected=sorted((x['id'],x['name']) for x in approved['files'])
                    actual={(i,pathlib.Path(p).name) for i,p in snapshot}
                    reassign=state.get('approved_reassign_v1226',{})
                    history=state.get('approved_reassign_history',{})
                    expected_safe={(reassign[name][1] if name in reassign and (reassign[name][0]==i or i in history.get(name,[])) else i,name) for i,name in expected}
                    if not expected_safe.issubset(actual): raise ValueError('기존 원격 승인 목록 누락 — 보호를 위해 전달 중단')
                    if len(actual)!=len(snapshot) or len({name for _,name in actual})!=len(actual): raise ValueError('승인 파일명 중복')
                    project=pathlib.Path.home()/'SeApocalypse'
                    if not all((project/x).is_dir() for x in ('Assets','Packages','ProjectSettings')): raise ValueError('Unity 경로 확인 필요')
                    dest=project/'SFX_Inbox';dest.mkdir(exist_ok=True)
                    try: previous=get('approved.json')
                    except subprocess.CalledProcessError: previous=None
                    entries=[]
                    for i,p in snapshot:
                        src=(BASE/p).resolve()
                        if not src.is_relative_to(DATA.resolve()) or not re.fullmatch(r'SFX_[0-9]{3}_[A-Za-z0-9_]+\.(wav|mp3)',src.name): raise ValueError('음원 경로 오류')
                        data=src.read_bytes()
                        if not data: raise ValueError('빈 음원')
                        digest=hashlib.sha256(data).hexdigest()
                        name='audio/'+src.name
                        try: old=get(name)
                        except subprocess.CalledProcessError: old=None
                        if old is None or old.get('sha')!=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(): put(name,data,old)
                        remote=base64.b64decode(get(name)['content'])
                        if hashlib.sha256(remote).hexdigest()!=digest: raise ValueError('원격 해시 불일치')
                        target=dest/src.name
                        if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=digest:
                            tmp=target.with_suffix(target.suffix+'.tmp');tmp.write_bytes(remote);os.replace(tmp,target)
                        if hashlib.sha256(target.read_bytes()).hexdigest()!=digest: raise ValueError('로컬 해시 불일치')
                        entry=dict(id=i,name=src.name,sha256=digest)
                        if state.get('handoff_loop_overrides_v1228',{}).get(src.name): entry['loop']=True
                        entries.append(entry)
                    instructions=base64.b64decode(get('AudioImplementation.md')['content'])
                    payload=json.dumps(dict(schema=1,files=entries),ensure_ascii=False,indent=2).encode()
                    if previous is None or base64.b64decode(previous['content'])!=payload: put('approved.json',payload,previous)
                    manifest_old=get('AudioManifest.json')
                    if base64.b64decode(manifest_old['content'])!=payload: put('AudioManifest.json',payload,manifest_old)
                    if base64.b64decode(get('AudioManifest.json')['content'])!=payload: raise ValueError('manifest 검증 실패')
                    if base64.b64decode(get('approved.json')['content'])!=payload: raise ValueError('목록 검증 실패')
                    for name,data in [('AudioImplementation.md',instructions),('AudioManifest.json',payload)]:
                        target=dest/name;tmp=target.with_suffix('.tmp');tmp.write_bytes(data);os.replace(tmp,target)
                    handoff_results.put((True,snapshot,f'승인 음원 전달 및 해시 검증 완료: {len(entries)}개'))
                except Exception as e:
                    handoff_results.put((False,snapshot,'승인 음원 전달 실패: '+type(e).__name__+' / '+str(e)[:180]))
            threading.Thread(target=worker,daemon=True).start()
    root.after(30000,handoff_tick)
root.after(1000,handoff_tick)

root.mainloop()
