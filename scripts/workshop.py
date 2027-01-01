"""AI增长力体验版·练习助手，Python 3.8+，仅使用标准库。"""
import sys
import json
import os
import re
import tempfile
from pathlib import Path
sys.dont_write_bytecode = True
from render import build, NAMES

TITLES = {2:"练习二 · 绘制现状泳道图",3:"练习三 · 寻找卡点与根因",4:"练习四 · 重构业务流程",5:"课堂分享"}
STEPS = {2:["准备材料","核对闭环","还原交接","核对出图"],3:["独立圈点","核实排序","追查根因","核对诊断"],4:["准备材料","集中评审","导出核对"],5:["三分钟分享"]}
LIMITS = {2:(15,20),3:(6,10)}
KEYS = {2:"我已核对现状泳道图，进入练习三",3:"我已核对主卡点和根因假设，进入练习四",4:"我已核对未来泳道图和AI系统清单，生成课堂分享"}
FIELDS = {2:("profile","current"),3:("diagnosis",),4:("actions","noDelete","future","systems"),5:("report",)}
OUT = {2:["current"],3:["diagnosis"],4:["future","systems"],5:["report"]}
def check(value,msg):
    if not value:
        raise ValueError(msg)

def dump(x):
    return json.dumps(x,ensure_ascii=False,indent=1)

def safe_write(path,text):
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        f.write(text)
    os.replace(f.name,path)

def bar(s):
    n,i=s['exercise'],s['step']
    a=STEPS[n]
    end=s['done']
    msg=TITLES[n]+'｜'+'■'*i+'□'*(len(a)-i)+f" {i}/{len(a)} "+('已完成' if end else a[i-1])
    if n in LIMITS:
        k=str(n)
        extra=s['extend'].get(k)
        msg+=f"｜{'扩展' if extra else ''}追问 {s['count'][k]}/{LIMITS[n][bool(extra)]}"
    return msg

def save(path,s):
    p=s.get('profile',{})
    lines=['# AI增长力体验版·练习档案',bar(s),p.get('company','')+' · '+p.get('loop',''),
           '当前待答　'+s['pending'],'## 练习记录']
    for x in s['log']:
        lines.append('- '+x.replace('\n',' '))
    lines+=['## 已生成的有效成果']+['- '+x for x in s['files'].values()]
    lines+=['## 续练数据','~~~json',dump(s),'~~~','']
    safe_write(path,'\n\n'.join(lines))

def read(path):
    content=path.read_text(encoding='utf-8')
    marker='\n\n~~~json\n\n'
    check(marker in content,'已有其他格式的练习档案，先核对，禁止覆盖。')
    return json.loads(content.rsplit(marker,1)[1].split('\n\n~~~')[0])

def rows(a,width):
    return isinstance(a,list) and all(isinstance(row,list) and len(row)==width for row in a)

def validate(s,n):
    if n in (2,4):
        g=s['current' if n==2 else 'future']
        check(g['nodes'] and g['roles'] and g['stages'],'请提供可画的阶段、角色与任务')
        seen=set()
        for uid,col,row,label,note in g['nodes']:
            check(uid not in seen and label and 1<=col<=len(g['stages']) and 1<=row<=len(g['roles']),'任务重复、为空或坐标越界')
            seen.add(uid)
        check(len(seen)==1 or g['edges'],'需要连接任务')
        for a,b,what,kind in g['edges']:
            check(a in seen and b in seen and kind in ['顺','退','支','回'],'检查连线、节点和类型')
    if n==2:
        check(all(s['profile'].get(k) for k in 'name company loop start end metric'.split()),'请补充署名、公司、闭环、起点、终点、增长指标，可使用简称')
    if n==3:
        d=s['diagnosis']
        check(d['candidates'] and rows(d['candidates'],5) and len(d['candidates'])<=3,'检查候选点，每条五列，主卡点排首位')
        for r in d['candidates']:
            check(r[0] in {x[0] for x in s['current']['nodes']},'卡点未落在现状图')
        check(all(d.get(k) for k in 'priority why root other test measure'.split()),'请补充排序理由、追问依据、假设、其他解释、验证动作及指标')
    if n==4:
        a=s['actions']
        check(a and rows(a,10) and a[0][0]=='删','请将具体删除提案列在首位，并保留学员的决定')
        passed=False
        for r in a:
            check(r[0] in ('删','并','移','增') and r[8] in ('采纳','试点','暂缓','拒绝'),'请逐项记录类型和决定')
            if r[0]!='删': passed=True
            elif passed: raise ValueError('所有删除建议须优先列出')
            if r[8] in ('采纳','试点'):
                check(r[9] in seen,'确认的改动要对应未来图任务，删除关联承接点')
        check(any(r[0]=='删' and r[8] in ('采纳','试点') for r in a) or re.fullmatch(r"(?:我(?:已)?确认|确认|确实)?(?:流程|目前|现在)?(?:已经|已|确实)?(?:无可删项|无可删除的环节|没(?:有)?(?:任何)?(?:可以|可)再?删(?:除)?的(?:了|步骤|环节|项)?|删不了了|不能再删了|无法再删除了)[。！!]?",re.sub(r"\s+","",str(s.get('noDelete') or ''))),'请优先处理删除建议。只有学员明确表示已无可删项，才可记录原话后略过')
        check(rows(s['systems'],7),'系统清单每项七列')
        if s['systems']:
            check(g['roles'][-1]=='AI 系统与知识库','AI 系统与知识库位于底行')
            for row in s['systems']:
                check(any(x[2]==len(g['roles']) and row[0] in x[3] for x in g['nodes']),'底行缺少 '+row[0])
    if n==5:
        r=s['report']
        check(len(r['titles'])==3 and all(r['titles']) and r['close'],'请提供三屏小标题和结尾')
        i=r['pick']
        active=[j+1 for j,x in enumerate(s['actions']) if x[8] in ('采纳','试点')]
        check(i in active or (i==0 and not active),'请选一条采纳或试点的建议')

def main(path,cmd,args):
    path.mkdir(parents=True,exist_ok=True)
    file=path/'练习档案.md'
    if file.exists():
        s=read(file)
    else:
        check(cmd=='init','未找到档案，请确认目录或先 init')
        s=dict(exercise=2,step=1,done=False,count={'2':0,'3':0},extend={},pending='',log=[],files={})
    n=s['exercise']
    k=str(n)
    if cmd in ('init','show'):
        if cmd=='show': print(dump(s))
    elif cmd=='next':
        check(s['done'] and n in KEYS and len(args)==1 and args[0].strip()==KEYS[n],'保持当前练习。请在成果导出后单独发送本轮完整口令')
        check(all((path/s['files'][key]).is_file() for key in OUT[n]),'本轮成果缺失，请先重新导出')
        s.update(exercise=n+1,step=1,done=False,pending='')
    elif cmd=='revise':
        v=int(args[0])
        check(2<=v<=n,'不能提前进入下一轮')
        for i in range(v,6):
            for f in OUT[i]: s['files'].pop(f,None)
            if i>v:
                for f in FIELDS[i]: s.pop(f,None)
        s.update(exercise=v,step=1,done=False,pending='')
        s['log'].append('回到'+TITLES[v]+'，此轮及之后的旧文件已失效，重新导出前请勿使用。')
    elif cmd in ('save','ask','finish','extend'):
        check(not s['done'],'已导出，如需修订先执行 revise')
        update=json.load(sys.stdin)
        allowed=set(FIELDS[n])|{'note','pending','step'}
        if cmd=='extend': allowed.add('reason')
        check(set(update)<=allowed,'只允许写本轮字段，不可修改计数或跨练习')
        if 'note' in update: s['log'].append(TITLES[n]+' · '+update.pop('note'))
        if 'step' in update: check(s['step']<=update['step']<=len(STEPS[n]),'步骤越界或倒退')
        if cmd=='extend':
            check(n in LIMITS and s['count'][k]==LIMITS[n][0] and not s['extend'].get(k) and update.get('reason'),'仅在达到常规上限且获同意后，记录扩展原因和同意原话')
            s['extend'][k]=update.pop('reason')
        if cmd=='ask':
            check(n in LIMITS and update.get('pending'),'请提供一个追问')
            check(s['count'][k]<LIMITS[n][bool(s['extend'].get(k))],'已到追问上限，按已有材料收尾或按规则扩展')
            s['count'][k]+=1
        s.update(update)
        if cmd=='finish':
            validate(s,n)
            p=s['profile']
            prefix='-'.join(re.sub(r'[\\/:*?"<>|\x00-\x1f]','_',p[key])[:22].strip('. ') or '未署名' for key in ['name','company','loop'])
            products={}
            for key in OUT[n]:
                name=prefix+'-'+NAMES[key]+'.html'
                html=build(s,key)
                dest=path/name
                check(not dest.exists() or 'data-course="ai-growth-workshop"' in dest.read_text(encoding='utf-8')[:240],'存在同名其他文件，请换目录')
                products[key]=(dest,html)
            for key,(dest,html) in products.items():
                safe_write(dest,html)
                s['files'][key]=dest.name
            s.update(step=len(STEPS[n]),done=True,pending='')
    else: raise ValueError('可用 init/show/save/ask/extend/finish/next/revise')
    if cmd!='show' and (cmd!='init' or not file.exists()): save(file,s)
    print(bar(s))
    if s['pending']: print(s['pending'])
    if s['done']:
        for f in s['files'].values(): print(path/f)
        if s['exercise'] in KEYS: print(KEYS[s['exercise']])

if __name__=='__main__':
    try:
        main(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
    except (ValueError,KeyError,TypeError,IndexError,OSError) as exc:
        sys.exit("请核对："+str(exc))
