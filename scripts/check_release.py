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
SCHEMA_VERSION=5
SPEECH_DISPOSITIONS={"offstage_history","unheard_or_nonverbal","not_speech_summary","author_requested_ellipsis","safety_ellipsis"}
CHAPTER_MIN_WORDS=3000
INTENTS={"develop","fact","compress","constraint"}
DEVELOPED_MODES={"scene","interiority","narration"}
PLAN_SCOPES={"chapter","scene","excerpt"}
SOURCE_ROLES={"event","fact","direction","excluded","verbatim","open"}
UNIT_MODES={"developed","interiority","compressed","transition","atmosphere"}
HISTORY_SCOPES={"standalone","available","partial","unavailable"}
REPETITION_VERDICTS={"distinct","intentional_echo","reworked"}

def inventory(data:bytes,min_words:int=0,plan_data:bytes|None=None)->dict:
    raw=data.decode('utf-8-sig');base=report(raw,min_words);paragraphs=[]
    for sec,group in enumerate(sections_from_markdown(raw),1):
        for p in group:paragraphs.append({'id':len(paragraphs)+1,'section':sec,'line':p.line,'text':p.content,'dialogue_candidate':is_dialogue_turn(p),'question_mark_candidate':'?' in p.content})
    candidates=[]
    for kind in SOFT+('motif_candidates',):
        for i,hit in enumerate(base[kind],1):
            prefix='motif' if kind=='motif_candidates' else kind
            candidates.append({**hit,'id':f'{prefix}:{i}','kind':prefix})
    plan=json.loads(plan_data.decode('utf-8-sig')) if plan_data is not None else None
    return {'schema_version':SCHEMA_VERSION,'sha256':hashlib.sha256(data).hexdigest(),'min_words':min_words,'paragraphs':paragraphs,'candidates':candidates,'form':base,
            'plan_sha256':hashlib.sha256(plan_data).hexdigest() if plan_data is not None else None,'plan':plan,
            'plan_errors':validate_plan(plan,min_words) if plan_data is not None else ['Thiếu hợp đồng ý định trước khi viết.'],
            'semantic_review_status':'not_assessed_by_script'}

def nonempty(x):return isinstance(x,str) and bool(x.strip())
def valid_range(a,b,n):return type(a) is int and type(b) is int and 1<=a<=b<=n
def norm(x):return ' '.join(unicodedata.normalize('NFC',x).split())

def valid_choice(value,choices):return isinstance(value,str) and value in choices

def valid_text_fields(obj,fields):
    return isinstance(obj,dict) and all(nonempty(obj.get(f)) for f in fields)

def validate_plan(plan,min_words):
    errors=[]
    if not isinstance(plan,dict):return ['Hợp đồng ý định phải là JSON object.']
    if plan.get('schema_version')!=SCHEMA_VERSION:errors.append('Hợp đồng ý định cần schema 5.')
    scope=plan.get('scope')
    if not valid_choice(scope,PLAN_SCOPES):errors.append('Thiếu phạm vi hợp đồng ý định.')
    elif scope=='chapter' and min_words<CHAPTER_MIN_WORDS:errors.append('Hợp đồng chương hoàn chỉnh yêu cầu ngưỡng ít nhất 3000 từ.')
    if not nonempty(plan.get('goal')):errors.append('Thiếu trọng tâm trải nghiệm của bản thảo.')
    items=plan.get('requirements')
    if not isinstance(items,list) or not items:return errors+['Thiếu yêu cầu nguồn trong hợp đồng ý định.']
    seen=set()
    for i,q in enumerate(items,1):
        if not valid_text_fields(q,('id','requirement','source','function')):
            errors.append(f'Hợp đồng {i}: thiếu ID, yêu cầu, căn cứ đề hoặc chức năng.');continue
        if q['id'] in seen:errors.append(f'Hợp đồng {i}: ID trùng.')
        seen.add(q['id'])
        if not valid_choice(q.get('intent'),INTENTS) or not valid_choice(q.get('source_role'),SOURCE_ROLES):
            errors.append(f'Hợp đồng {i}: thiếu phân loại ý định/chất liệu.')
        elif q['source_role']=='excluded' and q['intent']!='constraint':
            errors.append(f'Hợp đồng {i}: phương án bị loại chỉ là ràng buộc, không phải sự kiện.')
    return errors

def validate_scene(inv,u,a,b,label):
    errors=[]
    if not valid_range(a,b,len(inv['paragraphs'])):return errors
    dev=u.get('development')
    if not valid_text_fields(dev,('progression','compression_check')) or dev.get('status')!='pass' or not valid_choice(dev.get('mode'),UNIT_MODES):
        errors.append(f'{label}: thiếu hoặc chưa đạt căn cứ NR/ND.')
    elif not valid_witness(inv,dev.get('witness'),a,b):
        errors.append(f'{label}: chứng cứ NR/ND ngoài đơn vị.')
    elif norm(dev['progression'])==norm(dev['compression_check']):
        errors.append(f'{label}: diễn biến và phép thử nén không độc lập.')
    agency=u.get('agency')
    actors=agency.get('actors') if isinstance(agency,dict) else None
    if not isinstance(agency,dict) or agency.get('status')!='pass' or not isinstance(actors,list):
        errors.append(f'{label}: thiếu hoặc chưa đạt rà tự chủ nhân vật.')
    else:
        if not actors and not nonempty(agency.get('reason')):errors.append(f'{label}: thiếu lý do không có nhân vật trọng yếu.')
        names=set()
        for j,actor in enumerate(actors,1):
            if not valid_text_fields(actor,('character','purpose','knowledge','response','effect')):
                errors.append(f'{label}, nhân vật {j}: thiếu mục đích, tri thức, phản ứng hoặc hệ quả.');continue
            key=norm(actor['character']).casefold()
            if key in names:errors.append(f'{label}: nhân vật trùng.')
            names.add(key)
            if not valid_witness(inv,actor.get('witness'),a,b):errors.append(f'{label}, nhân vật {j}: thiếu chứng cứ trong đơn vị.')
    sig=u.get('signature')
    if not valid_text_fields(sig,('setup','interaction','development','payoff')):
        errors.append(f'{label}: thiếu dấu vân tay cấu trúc cảnh.')
    elif not valid_witness(inv,sig.get('witness'),a,b):
        errors.append(f'{label}: chứng cứ cấu trúc ngoài đơn vị.')
    return errors

def validate_repetition(inv,g,units,continuity):
    errors=[]
    r=g.get('repetition') if isinstance(g,dict) else None
    if not isinstance(r,dict) or r.get('status')!='pass' or not valid_choice(r.get('scope'),HISTORY_SCOPES) or not nonempty(r.get('evidence')):
        return ['Thiếu hoặc chưa đạt đối chiếu cấu trúc/lặp xuyên chương.']
    scope=r['scope']
    if isinstance(continuity,dict) and ((continuity.get('mode')=='standalone')!=(scope=='standalone')):
        errors.append('Phạm vi lịch sử lặp không nhất quán với continuity_review.')
    sources=r.get('sources')
    if not isinstance(sources,list):sources=[];errors.append('Thiếu danh mục nguồn chương đã đối chiếu.')
    source_ids=set()
    for i,t in enumerate(sources,1):
        if not valid_text_fields(t,('id','locator','pattern')):
            errors.append(f'Nguồn lặp {i}: thiếu ID, vị trí hoặc mô tả chức năng.');continue
        if t['id'] in source_ids:errors.append(f'Nguồn lặp {i}: ID trùng.')
        source_ids.add(t['id'])
    if scope in ('available','partial') and not source_ids:errors.append('Phạm vi lịch sử có nguồn nhưng không có mục đối chiếu.')
    if scope in ('standalone','unavailable') and source_ids:errors.append('Phạm vi lịch sử khai không có nguồn nhưng lại liệt kê nguồn.')
    comparisons=r.get('comparisons')
    if not isinstance(comparisons,list):return errors+['Thiếu bảng đối chiếu từng đơn vị.']
    seen=set()
    for i,c in enumerate(comparisons,1):
        if not isinstance(c,dict):errors.append(f'Đối chiếu {i}: sai kiểu.');continue
        k=c.get('unit');peers=c.get('against_units');hist=c.get('against_sources')
        if type(k) is not int or not 1<=k<=len(units) or k in seen:
            errors.append(f'Đối chiếu {i}: đơn vị thiếu/trùng hoặc không hợp lệ.');continue
        seen.add(k)
        if not valid_choice(c.get('verdict'),REPETITION_VERDICTS) or not nonempty(c.get('delta')):
            errors.append(f'Đối chiếu {i}: lặp chưa giải quyết hoặc thiếu khác biệt chức năng.')
        if not isinstance(peers,list) or any(type(j) is not int or not 1<=j<k for j in peers) or len(peers)!=len(set(peers)):
            errors.append(f'Đối chiếu {i}: tham chiếu đơn vị trước sai.')
        elif k>1 and not peers:errors.append(f'Đối chiếu {i}: cần so với đơn vị trước có liên quan nhất.')
        if not isinstance(hist,list) or any(not isinstance(j,str) or j not in source_ids for j in hist) or len(hist)!=len(set(hist)):
            errors.append(f'Đối chiếu {i}: nguồn chương ngoài danh mục hoặc trùng.')
        elif source_ids and not hist and not nonempty(c.get('history_reason')):
            errors.append(f'Đối chiếu {i}: thiếu so sánh lịch sử hoặc lý do không liên quan.')
        u=units[k-1]
        if not isinstance(u,dict) or not valid_range(u.get('start'),u.get('end'),len(inv['paragraphs'])) or not valid_witness(inv,c.get('witness'),u['start'],u['end']):
            errors.append(f'Đối chiếu {i}: chứng cứ không thuộc đơn vị cuối.')
    if seen!=set(range(1,len(units)+1)):errors.append('Bảng lặp chưa phủ mọi đơn vị.')
    return errors

def valid_witness(inv,w,a,b):
    # Evidence must point to an actual physical paragraph of this final draft.
    if not isinstance(w,dict):return False
    pid=w.get('paragraph');excerpt=w.get('excerpt')
    return (type(pid) is int and a<=pid<=b and nonempty(excerpt)
            and norm(excerpt) in norm(inv['paragraphs'][pid-1]['text']))

def validate(inv,review):
    errors=[]
    if not isinstance(review,dict):review={};errors.append('Sổ rà phải là JSON object.')
    if review.get('schema_version')!=SCHEMA_VERSION:errors.append('Sai phiên bản schema sổ rà; cần schema 5.')
    errors.extend(inv.get('plan_errors',['Thiếu hợp đồng ý định.']))
    if not nonempty(inv.get('plan_sha256')) or review.get('plan_sha256')!=inv.get('plan_sha256'):
        errors.append('Hash hợp đồng ý định không khớp hoặc chưa cung cấp.')
    planned={}
    plan_items=inv.get('plan',{}).get('requirements') if isinstance(inv.get('plan'),dict) else None
    if isinstance(plan_items,list):
        planned={q['id']:q for q in plan_items if isinstance(q,dict) and nonempty(q.get('id'))}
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
        errors.extend(validate_scene(inv,u,a,b,f'Đơn vị {i}'))
    if expected!=n+1:errors.append(f'Chưa bao phủ toàn bộ {n} đoạn; vị trí kế tiếp {expected}.')
    g=review.get('global_review')
    if not isinstance(g,dict) or g.get('status')!='pass' or not nonempty(g.get('evidence')):errors.append('Thiếu hoặc chưa đạt rà chéo toàn chương.')
    # Continuity ledger: coverage of actual physical dialogue turns, not semantic proof.
    cr=review.get('continuity_review')
    pairs=cr.get('pairs') if isinstance(cr,dict) else None
    if not isinstance(cr,dict) or cr.get('status')!='pass' or cr.get('mode') not in ('continuation','standalone') or not nonempty(cr.get('evidence')):
        errors.append('Thiếu hoặc chưa đạt đối chiếu nhất quán giọng và nguồn.')
    if not isinstance(pairs,list):pairs=[];errors.append('Thiếu danh sách cặp người nói–người nghe.')
    required={p['id'] for p in inv['paragraphs'] if p['dialogue_candidate']}
    covered=set()
    for k,pair in enumerate(pairs,1):
        if not isinstance(pair,dict):errors.append(f'Giọng {k}: sai kiểu.');continue
        if any(not nonempty(pair.get(f)) for f in ('speaker','addressee','register')) or pair.get('basis') not in ('established','new'):
            errors.append(f'Giọng {k}: thiếu cặp thoại, ngữ vực hoặc căn cứ.')
        source=pair.get('source')
        if not isinstance(source,dict) or not nonempty(source.get('locator')) or not nonempty(source.get('excerpt')):
            errors.append(f'Giọng {k}: thiếu vị trí và trích dẫn nguồn đã đối chiếu.')
        turns=pair.get('turns')
        if not isinstance(turns,list) or not turns or any(type(t) is not int or t not in required for t in turns):
            errors.append(f'Giọng {k}: lượt thoại không tồn tại hoặc chưa khai.');continue
        if turns!=sorted(set(turns)) or covered.intersection(turns):
            errors.append(f'Giọng {k}: lượt thoại trùng hoặc sai thứ tự.')
        covered.update(turns)
        witness=pair.get('witness')
        if not isinstance(witness,dict) or witness.get('paragraph') not in turns or not valid_witness(inv,witness,1,n):
            errors.append(f'Giọng {k}: chứng cứ không nằm trong lượt thoại thuộc cặp.')
        voice=pair.get('voice')
        if not valid_text_fields(voice,('habit','response_logic','swap_test')):
            errors.append(f'Giọng {k}: thiếu căn cứ cá tính, phản ứng hoặc phép thử hoán đổi.')
    if required!=covered:errors.append(f'Chưa phân loại đủ lượt thoại: {sorted(required-covered)}.')
    errors.extend(validate_repetition(inv,g,units,cr))
    nr=review.get('narrative_review');reqs=nr.get('requirements') if isinstance(nr,dict) else None
    if not isinstance(nr,dict) or nr.get('status')!='pass' or not nonempty(nr.get('evidence')):errors.append('Thiếu hoặc chưa đạt rà chiều sâu NR/ND/AT toàn văn.')
    if not isinstance(reqs,list) or not reqs:errors.append('Thiếu đối chiếu yêu cầu trọng yếu.');reqs=[]
    seen_req=set()
    for i,q in enumerate(reqs,1):
        if not isinstance(q,dict):errors.append(f'Yêu cầu {i}: sai kiểu.');continue
        qid=q.get('id');mode=q.get('mode');a,b=q.get('start'),q.get('end')
        if not nonempty(qid) or qid in seen_req:errors.append(f'Yêu cầu {i}: ID thiếu/trùng.')
        else:seen_req.add(qid)
        if nonempty(qid):
            original=planned.get(qid)
            if original is None or q.get('requirement')!=original.get('requirement') or q.get('intent')!=original.get('intent'):
                errors.append(f'Yêu cầu {i}: không khớp hợp đồng ý định đã cung cấp.')
        if not nonempty(q.get('requirement')) or q.get('status')!='pass' or not nonempty(q.get('evidence')):errors.append(f'Yêu cầu {i}: thiếu căn cứ hoặc chưa đạt.')
        if not isinstance(mode,str) or mode not in MODES:errors.append(f'Yêu cầu {i}: mode không hợp lệ.')
        if not valid_range(a,b,n):errors.append(f'Yêu cầu {i}: phạm vi bản thảo không hợp lệ.');continue
        intent=q.get('intent')
        if not isinstance(intent,str) or intent not in INTENTS:
            errors.append(f'Yêu cầu {i}: thiếu phân loại chất liệu AT.')
        elif (intent=='constraint') != (mode=='constraint'):
            errors.append(f'Yêu cầu {i}: phạm vi constraint không nhất quán.')
        elif intent=='develop':
            process=q.get('process')
            if not valid_text_fields(process,('entry','unfolding','effect','compression_check')):
                errors.append(f'Yêu cầu {i}: thiếu tiến trình trải nghiệm và phép thử nén.')
            elif len({norm(process[k]) for k in ('entry','unfolding','effect')})<3:
                errors.append(f'Yêu cầu {i}: các điểm tiến trình không phân biệt.')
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
                if not any(isinstance(u,dict) and valid_range(u.get('start'),u.get('end'),n)
                           and isinstance(u.get('development'),dict)
                           and u['development'].get('mode') in ('developed','interiority')
                           and any(u['start']<=pid<=u['end'] for pid in ids) for u in units):
                    errors.append(f'Yêu cầu {i}: không có chứng cứ thuộc đơn vị triển khai thực.')
        if mode in ('summary','ellipsis','background','narration','constraint') and not nonempty(q.get('reason')):errors.append(f'Yêu cầu {i}: thiếu lý do chọn cách kể/ràng buộc.')
        # A constraint can be satisfied by absence; an excerpt cannot prove absence.
        if mode!='constraint' or q.get('excerpt') is not None:
            excerpt=q.get('excerpt')
            source=norm(' '.join(p['text'] for p in inv['paragraphs'][a-1:b]))
            if not nonempty(excerpt) or norm(excerpt) not in source:errors.append(f'Yêu cầu {i}: trích dẫn không có trong phạm vi bản cuối.')
    if seen_req!=set(planned):errors.append('Đối chiếu yêu cầu chưa phủ đúng toàn bộ ID hợp đồng ý định.')
    resolutions=review.get('resolutions')
    if not isinstance(resolutions,list):resolutions=[];errors.append('Thiếu danh sách xử lý cảnh báo.')
    candidate_kinds={c['id']:c['kind'] for c in inv['candidates']}
    valid=set(candidate_kinds);seen=set()
    for r in resolutions:
        if not isinstance(r,dict) or not isinstance(r.get('id'),str):errors.append('Mục xử lý cảnh báo sai kiểu.');continue
        cid=r['id']
        if cid not in valid or cid in seen:errors.append(f'Cảnh báo không tồn tại hoặc bị ghi trùng: {cid}.')
        seen.add(cid)
        if r.get('status')!='retained' or not nonempty(r.get('reason')):errors.append(f'Cảnh báo chưa giải quyết: {cid}.')
        if candidate_kinds.get(cid)=='indirect_speech_candidates' and r.get('status')=='retained':
            disposition=r.get('speech_disposition')
            if not isinstance(disposition,str) or disposition not in SPEECH_DISPOSITIONS:errors.append(f'Lời gián tiếp phải có phân loại giữ hợp lệ, không lược thoại trong cảnh: {cid}.')
    for cid in sorted(valid-seen):errors.append(f'Chưa rà cảnh báo: {cid}.')
    return {'passed':not errors,'schema_version':SCHEMA_VERSION,'sha256':inv['sha256'],'plan_sha256':inv.get('plan_sha256'),'form_passed':inv['form']['passed'],'paragraph_count':n,'unit_count':len(units),'candidate_count':len(valid),'requirement_count':len(reqs),'continuity_turn_count':len(covered),'continuity_pair_count':len(pairs),'errors':errors,'semantic_review_status':'declared_by_reviewer_not_verified','note':'Kiểm hình thức, hash bản thảo/hợp đồng, độ bao phủ yêu cầu, chứng cứ NR/ND/AT, nhân vật và bảng đối chiếu lặp. Không xác minh hợp đồng có lập trước/đủ ý tác giả hay nhận định văn học đúng.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manuscript',type=Path);p.add_argument('--min-words',type=int,default=0);p.add_argument('--plan',type=Path,help='Hợp đồng ý định schema 5; cần để nghiệm thu review.');g=p.add_mutually_exclusive_group(required=True);g.add_argument('--inventory',action='store_true');g.add_argument('--review',type=Path);a=p.parse_args()
    if a.min_words<0:p.error('--min-words phải không âm')
    if 0<a.min_words<CHAPTER_MIN_WORDS:p.error(f'Chương hoàn chỉnh phải đặt --min-words ít nhất {CHAPTER_MIN_WORDS}; chỉ bỏ cờ cho cảnh/đoạn ngắn.')
    try:
        inv=inventory(a.manuscript.read_bytes(),a.min_words,a.plan.read_bytes() if a.plan else None)
        if a.inventory:print(json.dumps(inv,ensure_ascii=False,indent=2));return 0
        result=validate(inv,json.loads(a.review.read_text(encoding='utf-8-sig')));print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result['passed'] else 2
    except (OSError,UnicodeError,json.JSONDecodeError) as e:print(json.dumps({'passed':False,'error':str(e)},ensure_ascii=False));return 3
if __name__=='__main__':raise SystemExit(main())
