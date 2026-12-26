#!/usr/bin/env python3
"""Validate final-manuscript hash, form, review coverage and evidence references; not literary meaning."""
from __future__ import annotations
import argparse,hashlib,json,unicodedata
from pathlib import Path
from check_dialogue import report
from check_prose import sections_from_markdown,is_dialogue_turn
CHECKS=('interaction','language','voice','directness','layout','redundancy')
SOFT=('ambiguous_dialogue','indirect_speech_candidates','physical_dialogue_candidates','depth_candidates','repeated_phrase_candidates','rhythm_candidates','classification_candidates')
MODES={'scene','interiority','narration','summary','constraint','ellipsis','background'}
SCHEMA_VERSION=3
INTENTS={"develop","fact","compress","constraint"}
DEVELOPED_MODES={"scene","interiority","narration"}

def inventory(data:bytes,min_words:int=0)->dict:
    raw=data.decode('utf-8-sig');base=report(raw,min_words);paragraphs=[]
    for sec,group in enumerate(sections_from_markdown(raw),1):
        for p in group:paragraphs.append({'id':len(paragraphs)+1,'section':sec,'line':p.line,'text':p.content,'dialogue_candidate':is_dialogue_turn(p),'question_mark_candidate':'?' in p.content})
    candidates=[]
    for kind in SOFT+('motif_candidates',):
        for i,hit in enumerate(base[kind],1):
            prefix='motif' if kind=='motif_candidates' else kind
            candidates.append({**hit,'id':f'{prefix}:{i}','kind':prefix})
    return {'schema_version':SCHEMA_VERSION,'sha256':hashlib.sha256(data).hexdigest(),'min_words':min_words,'paragraphs':paragraphs,'candidates':candidates,'form':base,'semantic_review_status':'not_assessed_by_script'}

def nonempty(x):return isinstance(x,str) and bool(x.strip())
def valid_range(a,b,n):return type(a) is int and type(b) is int and 1<=a<=b<=n
def norm(x):return ' '.join(unicodedata.normalize('NFC',x).split())

def valid_witness(inv,w,a,b):
    # Evidence must point to an actual physical paragraph of this final draft.
    if not isinstance(w,dict):return False
    pid=w.get('paragraph');excerpt=w.get('excerpt')
    return (type(pid) is int and a<=pid<=b and nonempty(excerpt)
            and norm(excerpt) in norm(inv['paragraphs'][pid-1]['text']))

def validate(inv,review):
    errors=[]
    if not isinstance(review,dict):review={};errors.append('Sổ rà phải là JSON object.')
    if review.get('schema_version')!=SCHEMA_VERSION:errors.append('Sai phiên bản schema sổ rà; cần schema 3.')
    if review.get('sha256')!=inv['sha256']:errors.append('Hash bản thảo không khớp; sổ rà đã cũ hoặc sai bản.')
    if type(review.get('min_words')) is not int or review['min_words']!=inv['min_words']:errors.append('Ngưỡng độ dài của sổ rà không khớp.')
    if not inv['form']['passed']:errors.append('Kiểm định định lượng hoặc bố cục không đạt.')
    n=len(inv['paragraphs'])
    if not n:errors.append('Không có đoạn truyện để nghiệm thu.')
    units=review.get('units')
    if not isinstance(units,list):units=[];errors.append('Thiếu danh sách đơn vị rà.')
    expected=1
    for i,u in enumerate(units,1):
        if not isinstance(u,dict):errors.append(f'Đơn vị {i} sai kiểu.');continue
        a,b=u.get('start'),u.get('end')
        if not valid_range(a,b,n) or a!=expected:errors.append(f'Đơn vị {i}: phạm vi không liên tục/hợp lệ; cần bắt đầu tại {expected}.')
        else:expected=b+1
        checks=u.get('checks')
        if not isinstance(checks,dict) or any(checks.get(k)!='pass' for k in CHECKS):errors.append(f'Đơn vị {i}: thiếu hoặc chưa đạt một trong sáu mặt rà.')
        if not nonempty(u.get('evidence')):errors.append(f'Đơn vị {i}: thiếu căn cứ rà.')
        at=u.get('at')
        if (not isinstance(at,dict) or at.get('status')!='pass'
                or not nonempty(at.get('reader_effect')) or not nonempty(at.get('challenge'))):
            errors.append(f'Đơn vị {i}: thiếu hoặc chưa đạt rà chuyển hóa AT.')
        elif (valid_range(a,b,n) and not valid_witness(inv,at.get('witness'),a,b)):
            errors.append(f'Đơn vị {i}: chứng cứ AT không có trong đoạn đã rà.')
        elif norm(at['reader_effect'])==norm(at['challenge']):
            errors.append(f'Đơn vị {i}: chức năng tự sự và phép phản chứng AT bị trùng.')
    if expected!=n+1:errors.append(f'Chưa bao phủ toàn bộ {n} đoạn; vị trí kế tiếp {expected}.')
    g=review.get('global_review')
    if not isinstance(g,dict) or g.get('status')!='pass' or not nonempty(g.get('evidence')):errors.append('Thiếu hoặc chưa đạt rà chéo toàn chương.')
    nr=review.get('narrative_review');reqs=nr.get('requirements') if isinstance(nr,dict) else None
    if not isinstance(nr,dict) or nr.get('status')!='pass' or not nonempty(nr.get('evidence')):errors.append('Thiếu hoặc chưa đạt rà chiều sâu NR/ND/AT toàn văn.')
    if not isinstance(reqs,list) or not reqs:errors.append('Thiếu đối chiếu yêu cầu trọng yếu.');reqs=[]
    seen_req=set()
    for i,q in enumerate(reqs,1):
        if not isinstance(q,dict):errors.append(f'Yêu cầu {i}: sai kiểu.');continue
        qid=q.get('id');mode=q.get('mode');a,b=q.get('start'),q.get('end')
        if not nonempty(qid) or qid in seen_req:errors.append(f'Yêu cầu {i}: ID thiếu/trùng.')
        else:seen_req.add(qid)
        if not nonempty(q.get('requirement')) or q.get('status')!='pass' or not nonempty(q.get('evidence')):errors.append(f'Yêu cầu {i}: thiếu căn cứ hoặc chưa đạt.')
        if not isinstance(mode,str) or mode not in MODES:errors.append(f'Yêu cầu {i}: mode không hợp lệ.')
        if not valid_range(a,b,n):errors.append(f'Yêu cầu {i}: phạm vi bản thảo không hợp lệ.');continue
        intent=q.get('intent')
        if not isinstance(intent,str) or intent not in INTENTS:
            errors.append(f'Yêu cầu {i}: thiếu phân loại chất liệu AT.')
        elif (intent=='constraint') != (mode=='constraint'):
            errors.append(f'Yêu cầu {i}: phạm vi constraint không nhất quán.')
        elif intent=='develop':
            if not isinstance(mode,str) or mode not in DEVELOPED_MODES:
                errors.append(f'Yêu cầu {i}: trọng tâm cần triển khai, không thể chỉ báo/lược kể.')
            witnesses=q.get('witnesses')
            if not isinstance(witnesses,list) or not all(valid_witness(inv,w,a,b) for w in witnesses):
                errors.append(f'Yêu cầu {i}: thiếu hoặc sai vị trí chứng cứ diễn biến.')
            else:
                ids=[w['paragraph'] for w in witnesses]
                # One-paragraph excerpts can be genuinely complete; don't force padding.
                if len(ids)<(2 if a<b else 1) or any(x>=y for x,y in zip(ids,ids[1:])):
                    errors.append(f'Yêu cầu {i}: cần chứng cứ tiến trình theo thứ tự, ở các đoạn khác nhau nếu dải nhiều đoạn.')
        if mode in ('summary','ellipsis','background','narration','constraint') and not nonempty(q.get('reason')):errors.append(f'Yêu cầu {i}: thiếu lý do chọn cách kể/ràng buộc.')
        # A constraint can be satisfied by absence; an excerpt cannot prove absence.
        if mode!='constraint' or q.get('excerpt') is not None:
            excerpt=q.get('excerpt')
            source=norm(' '.join(p['text'] for p in inv['paragraphs'][a-1:b]))
            if not nonempty(excerpt) or norm(excerpt) not in source:errors.append(f'Yêu cầu {i}: trích dẫn không có trong phạm vi bản cuối.')
    resolutions=review.get('resolutions')
    if not isinstance(resolutions,list):resolutions=[];errors.append('Thiếu danh sách xử lý cảnh báo.')
    valid={c['id'] for c in inv['candidates']};seen=set()
    for r in resolutions:
        if not isinstance(r,dict) or not isinstance(r.get('id'),str):errors.append('Mục xử lý cảnh báo sai kiểu.');continue
        cid=r['id']
        if cid not in valid or cid in seen:errors.append(f'Cảnh báo không tồn tại hoặc bị ghi trùng: {cid}.')
        seen.add(cid)
        if r.get('status')!='retained' or not nonempty(r.get('reason')):errors.append(f'Cảnh báo chưa giải quyết: {cid}.')
    for cid in sorted(valid-seen):errors.append(f'Chưa rà cảnh báo: {cid}.')
    return {'passed':not errors,'schema_version':SCHEMA_VERSION,'sha256':inv['sha256'],'form_passed':inv['form']['passed'],'paragraph_count':n,'unit_count':len(units),'candidate_count':len(valid),'requirement_count':len(reqs),'errors':errors,'semantic_review_status':'declared_by_reviewer_not_verified','note':'Kiểm hình thức, độ bao phủ, hash, phân loại và vị trí chứng cứ AT. Không xác minh yêu cầu có được phân loại/liệt kê đúng hay nhận định ngữ nghĩa có đúng.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manuscript',type=Path);p.add_argument('--min-words',type=int,default=0);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--inventory',action='store_true');g.add_argument('--review',type=Path);a=p.parse_args()
    if a.min_words<0:p.error('--min-words phải không âm')
    try:
        inv=inventory(a.manuscript.read_bytes(),a.min_words)
        if a.inventory:print(json.dumps(inv,ensure_ascii=False,indent=2));return 0
        result=validate(inv,json.loads(a.review.read_text(encoding='utf-8-sig')));print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result['passed'] else 2
    except (OSError,UnicodeError,json.JSONDecodeError) as e:print(json.dumps({'passed':False,'error':str(e)},ensure_ascii=False));return 3
if __name__=='__main__':raise SystemExit(main())
