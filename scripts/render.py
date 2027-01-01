"""Standalone UTF-8 handouts with inline SVG and shared course styles."""
from pathlib import Path
from html import escape
import re
import unicodedata
import math
ROOT=Path(__file__).resolve().parents[1]
NAMES=dict(current='现状泳道图',diagnosis='卡点和根因分析',future='未来泳道图',systems='AI系统清单',report='课堂分享')
def e(x):
    return escape(str(x))
def table(headers,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def cards(rows):
    return '<div class="cards">'+''.join('<div><b>'+e(k)+'</b><p>'+e(v)+'</p></div>' for k,v in rows)+'</div>'
def wrap(x,n=9):
    lines=['']
    size=0
    for c in str(x):
        w=1 if unicodedata.east_asian_width(c) in 'WF' else .63
        if size+w>n or c=='\n':
            lines.append('')
            size=0
        if c!='\n':
            lines[-1]+=c
            size+=w
    return lines if x else []
def tx(x,y,lines,size=17,color='#151B2B',bold=650):
    return ''.join(f'<text x="{x}" y="{y+(i-(len(lines)-1)/2)*(size+4)+size*.35}" text-anchor="middle" font-size="{size}" fill="{color}" font-weight="{bold}">{e(a)}</text>' for i,a in enumerate(lines))
def rect(x,y,w,h,fill,r=0,line='none',sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{r}" stroke="{line}" stroke-width="{sw}"/>'
def graph(g,tag,marks=None,compact=False):
    marks=marks or {}
    cols,roles=g['stages'],g['roles']
    cw,rw=210,150
    W=rw+len(cols)*cw
    top=max(52,18+24*max(len(wrap(c,10)) for c in cols))
    blue='#2D4BE3'
    orange='#E5780B'
    cells={}
    for uid,col,row,label,note in g['nodes']:
        lines=wrap(label,8)
        aux=[] if compact else wrap(note,10)
        hh=max(48,22*len(lines)+19*len(aux)+18)
        cells.setdefault((row,col),[]).append((uid,lines,aux,hh))
    h=[max([100,len(wrap(r,7))*23+24]+[sum(node[3]+23 for node in ns)+29 for (ri,_),ns in cells.items() if ri==i+1]) for i,r in enumerate(roles)]
    H=top+sum(h)
    v=[f'<svg class="lane" viewBox="0 0 {W} {H}" role="img" aria-label="业务泳道图" xmlns="http://www.w3.org/2000/svg"><defs>']
    for m,color in [('f',blue),('r',orange)]:
        v.append(f'<marker id="{tag}{m}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="{color}" stroke-width="2"/></marker>')
    v+=['</defs>',rect(0,0,rw,top,'#151B2B'),tx(rw/2,top/2,['阶段 →'],18,'white')]
    for j,c in enumerate(cols):
        v.extend([rect(rw+j*cw+1,0,cw-1,top,blue),tx(rw+(j+.5)*cw,top/2,wrap(c,10),18,'white')])
    coords={}
    blocks=[]
    for i,r in enumerate(roles):
        y=top+sum(h[:i])
        ai=r=='AI 系统与知识库'
        v.extend([rect(0,y+2,W,h[i]-2,'#EAF0FF' if ai else ['#F9FAFC','#F1F4F9'][i%2]),rect(0,y+2,rw,h[i]-2,'#D7E2FF' if ai else '#E7EAF0'),tx(rw/2,y+h[i]/2,['AI 系统','与知识库'] if ai else wrap(r,7),18)])
        for j in range(len(cols)):
            x=rw+(j+.5)*cw
            v.append(rect(x-cw/2,y+1,1,h[i]-1,'#DEE3ED'))
            ns=cells.get((i+1,j+1),[])
            yy=y+(h[i]-sum(n[3]+23 for n in ns)+23)/2
            for uid,lines,aux,hh in ns:
                z=yy+hh/2
                coords[uid]=(x,z,hh,i,j)
                hot=uid in marks
                blocks.extend([rect(x-83,yy,166,hh,'#FFF6E8' if hot else '#FFFFFF',8,orange if hot else '#91A7F1',3 if hot else 1.6),tx(x,z-len(aux)*9.5,lines,18,'#151B2B',720),tx(x,z+len(lines)*11,aux,15,'#985008' if hot or '待核实' in ''.join(aux) else '#405677',550)])
                if hot:
                    label=str(marks[uid])
                    width=max(28,len(label)*16+8)
                    blocks.extend([rect(x+89-width,yy-11,width,24,orange,9),tx(x+89-width/2,yy+1,[label],15,'#fff',800)])
                yy+=hh+23
    for idx,(a,b,what,kind) in enumerate(g['edges']):
        x,y,l,i,j=coords[a]
        X,Y,L,I,J=coords[b]
        retro=kind in ['退','回']
        m='r' if retro else 'f'
        color=orange if retro else blue
        dash=' stroke-dasharray="7 4"' if kind!='顺' else ''
        dx=1 if X>x else -1
        dy=1 if Y>y else -1
        if x==X and abs(I-i)<=1 and not retro and not any(xx==x and min(y,Y)<yy<max(y,Y) for xx,yy,*_ in coords.values()):
            d=f'M{x} {y+dy*l/2} V{Y-dy*(L/2+2)}'
        elif y==Y and abs(J-j)==1 and not retro:
            d=f'M{x+dx*83} {y} H{X-dx*85}'
        else:
            if x==X: dx=-1 if retro else 1
            side=x+dx*(97+(idx%3)*4)
            end=X-dx*(97+(idx%3)*4)
            channel=top+sum(h[:i])+ (h[i]-8 if retro or I>i else 9) + (idx%3-1)*4
            if abs(J-j)==1:
                side=(x+X)/2+(8 if retro else -4)
                d=f'M{x+dx*83} {y} H{side} V{Y} H{X-dx*85}'
            elif x==X:
                d=f'M{x+dx*83} {y} H{side} V{Y} H{X+dx*85}'
            else:
                d=f'M{x+dx*83} {y} H{side} V{channel} H{end} V{Y} H{X-dx*85}'
        v.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.5"{dash} marker-end="url(#{tag}{m})"><title>{e(what)}</title></path>')
    return '<div class="chart">'+''.join(v+blocks)+'</svg></div>'
def details(g):
    labels={uid:g['roles'][row-1]+' · '+label for uid,col,row,label,note in g['nodes']}
    return '<h2>顺着箭头看交接</h2>'+table(['交出方与动作','交付物或条件','接手方与动作','路径'],[[labels[a],what or '待核实',labels[b],{'顺':'顺序','支':'分支','退':'退回','回':'回流'}[kind]] for a,b,what,kind in g['edges']])
def build(s,key):
    p=s['profile']
    g=s['current']
    d=s.get('diagnosis',{})
    actions=s.get('actions',[])
    sysrows=s.get('systems',[])
    picked=[(i,a) for i,a in enumerate(actions,1) if a[8] in ('采纳','试点')]
    dm={}
    for i,x in enumerate(d.get('candidates',[]),1):
        dm[x[0]]=(dm.get(x[0],'')+' '+str(i)).strip()
    fm={}
    for i,a in picked:
        if a[0] not in fm.get(a[9],''): fm[a[9]]=fm.get(a[9],'')+a[0]
    val=dict(name=e(p['name']),company=e(p['company']),loop=e(p['loop']),title=NAMES[key],metric=e(p['metric']),base=e(p.get('base') or '待核实'),start=e(p['start']),end=e(p['end']),business=e(p.get('business') or p['company']))
    if key=='current':
        val.update(map=graph(g,'c'),body=details(g))
    if key=='diagnosis':
        names={x[0]:x[3] for x in g['nodes']}
        val.update(map=graph(g,'d',dm),body=table(['优先级 · 环节','表现','判断依据','可能影响','调查线索'],[[str(i)+' · '+names[x[0]]]+x[1:] for i,x in enumerate(d['candidates'],1)])+'<h2>主卡点诊断表</h2>'+cards([('优先查这里',d['priority']),('追问记录',d['why']),('根因假设',d['root']),('其他解释',d['other']),('怎么验证',d['test']),('观察指标',d['measure'])]))
    if key=='future':
        val.update(map=graph(s['future'],'f',fm),body=(table(['改动','原来','改后','针对的根因','为何有效','人机分工','预期与指标','条件与风险'],[[f'{i} · '+a[0]+' · '+a[8]]+a[1:8] for i,a in picked]) if picked else '<p>暂未采纳改动，保留原流程。</p>')+('<p>学员确认 · '+e(s['noDelete'])+'</p>' if s.get('noDelete') else '')+details(s['future']))
    if key=='systems':
        val.update(body=table(['AI 系统与知识库','对应卡点','根因','承担的任务','人机分工','作用','增长指标'],sysrows) if sysrows else '<p>本次无需新增 AI 系统。先验证流程和规则调整。</p>')
    if key=='report':
        rep=s['report']
        a=actions[rep['pick']-1] if rep['pick'] else None
        val.update(t1=e(rep['titles'][0]),t2=e(rep['titles'][1]),t3=e(rep['titles'][2]),cmap=graph(g,'rc',{},True),dmap=graph(g,'rd',dm,True),fmap=graph(s['future'],'rf',fm,True),fact=e(d['candidates'][0][2]),root=e(d['root']),other=e(d['other']),test=e(d['test']),change=e((a[0]+' · '+a[1]+' → '+a[2]+'（'+a[8]+'）') if a else '暂不调整，先补证据'),work=e(a[5] if a else d['measure']),systems=e('、'.join(row[0] for row in sysrows) or '暂无新增'),close=e(rep['close']))
    val['css']=(ROOT/'references/swimlane.css').read_text(encoding='utf-8')
    src=(ROOT/'assets'/(key+'.html')).read_text(encoding='utf-8')
    return re.sub(r'\{\{(\w+)\}\}',lambda match:val[match[1]],src)
