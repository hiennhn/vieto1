#!/usr/bin/env python3
"""Structural dialogue checks and context-review candidates, not semantic judgments."""
from __future__ import annotations
import argparse,json,re,sys
from pathlib import Path
from check_prose import analyze, sections_from_markdown, print_report, inspect_physical_dialogue
QUOTED=re.compile(r'“([^”\n]+)”|"([^"\n]+)"|«([^»\n]+)»|‘([^’\n]+)’')
SPEECH_INTRO=re.compile(r'\b(?:nói|hỏi|đáp|bảo|quát|thì thầm|lên tiếng|cất giọng|trả lời|tiếp lời|thốt)\b[^.!?]{0,65}[:：]\s*$',re.I)
INDIRECT=re.compile(r'\b(?:nói|bảo|giải thích|đáp|trả lời|khẳng định|thừa nhận|nhắc|kể|thông báo|căn dặn|yêu cầu|hỏi)\s+(?:rằng|là|về việc|(?:nàng|hắn|cô|anh|người|họ|ta|em|chị|ngươi)\s+(?:rằng|có|đã|vì sao|tại sao|phải|đừng|nên|hãy|muốn))\b|\b(?:hỏi|muốn biết)\s+(?:vì sao|tại sao|liệu|khi nào|bao giờ|ở đâu)\b|\b(?:hai người|cả hai|họ)\s+(?:nói chuyện|trò chuyện|trao đổi|bàn luận)\b',re.I)
# Review candidates only: these patterns also match legitimate offstage reporting.
SPEECH_SUMMARY=re.compile(
    r'\b(?:dặn|căn dặn|nhắc nhở|bảo|sai|ra lệnh|yêu cầu|chỉ thị|nhờ|cấm|hỏi|đề nghị|khuyên|cho phép)\s+(?:[\w–-]+\s+){1,5}(?:phải|hãy|đừng|chớ|nên|không được|đi|đến|làm|dọn|mang|lấy|chuẩn bị|trở về|thu dọn|chờ|báo lại|ra ngoài|về)\b'
    r'|\b(?:nói|kể|kể lại|giải thích|trình bày|thông báo|nhắc lại|thuật lại|trả lời|đáp|hỏi|dặn dò|bàn bạc|trao đổi)\s+(?:qua loa|vắn tắt|ngắn gọn|đại khái|sơ qua|một lượt|một hồi|vài câu|vài lời|thêm vài câu|thêm vài lời|dài dòng|cặn kẽ|đầu đuôi|mọi chuyện|tất cả|nội dung|tình hình|lý do|nguyên do|chi tiết|xong|về việc)\b'
    r'|\b(?:hai người|cả hai|họ|mọi người|cả nhóm)\s+(?:cùng\s+)?(?:bàn bạc|bàn luận|trao đổi|trò chuyện|nói chuyện|thảo luận|hỏi han|tâm sự|đối đáp|tranh luận)(?:\b)'
    r'|\b(?:sau khi|sau một hồi|vừa|đã)\s+(?:dặn dò|dặn xong|nói chuyện|trò chuyện|trao đổi|bàn bạc|bàn xong|giải thích|thỏa thuận|thương lượng|thảo luận|tranh luận)\b'
    r'|\b(?:dặn|nói|bàn|hỏi|giải thích|trao đổi|thương lượng|trò chuyện)\s+(?:xong|hết lời|đủ điều|đôi lời|mấy câu|thêm mấy câu)\b', re.I)

SWITCH=re.compile(r'\b(?:đáp|trả lời|hỏi lại|ngắt lời|xen vào)\b',re.I)
TAG=re.compile(r'\b(?:nói|hỏi|bảo|quát|thì thầm|lên tiếng|cất giọng|trả lời|tiếp lời|đáp|thốt)\b',re.I)
DEPTH=re.compile(r'\b(?:sau một hồi|sau khi (?:trò chuyện|trao đổi|bàn bạc|tranh luận)|(?:tìm|dùng) (?:đủ|mọi) cách|(?:nói chuyện|trò chuyện|tranh luận|bàn bạc) (?:rất lâu|khá lâu|một hồi|suốt|với nhau)|(?:kể|nói) (?:cho .*? )?(?:nhiều|đủ) (?:chuyện|điều)|(?:có|trải qua) (?:một )?(?:khoảng thời gian|buổi chiều|buổi tối) (?:rất |vô cùng )?(?:vui vẻ|thú vị|hạnh phúc)|(?:thường xuyên|liên tục) (?:tìm cách|lấy lòng|trêu ghẹo)|(?:cuối cùng|sau cùng) (?:cũng )?(?:thống nhất|đồng ý|nhượng bộ))\b',re.I)

def inspect_dialogue(raw):
    embedded=[];indirect=[];multi=[];depth=[];direct=0
    for sec,group in enumerate(sections_from_markdown(raw),1):
        for p in group:
            s=p.content.strip();matches=list(QUOTED.finditer(s));start=bool(re.match(r'^[“"«‘—]\s*\S',s));direct+=int(start)
            item={'section':sec,'line':p.line,'excerpt':s[:220]}
            def speech(m):
                spoken=next(x for x in m.groups() if x is not None).strip();before=s[:m.start()]
                return bool(re.search(r'[.!?…][”\'’)]?$',spoken) or SPEECH_INTRO.search(before))
            turns=[m for m in matches if speech(m)]
            if turns and not start:
                prefix=s[:turns[0].start()].strip()
                if SPEECH_INTRO.search(prefix) or re.search(r'[.!?…]$',prefix):embedded.append(item)
                else:multi.append({**item,'reason':'Ngoặc kép trong đoạn kể; phân biệt lời nói với trích dẫn.'})
            if len(turns)>=2:
                for a,b in zip(turns,turns[1:]):
                    bridge=s[a.end():b.start()]
                    if SWITCH.search(bridge) or not bridge.strip() or TAG.search(bridge):
                        multi.append({**item,'reason':'Rà chủ thể các lời liền nhau; cùng người có thể tiếp lời.'});break
            outside=QUOTED.sub(' ',s)
            if INDIRECT.search(outside) or SPEECH_SUMMARY.search(outside):indirect.append({**item,'reason':'Có thể đang lược lời nói; rà toàn cảnh, không tự coi là lỗi hoặc ngoại lệ.'})
            if DEPTH.search(outside):depth.append({**item,'reason':'Có dấu hiệu nén diễn biến; xét trọng tâm và dụng ý, không tự kết luận lỗi.'})
    phy=inspect_physical_dialogue(raw)
    return {'direct_turn_paragraphs':direct,'embedded_dialogue':embedded,'ambiguous_dialogue':multi,'indirect_speech_candidates':indirect,'depth_candidates':depth,**phy,'dialogue_layout_passed':not embedded and phy['physical_dialogue_passed'],'speaker_review_required':bool(multi),'context_review_required':bool(multi or indirect or depth or phy['physical_dialogue_candidates'])}

def report(raw,min_words):
    base=analyze(raw,min_words);d=inspect_dialogue(raw)
    return {**base,**d,'passed':base['passed'] and d['dialogue_layout_passed'],'semantic_review_status':'not_assessed_by_script','dialogue_note':'passed chỉ xác nhận phép dò kỹ thuật; mọi ứng viên phải rà ngữ cảnh.'}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('manuscript',type=Path);a.add_argument('--min-words',type=int,default=0);a.add_argument('--json',action='store_true');v=a.parse_args()
    if v.min_words<0:a.error('--min-words phải không âm')
    try:r=report(v.manuscript.read_text(encoding='utf-8-sig'),v.min_words)
    except (OSError,UnicodeError) as e:print(e,file=sys.stderr);return 3
    if v.json:print(json.dumps(r,ensure_ascii=False,indent=2))
    else:
        print_report(r)
        for k in ('embedded_dialogue','ambiguous_dialogue','indirect_speech_candidates','depth_candidates'):print(k+':',json.dumps(r[k],ensure_ascii=False))
    return 0 if r['passed'] else 2
if __name__=='__main__':raise SystemExit(main())
