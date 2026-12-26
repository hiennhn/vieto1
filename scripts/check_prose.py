#!/usr/bin/env python3
"""Vieto1: structural checks; ambiguous literary cases require review."""
from __future__ import annotations
import argparse, json, re, sys, unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
RULE = re.compile(r'^\s{0,3}(?:-{3,}|\*{3,}|_{3,})\s*$')
HEADING = re.compile(r'^\s{0,3}#{1,6}\s+\S')
# Narrow, explicit non-story markers. Do not discard arbitrary italic prose.
STATUS = re.compile(r'^\s*\*(?:(?:Hết\s+)?Chương\s+[^*\n]{1,80}|Cảnh(?:\s+[^*\n]{1,80})?)\s*[—–-]\s*(?:bản thảo|đã xác lập|chưa xác lập|chính văn)[^\n]*\*\s*$',re.I)
END_NOTE = re.compile(r'^\s*\*{0,2}Hết chương(?:\s+[^\n*]{1,100})?\*{0,2}\s*\.?$',re.I)
QUOTE_START = re.compile(r'^[“"‘«—]\s*\S')
PHYSICAL_QUOTE = re.compile(r'^[“"«‘]\s*\S')
PHYSICAL_DASH = re.compile(r'^—\s*\S')
SPEECH_END = re.compile(r'[.!?…][”"»’]')
SPEECH_TAG_AFTER = re.compile(r'[”"»’]\s*(?:[,—–]\s*)?[^.!?]{0,80}\b(?:nói|hỏi|đáp|trả lời|quát|thì thầm|lên tiếng|tiếp lời)\b',re.I)
FENCE = re.compile(r'^(`{3,}|~{3,})')
SENTENCE_END = re.compile(r'[.!?…]+(?:[”"’»)\]]+)?(?=\s|$)')
ABBREV = re.compile(r'\b(?:TS|ThS|PGS|GS|BS|TP|Q|P|Mr|Mrs|Dr|St|v\.v|VD)\.(?=\s|$)',re.I)
@dataclass
class Paragraph:
    line: int
    content: str

def metadata_line(s):
    return bool(HEADING.match(s) or STATUS.fullmatch(s) or END_NOTE.fullmatch(s))

def visible_lines(raw):
    fence=None
    for no,line in enumerate(unicodedata.normalize('NFC',raw).splitlines(),1):
        t=line.strip(); m=FENCE.match(t)
        if m and (fence is None or (m[1][0]==fence[0] and len(m[1])>=len(fence) and not t[len(m[1]):].strip())):
            fence=m[1] if fence is None else None
            yield no,'';continue
        if fence is None: yield no,line

def sections_from_markdown(raw):
    groups=[[]]; paragraph=[]; first=1
    def flush():
        nonlocal paragraph
        if paragraph: groups[-1].append(Paragraph(first,' '.join(paragraph).strip()));paragraph=[]
    for no,line in visible_lines(raw):
        t=line.strip()
        if RULE.fullmatch(line): flush();groups.append([]);continue
        if not t or metadata_line(t): flush();continue
        if not paragraph:first=no
        # Do not split a physical paragraph merely because its next line begins with a quote.
        paragraph.append(t)
    flush();return groups

def is_dialogue_turn(p):
    s=p.content.lstrip(' >\t')
    # Only actual leading quote/dash candidates are excluded. Embedded dialogue is checked separately.
    return bool(QUOTE_START.match(s))

def sentence_count(text):
    text=ABBREV.sub(lambda m:m[0].replace('.','·'),text)
    return max(1,len(SENTENCE_END.findall(text)))

def inspect_physical_dialogue(raw):
    errors=[];candidates=[];previous='';previous_line=0;current='';section=1
    for no,line in visible_lines(raw):
        t=line.strip()
        if RULE.fullmatch(line):section+=1;previous=current='';continue
        if not t or metadata_line(t) or t.startswith('>'):previous=current='';continue
        opened=(current.count('“')>current.count('”') or current.count('«')>current.count('»') or current.count('‘')>current.count('’') or current.count('"')%2==1)
        q,d=bool(PHYSICAL_QUOTE.match(t)),bool(PHYSICAL_DASH.match(t))
        if previous and (q or d) and not opened:
            item={'section':section,'line':no,'previous_line':previous_line,'excerpt':t[:220],'previous_excerpt':previous[:140],'reason':'Lượt thoại bắt đầu trên dòng liền kề, không có dòng trống phân đoạn.'}
            if d or SPEECH_END.search(t) or SPEECH_TAG_AFTER.search(t) or previous.endswith((':','：')):errors.append(item)
            else:candidates.append({**item,'reason':'Xác minh dòng mở ngoặc kép là lượt thoại hay trích dẫn.'})
        previous,previous_line=t,no;current=(current+' '+t).strip()
    return {'missing_dialogue_blank_lines':errors,'physical_dialogue_candidates':candidates,'physical_dialogue_passed':not errors}

MOTIFS=[('trang phục xô lệch/chỉnh lại',('tay áo','ống tay','vạt áo','cổ áo','nếp áo','gấu áo'),('xô lệch','xộc xệch','nhăn','lệch','vuốt','chỉnh','sửa','kéo lại')),
('nắm/siết tay để bộc lộ cảm xúc',('tay','bàn tay','nắm tay','ngón tay'),('siết','nắm chặt','co chặt','nắm lại')),
('cúi đầu/né ánh nhìn',('đầu','mắt','ánh mắt','mặt'),('cúi','tránh','lảng','ngoảnh đi')),
('cười nhẹ/cười nhạt',('cười',),('khẽ','nhạt','nhếch','mỉm'))]
# Additional candidates for repeated phrases, not a semantic similarity engine.
PHRASES=('không khỏi','bất giác','lập tức','một lúc lâu','không nói gì','khóe môi','mím môi','thở dài','ngẩng đầu','nhìn một lúc','chậm rãi','khẽ gật đầu')
def whole(text, phrase): return bool(re.search(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',text))

def analyze(raw,min_words=0):
    physical=inspect_physical_dialogue(raw);groups=sections_from_markdown(raw);words=sum(len(p.content.split()) for group in groups for p in group)
    sections=[];hits=defaultdict(list);phrase_hits=defaultdict(list);clusters=[];classification=[]
    for sec,group in enumerate(groups,1):
        narrated=[p for p in group if not is_dialogue_turn(p)];single=[p for p in narrated if sentence_count(p.content)==1];n,k=len(narrated),len(single)
        sections.append({'section':sec,'narration_paragraphs':n,'single_sentence_paragraphs':k,'percent':round(100*k/n,2) if n else None,'passed':n==0 or 100*k<8*n,'single_locations':[{'line':p.line,'excerpt':p.content[:140]} for p in single]})
        run=[]
        def add_run():
            if len(run)>=2:clusters.append({'section':sec,'line':run[0].line,'lines':[x.line for x in run],'reason':'Các đoạn kể một câu liền nhau; rà nhịp, không phải ngưỡng mới.'})
        for p in group:
            s=p.content.casefold()
            if not is_dialogue_turn(p) and sentence_count(p.content)==1:run.append(p)
            else:add_run();run=[]
            if is_dialogue_turn(p) and not (SPEECH_END.search(p.content) or SPEECH_TAG_AFTER.search(p.content) or PHYSICAL_DASH.match(p.content)):
                classification.append({'section':sec,'line':p.line,'excerpt':p.content[:160],'reason':'Đoạn mở ngoặc kép thiếu dấu hiệu phát ngôn rõ; xác minh phân loại.'})
            for name,objects,actions in MOTIFS:
                if any(whole(s,o) for o in objects) and any(whole(s,a) for a in actions):hits[name].append({'section':sec,'line':p.line,'excerpt':p.content[:110]})
            for phrase in PHRASES:
                if whole(s,phrase):phrase_hits[phrase].append({'section':sec,'line':p.line,'excerpt':p.content[:110]})
        add_run()
    motifs=[{'motif':name,'occurrences':len(loc),'locations':loc} for name,loc in hits.items() if len(loc)>=2]
    repeats=[{'phrase':name,'occurrences':len(loc),'locations':loc} for name,loc in phrase_hits.items() if len(loc)>=4]
    form=all(s['passed'] for s in sections);wp=words>=min_words
    return {'passed':wp and form and physical['physical_dialogue_passed'],**physical,'paragraphs_passed':form,'words_passed':wp,'words':words,'min_words':min_words,'sections':sections,'motif_candidates':motifs,'repeated_phrase_candidates':repeats,'rhythm_candidates':clusters,'classification_candidates':classification,'notes':'Đếm đơn vị cách trắng và dấu câu theo heuristic; cảnh báo cần đọc ngữ cảnh. Không chứng nhận ngữ nghĩa.'}

def print_report(r):
    for s in r['sections']:print(f"Phần {s['section']}: {s['single_sentence_paragraphs']}/{s['narration_paragraphs']} ({s['percent']}%) — {'ĐẠT' if s['passed'] else 'KHÔNG ĐẠT'}")
    print(f"Độ dài: {r['words']}/{r['min_words']}")
    print('Kết quả kỹ thuật:', 'ĐẠT theo phép dò' if r['passed'] else 'KHÔNG ĐẠT')
    for key in ('missing_dialogue_blank_lines','physical_dialogue_candidates','motif_candidates','repeated_phrase_candidates','rhythm_candidates','classification_candidates'):
        if r[key]:print(key+':',json.dumps(r[key],ensure_ascii=False))

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('manuscript',type=Path);a.add_argument('--min-words',type=int,default=0);a.add_argument('--json',action='store_true');v=a.parse_args()
    if v.min_words<0:a.error('--min-words phải không âm')
    try:r=analyze(v.manuscript.read_text(encoding='utf-8-sig'),v.min_words)
    except (OSError,UnicodeError) as e:print(e,file=sys.stderr);return 3
    if v.json:print(json.dumps(r,ensure_ascii=False,indent=2))
    else:print_report(r)
    return 0 if r['passed'] else 2
if __name__=='__main__':raise SystemExit(main())
