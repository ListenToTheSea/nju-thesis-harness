#!/usr/bin/env python3
"""南京大学硕士论文写作辅助。只使用 Python 3.9+ 标准库，默认离线。"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[1]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
DEGREES = {"academic": "学术学位", "professional": "专业学位"}
SAMPLE = [
    ("绪论", 25, 22, "提出研究问题，交代已有工作的局限"),
    ("研究设计与方法", 20, 18, "界定对象、材料来源、分析步骤和判断标准"),
    ("研究结果与分析", 30, 35, "用可核查的证据逐一回答问题"),
    ("讨论", 18, 18, "比较已有研究，评价替代解释和适用范围"),
    ("结论与展望", 7, 7, "总结贡献，并界定仍待解决的问题"),
]


def outside(path):
    p = Path(path).resolve()
    if p == ROOT or ROOT in p.parents:
        raise ValueError("写入位置须在技能目录之外。请使用单独的论文项目目录。")
    return p


def default_plan(degree, words, pages):
    return dict(degree=degree, words=words, pages=pages, chapters=[
        dict(title=t, word_weight=w, page_weight=p, aim=a) for t, w, p, a in SAMPLE
    ])


def allocate(total, weights):
    """最大余数法分配整数，保证每个项目至少 1，合计精确。"""
    if not weights or type(total) is not int or total < len(weights):
        raise ValueError("总字数和总页数都须为整数且不能少于章节数。")
    if any(type(k) not in (int, float) or not (0 < k <= 1000000) for k in weights):
        raise ValueError("章权重须为正数，且不超过 1000000。")
    s = sum(weights)
    exact = [total * (k / s) for k in weights]
    vals = [max(1, math.floor(n)) for n in exact]
    while sum(vals) < total:
        vals[max(range(len(vals)), key=lambda i: exact[i]-vals[i])] += 1
    while sum(vals) > total:
        vals[max((i for i, v in enumerate(vals) if v > 1),
                 key=lambda i: vals[i]-exact[i])] -= 1
    return vals


def budget(conf):
    if not isinstance(conf, dict) or conf.get("degree") not in DEGREES:
        raise ValueError("请填写 degree 为 academic 或 professional。")
    parts = conf.get('chapters')
    if not isinstance(parts, list) or not 1 <= len(parts) <= 100:
        raise ValueError("chapters 应包含 1 至 100 章。")
    for p in parts:
        if not isinstance(p, dict) or any(not isinstance(p.get(k), str) or
                not p[k].strip() or re.search(r"[\n\r|]", p[k]) for k in ("title", "aim")):
            raise ValueError("每章必须给出单行的 title 和 aim，请避免竖线。")
    for k in ('words', 'pages'):
        if type(conf.get(k)) is not int or not 1 <= conf[k] <= 10000000:
            raise ValueError("words 和 pages 请填写有效的正整数。")
    ws = allocate(conf['words'], [p.get('word_weight') for p in parts])
    ps = allocate(conf['pages'], [p.get('page_weight') for p in parts])
    out = ["# 南京大学硕士论文分章计划", "",
           "学位类型为%s。正文目标 %d 字，约 %d 页。此表为可调整的估算，页数含图表，不计前置页、文后文献和附录。" %
           (DEGREES[conf['degree']],sum(ws),sum(ps)), "",
           "|章|主题|目标字数|正文页码|页数|本章任务|", "|---:|---|---:|---:|---:|---|"]
    at = 1
    for i, (part, n, span) in enumerate(zip(parts, ws, ps), 1):
        out.append(f"|{i}|{part['title']}|{n}|{at}–{at+span-1}|{span}|{part['aim']}|")
        at += span
    out.extend([f"|合计||{sum(ws)}|1–{at-1}|{at-1}||", "",
                "## 正文以外的版面", "",
                "封面与答辩签字页沿用学校表单。题名、声明和前言分别排版。中英文摘要按实际篇幅排，目录和清单由 Word 生成。致谢、文献、附录分别核算。", "",
                "## 每章完成后", "",
                "- 写清本章回答的问题，并定位到支持结论的证据。", 
                "- 对照实际图表占页，调整剩余各章的页数权重。",
                "- 更改结构时同步核对 Word 标题、题注、目录与交叉引用。", "",
                "修改 plan.json 后运行 plan 重算。此文件会被重建，写作笔记请另存。"])
    return "\n".join(out) + "\n"


def init(args):
    root = outside(args.folder)
    if root.exists():
        raise ValueError("项目路径已经存在，请指定新的目录以免覆盖文件。")
    conf = default_plan(args.degree, args.words, args.pages)
    txt = budget(conf)
    src = ROOT / 'assets' / (args.degree+'.docx')
    if not src.is_file():
        raise ValueError('缺少模板文件，请重新解压完整发行包。')
    root.mkdir(parents=True, exist_ok=False)
    with src.open('rb') as original, (root/'draft.docx').open('xb') as draft:
        shutil.copyfileobj(original,draft)
    with (root/'plan.json').open('x',encoding='utf-8') as file:
        file.write(json.dumps(conf,ensure_ascii=False,indent=2)+'\n')
    with (root/'plan.md').open('x',encoding='utf-8') as file:
        file.write(txt)
    print("已创建 draft.docx、plan.json 和 plan.md。请在项目副本中写作。")
    return 0


def plan(args):
    root = outside(args.folder)
    cf = root/'plan.json'
    target = root/'plan.md'
    if cf.is_symlink() or target.is_symlink():
        raise ValueError("请使用项目目录内的普通文件。")
    text = budget(json.loads(cf.read_text(encoding='utf-8-sig')))
    if target.exists() and not target.read_text(encoding='utf-8-sig').startswith('# 南京大学硕士论文分章计划'):
        raise ValueError("同名文件不是预算输出，请先移走该文件。")
    with tempfile.NamedTemporaryFile(dir=root,delete=False) as temp:
        path=Path(temp.name)
    try:
        path.write_text(text,encoding='utf-8')
        path.replace(target)
    finally:
        path.unlink(missing_ok=True)
    print("已重新生成 plan.md，未修改 Word 文件。")
    return 0


def parse_xml(buf):
    if b'<!DOCTYPE' in buf.upper():
        raise ValueError("文档包含未支持的 XML 声明。")
    return ET.fromstring(buf)


def prop(o, tag, attr='val', alt=''):
    item = o.find(W+tag) if o is not None else None
    return item.get(W+attr,alt) if item is not None else alt


def txt(p):
    return ''.join(n.text or '' for n in p.iter() if n.tag in (W+'t', M+'t'))


def inspect(path, stage):
    """只输出位置、问题类别与数字，不复制文稿或作者信息。"""
    if path.suffix.lower() != ".docx":
        raise ValueError("仅接受 DOCX 文件。")
    findings, notes, stats = [], [], []
    strict = stage!='draft'
    def flag(msg,hard=False):
        (findings if hard else notes).append(msg)
    with ZipFile(path) as z:
        names = z.namelist()
        if len(names)>12000 or len(set(names))!=len(names):
            raise ValueError("文档内部条目过多或重复。")
        parts = [k for k in names if k.endswith(('.xml','.rels'))]
        if sum(z.getinfo(k).file_size for k in parts)>64*1024*1024:
            raise ValueError("XML 超过 64 MiB，建议分章检查。")
        xml = {k:parse_xml(z.read(k)) for k in parts}
    if 'word/document.xml' not in xml:
        raise ValueError("没有找到 DOCX 主文档。")
    doc=xml['word/document.xml']
    body=doc.find(W+'body')
    if body is None:
        raise ValueError("此文档不含可识别的 Word 正文。")
    styles=xml.get('word/styles.xml',ET.Element('styles'))
    byid={e.get(W+'styleId'):e for e in styles.findall(W+'style')}
    def style(p):
        ident=prop(p.find(W+'pPr'),'pStyle')
        return prop(byid.get(ident),'name',alt=ident)
    def level(p):
        name=style(p).lower()
        m=re.fullmatch(r'(?:heading|标题)\s*([1-9])',name)
        return int(m[1]) if m else 0
    alltext=txt(doc)
    paragraphs=[p for p in body.iter(W+'p') if txt(p).strip() and
                not re.match(r'^(?:toc|目录)\s*\d+',style(p),re.I)]
    rows=[(p,style(p),txt(p).strip()) for p in paragraphs]
    terms=[re.sub(r'\s+','',s) for _,_,s in rows]
    story=[o for k,o in xml.items() if re.match(r'word/(document|header\d+|footer\d+|endnotes|footnotes)\.xml$',k)]
    codes=' '.join(s for o in story for s in
                   [n.text or '' for n in o.iter(W+'instrText')]+
                   [n.get(W+'instr','') for n in o.iter(W+'fldSimple')])
    secs=list(body.iter(W+'sectPr'))
    if not secs:flag("未识别到分节页面设置。")
    for n,sect in enumerate(secs,1):
        try:
            dims=sorted(int(prop(sect,'pgSz',k)) for k in ('w','h'))
            if abs(dims[0]-11906)>15 or abs(dims[1]-16838)>15:
                flag(f'第 {n} 节纸张尺寸偏离 A4。',True)
            for k,label,minimum in [('top','上',25),('left','左',25),('bottom','下',20),('right','右',20)]:
                mm=int(prop(sect,'pgMar',k))*25.4/1440
                if mm+.02<minimum:
                    flag(f'第 {n} 节{label}页边距 {mm:.1f} mm，低于参照值 {minimum} mm。',True)
        except (ValueError,TypeError):
            flag(f'第 {n} 节尺寸或边距信息不完整。')
    if not any(prop(s,'pgNumType','start')=='1' and prop(s,'pgNumType','fmt') in ('','decimal') for s in secs):
        flag('未检测到正文阿拉伯页码从 1 开始的设置。')
    if not any(prop(s,'type')=='oddPage' for s in secs):
        flag('未检测到奇数页分节符，请人工核对正文是否从右页起。')
    if not re.search(r'\bPAGE\b',codes,re.I):flag('未识别到自动页码域。')
    if not re.search(r'\bTOC\b',codes,re.I):flag('未识别到自动目录域，请核对目录页码。')
    if re.search(r'错误[!！]\s*(未找到|找不到|书签|引用|未定义)|Error!\s*(Bookmark|Reference source|No table|Not a valid)',alltext,re.I):
        flag("有失效的引用、书签或目录域。",True)
    slots=sum(len(re.findall(r'〔[^〕\n]{1,250}〕',txt(o))) for o in story)
    if slots:flag(f'有 {slots} 处疑似模板提示，含目录等重复显示。搜索“〔”逐处核对。',strict)
    for expected,desc in [('摘要','中文摘要'),('abstract','英文摘要'),('参考文献','参考文献表')]:
        if not any(s.lower()==expected for s in terms):
            flag('未识别到独立的'+desc+'标题，请人工核对。',strict)
    for pat,lang in [(r'^关\s*键\s*词\s*[:：]\s*(.*)','中文'),(r'^key\s*words?\s*[:：]\s*(.*)','英文')]:
        matches=[m.group(1) for _,_,s in rows if (m:=re.match(pat,s,re.I))]
        if not matches:
            flag('未识别到'+lang+'关键词行。',strict)
        else:
            count=len([k for k in re.split(r'[,，;；、]',matches[0]) if k.strip()])
            stats.append(f'{lang}关键词约 {count} 个')
            if not 3<=count<=8:flag(lang+'关键词数量可能不在 3–8 个范围内。')
    if stage=='final':
        for title in ['原创性声明','版权使用授权书','人工智能']:
            if title not in re.sub(r'\s+','',alltext):flag('请按当批材料包核对'+title+'相关表单。')
    levels=[(i,level(p)) for i,p in enumerate(paragraphs) if level(p)]
    starts=[i for i,n in levels if n==1]
    stats.append(f'识别到 {len(starts)} 个一级标题和 {len(secs)} 个文档节')
    last=0
    for i,n in levels:
        if n>last+1:flag(f'第 {i+1} 个非空段落附近可能跳过了标题层级。')
        last=n
    if not starts:flag('未识别到 Word 一级标题，请核对标题样式。')
    elif not re.search(r'绪论|引言|导论',terms[starts[0]]):flag('请核对是否以绪论独立成章。')
    if not any('结论' in terms[i] or '结语' in terms[i] for i in starts):
        flag('请核对有无结论或总结性讨论。')
    for i,(at,stop) in enumerate(zip(starts,starts[1:]+[len(rows)]),1):
        for k in range(at+1,stop):
            if terms[k] in ('参考文献','致谢') or rows[k][1]=='附录标题':
                stop=k;break
        if 1<i<len(starts) and not any('小结' in term for term in terms[at+1:stop]):
            flag(f'第 {i} 章未识别到小结，请检查是否需要补写。')
        content=' '.join(re.sub('〔[^〕]*〕','',s) for p,sty,s in rows[at+1:stop] if not level(p) and sty not in ('表头文字','表内文字','图题','表题','图版','正文公式'))
        count=len(re.findall(r'[\u3400-\u9fff]|[a-zA-Z0-9]+',content))
        stats.append(f'第 {i} 章粗计 {count} 个汉字或连续英文数字词组')
    numbered={}
    ref_at=next((j for j,v in enumerate(terms) if v=='参考文献'),None)
    if starts and ref_at is not None and starts[0]<ref_at:
        entries=0
        for _,sty,s in rows[ref_at+1:]:
            if sty=='附录标题' or s.startswith('附录'):
                break
            if sty=='文后文献' or re.match(r'^[\[［]\s*[0-9]+\s*[\]］]',s):
                entries+=1
        citations=[]
        for _,sty,s in rows[starts[0]:ref_at]:
            if sty in ('正文公式','图题','表题'):continue
            for m in re.finditer(r'[\[［](\d{1,5}(?:\s*[,，\-–—]\s*\d{1,5})*)[\]］]',s):
                citations.extend(int(n) for n in re.findall(r'\d+',m.group(1)))
        if entries:
            stats.append(f'识别到 {entries} 条文献样式段或方括号编号条目')
            if not citations:
                flag('未识别到方括号数字引文，请核对正文引用与文后条目。')
            elif max(citations)>entries or min(citations)<1:
                flag('有方括号引文序号超出识别到的文献表范围，请核对。')
            if citations and citations[0]!=1:
                flag('首个识别到的方括号引文未从 1 起，请检查首次引用顺序。')
        elif citations:
            flag('检测到数字引文，文献表格式需人工核对。')
    for _,st,t in rows:
        if st not in ('图题','表题','附录图题','附录表题','正文公式'):continue
        m=re.search(r'(\d+|[A-Z])[.．](\d+)',t)
        if not m:flag(st+'缺少可识别的章节号和序号。');continue
        key=(st,m.group(1));num=int(m.group(2))
        if num!=numbered.get(key,0)+1:flag(st+'可能存在重号或跳号，请先更新域。')
        numbered[key]=num
    if any('comments' in k.lower() for k in names):
        flag('文档含批注相关部件，请核对批注和作者信息。',strict)
    if any(e.tag in {W+'ins',W+'del',W+'moveFrom',W+'moveTo'} for o in story for e in o.iter()):
        flag('发现修订记录，请逐条审阅。',strict)
    if any(k.lower().endswith('vbaproject.bin') or k.startswith('word/embeddings/') for k in names):
        flag('有宏或嵌入对象，请核对来源和可能携带的信息。',strict)
    if stage=='blind':
        props=[e.text for k,o in xml.items() if k.startswith('docProps/') for e in o.iter()
               if e.tag.split('}')[-1] in {'creator','lastModifiedBy','Company','Manager'} and (e.text or '').strip()]
        if props:flag("文件属性中有作者、修改者或单位信息。",True)
        if re.search(r'指导教师|导师姓名|作者姓名|研究生姓名|学号|致\s*谢|申请学位期间|个人简历|南京大学|@[\w.-]+\.[A-Za-z]{2,}', ''.join(txt(o) for o in story)):
            flag("检测到身份或致谢相关词，可能来自表单、页眉或引文，请按院系要求逐项核对。")
        if any(n.tag==W+'vanish' for o in story for n in o.iter()):flag("含隐藏文字设置。")
        if any(k.startswith(('customXml/','docProps/custom')) for k in names):flag("含自定义数据，可能包括文献管理信息。")
        if any(k.startswith('word/media/') for k in names):flag("含图片，请核对图中文字、标志及图片元数据。")
        if any(n.get('TargetMode')=='External' for k,o in xml.items() if k.endswith('.rels') for n in o):
            flag("含外部链接，请确认其中没有个人或共享文件路径。")
    return [list(dict.fromkeys(items)) for items in (findings,notes,stats)]


def check(args):
    hard, notes, stats=inspect(Path(args.doc),args.stage)
    title={'draft':'起草','blind':'盲审副本','final':'归档'}[args.stage]
    lines=['# 南京大学硕士论文自查 · '+title,'',
           '报告只列出结构提示，不复制稿件段落。数字均为启发式统计，不能用于正式字数认定。']
    for head,items in [('需处理',hard),('提醒',notes),('结构统计',stats)]:
        lines+=['','## '+head,'']+['- '+t for t in (items or ['本轮未检出，仍需人工检查。'])]
    lines+=['','## 仍须人工复核','',
            '- 文件名、学位类型、签名与当批表单。盲审稿按所在院系规则核对可识别信息。',
            '- 更新全部域，检查首尾页、空白页、图表位置、公式、页码、目录与交叉引用。',
            '- 核对中英文摘要、论证依据、图表数据、引文真实性和实际使用的工具。',
            '- 本次检查不改稿，不生成匿名稿，也不构成审核通过的证明。']
    result='\n'.join(lines)+'\n'
    if args.out:
        dest=outside(args.out)
        if dest.suffix.lower()!='.md':raise ValueError('报告应使用新的 .md 文件。')
        with dest.open('x',encoding='utf-8') as fh:fh.write(result)
        print(f'报告已写入。需处理 {len(hard)} 项，提醒 {len(notes)} 项。')
    else:print(result)
    return int(bool(hard))


def verify(args):
    expected=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
    seen={p.relative_to(ROOT).as_posix():p for p in ROOT.rglob('*')
          if p.is_file() or p.is_symlink()}
    if set(seen)!=set(expected)|{'manifest.json'} or any(p.is_symlink() for p in seen.values()):
        raise ValueError('文件清单不一致，有额外文件、链接或文件缺失。')
    for name,key in expected.items():
        if hashlib.sha256(seen[name].read_bytes()).hexdigest()!=key:
            raise ValueError('内容与原始清单不一致，重新分发前请核对改动。')
    for degree in DEGREES:
        hard,_,_=inspect(ROOT/'assets'/(degree+'.docx'),'draft')
        if hard:raise ValueError('模板结构未通过自查。')
    print('文件清单与校验值一致。两份空白模板均可读取。')
    return 0


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    subs=cli.add_subparsers(dest='cmd',required=True)
    p=subs.add_parser('init',help='在技能目录外新建独立项目')
    p.add_argument('folder')
    p.add_argument('--degree',choices=sorted(DEGREES),required=True)
    p.add_argument('--words',type=int,default=40000,help='正文目标字数，默认仅为示例')
    p.add_argument('--pages',type=int,default=64,help='正文含图表的页数预算')
    p.set_defaults(run=init)
    p=subs.add_parser('plan',help='从项目内 plan.json 重建 plan.md')
    p.add_argument('folder')
    p.set_defaults(run=plan)
    p=subs.add_parser('check',help='只读检查 DOCX')
    p.add_argument('doc')
    p.add_argument('--stage',choices=['draft','blind','final'],default='draft')
    p.add_argument('--out',help='将报告写入新的 Markdown 文件')
    p.set_defaults(run=check)
    p=subs.add_parser('verify',help='检查技能文件和模板')
    p.set_defaults(run=verify)
    a=cli.parse_args(argv)
    try:
        return a.run(a)
    except OSError as e:
        print('无法读写文件。请检查路径、权限、占用情况或输出是否已存在。',file=sys.stderr)
    except (BadZipFile, ET.ParseError, UnicodeError, json.JSONDecodeError, RuntimeError, NotImplementedError):
        print('文件无法解析。请使用未加密的标准 DOCX 和 UTF-8 JSON。',file=sys.stderr)
    except (ValueError,OverflowError) as e:
        print(str(e),file=sys.stderr)
    return 2


if __name__=='__main__':
    sys.exit(main())

