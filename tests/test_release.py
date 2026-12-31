"""Synthetic ledger regression tests only; no claim of semantic review."""
import sys,unittest,subprocess,tempfile,json,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_release import inventory,validate,CHECKS,SCHEMA_VERSION
RAW='Trời tối. Gió thổi.\n\n“Chị về chưa?”\n\n“Chị về rồi.”\n\n---\n\nCửa đã đóng. Đèn vẫn sáng.\n\n“Mai gặp nhé.”'.encode()
def plan_for(min_words=0,intent='develop'):
    return {'schema_version':SCHEMA_VERSION,'scope':'chapter' if min_words else 'scene',
            'goal':'Mục tiêu thử nghiệm.',
            'requirements':[{'id':'R1','requirement':'Yêu cầu giả lập','intent':intent,
                             'source':'Đề thử','source_role':'direction','function':'Căn cứ thử.'}]}
def plan_bytes(plan):return json.dumps(plan,ensure_ascii=False).encode()
def witness(inv,pid):return {'paragraph':pid,'excerpt':inv['paragraphs'][pid-1]['text']} if inv['paragraphs'] else {}
def make_unit(i,a,b):
    w=lambda: witness(i,a)
    return {'start':a,'end':b,'checks':{k:'pass' for k in CHECKS},'evidence':'Dữ liệu giả lập test cấu trúc.',
            'at':{'status':'pass','reader_effect':'Chức năng A.','challenge':'Phản chứng B.','witness':w()},
            'development':{'status':'pass','mode':'developed','progression':'Quá trình A → B.',
                           'compression_check':'Kiểm xem có bỏ mất bước trọng yếu không.','witness':w()},
            'agency':{'status':'pass','actors':[{'character':'A','purpose':'Mục đích A','knowledge':'Biết B',
                                               'response':'Phản ứng C','effect':'Hệ quả D','witness':w()}]},
            'signature':{'setup':'Tình thế A','interaction':'Trao đổi B','development':'Diễn tiến C','payoff':'Hiệu ứng D','witness':w()}}
def compare_unit(i,k,u):
    return {'unit':k,'against_units':[k-1] if k>1 else [],'against_sources':[],
            'verdict':'distinct','delta':'Căn cứ giả lập khác chức năng.','witness':witness(i,u['start'])}
def fixture(raw=RAW,min_words=0,intent='develop'):
    i=inventory(raw,min_words,plan_bytes(plan_for(min_words,intent)));n=len(i['paragraphs']);w=lambda pid:witness(i,pid)
    unit=make_unit(i,1,n)
    turn_ids=[p['id'] for p in i['paragraphs'] if p['dialogue_candidate']]
    q={'id':'R1','requirement':'Yêu cầu giả lập','start':1,'end':n,'mode':'scene','intent':intent,'status':'pass',
       'excerpt':i['paragraphs'][0]['text'] if n else '', 'evidence':'Giả lập.',
       'witnesses':[w(1),w(n)] if n>1 else [w(1)],
       'process':{'entry':'Mở A','unfolding':'Diễn B','effect':'Nhận C','compression_check':'Kiểm B không bị nén.'}}
    r={'schema_version':SCHEMA_VERSION,'sha256':i['sha256'],'plan_sha256':i['plan_sha256'],'min_words':min_words,
       'units':[unit],'continuity_review':{'status':'pass','mode':'standalone','evidence':'Dữ liệu mô phỏng.',
       'pairs':[{'speaker':'A','addressee':'B','register':'chị–em','basis':'new','source':{'locator':'Đề thử','excerpt':'Hai người nói chuyện'},
                 'turns':turn_ids,'witness':w(turn_ids[0]),'voice':{'habit':'Giọng A','response_logic':'Đáp B','swap_test':'So C'}}] if turn_ids else []},
       'global_review':{'status':'pass','evidence':'Giả lập.','repetition':{'status':'pass','scope':'standalone','sources':[],
                       'evidence':'Giả lập đối chiếu.','comparisons':[compare_unit(i,1,unit)]}},
       'narrative_review':{'status':'pass','evidence':'Giả lập.','requirements':[q]},
       'resolutions':[{'id':c['id'],'status':'retained','reason':'Giả lập.',**({'speech_disposition':'not_speech_summary'} if c['kind']=='indirect_speech_candidates' else {})} for c in i['candidates']]}
    return i,r

class GateTests(unittest.TestCase):
    def setUp(self):self.i,self.r=fixture()
    def check_fail(self):self.assertFalse(validate(self.i,self.r)['passed'])
    def test_complete(self):self.assertTrue(validate(self.i,self.r)['passed'])
    def test_multiple_units(self):self.r['units']=[make_unit(self.i,1,3),make_unit(self.i,4,len(self.i['paragraphs']))];self.r['global_review']['repetition']['comparisons']=[compare_unit(self.i,k,u) for k,u in enumerate(self.r['units'],1)];self.assertTrue(validate(self.i,self.r)['passed'])
    def test_missing_tail(self):self.r['units'][0]['end']-=1;self.check_fail()
    def test_missing_head(self):self.r['units'][0]['start']=2;self.check_fail()
    def test_overlap(self):self.r['units']=[dict(self.r['units'][0],end=3),dict(self.r['units'][0],start=3)];self.check_fail()
    def test_gap(self):self.r['units']=[dict(self.r['units'][0],end=2),dict(self.r['units'][0],start=4)];self.check_fail()
    def test_hash(self):self.i=inventory(RAW+b' ');self.check_fail()
    def test_fail_voice(self):self.r['units'][0]['checks']['voice']='fail';self.check_fail()
    def test_missing_check(self):del self.r['units'][0]['checks']['language'];self.check_fail()
    def test_empty_evidence(self):self.r['units'][0]['evidence']=' ';self.check_fail()
    def test_global_missing(self):del self.r['global_review'];self.check_fail()
    def test_bad_type(self):self.r['units'][0]['start']=True;self.check_fail()
    def test_blank_lines_hard(self):self.i,self.r=fixture('“Đi đâu?”\n“Ra chợ.”'.encode());self.check_fail()
    def test_ratio_hard(self):self.i,self.r=fixture('Trời tối.'.encode());self.check_fail()
    def test_words_hard(self):self.i,self.r=fixture(RAW,3000);self.check_fail()
    def test_empty(self):self.i,self.r=fixture(b'');self.check_fail()
    def test_candidate_complete(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.assertTrue(self.i['candidates']);self.assertTrue(validate(self.i,self.r)['passed'])
    def test_candidate_missing(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.r['resolutions']=[];self.check_fail()
    def test_candidate_unresolved(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.r['resolutions'][0]['status']='unresolved';self.check_fail()
    def test_candidate_duplicate(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.r['resolutions']*=2;self.check_fail()
    def test_candidate_unknown(self):self.r['resolutions'].append({'id':'x','status':'retained','reason':'giả'});self.check_fail()
    def test_indirect_disposition_required(self):
        self.i,self.r=fixture('Hôm qua cô nói rằng trời mưa. Anh vẫn nhớ hôm ấy.'.encode())
        q=next(q for q in self.r['resolutions'] if q['id'].startswith('indirect_speech_candidates:'))
        q.pop('speech_disposition');self.check_fail()
    def test_indirect_in_scene_summary_cannot_be_retained(self):
        self.i,self.r=fixture('Cô dặn người hầu thu dọn bàn. Anh đứng đợi.'.encode())
        q=next(q for q in self.r['resolutions'] if q['id'].startswith('indirect_speech_candidates:'))
        q['speech_disposition']='in_scene_summary';self.check_fail()
    def test_indirect_offstage_classification_accepted(self):
        self.i,self.r=fixture('Hôm qua cô nói rằng trời mưa. Anh vẫn nhớ hôm ấy.'.encode())
        q=next(q for q in self.r['resolutions'] if q['id'].startswith('indirect_speech_candidates:'))
        q.update(speech_disposition='offstage_history',reason='Hôm qua, ngoài cảnh hiện tại.')
        self.assertTrue(validate(self.i,self.r)['passed'])
    def test_indirect_disposition_bad_type(self):
        self.i,self.r=fixture('Cô giải thích cặn kẽ. Anh đứng đợi.'.encode())
        q=next(q for q in self.r['resolutions'] if q['id'].startswith('indirect_speech_candidates:'))
        q['speech_disposition']=['offstage_history'];self.check_fail()
    def test_directness_fail_even_without_candidate(self):
        self.r['units'][0]['checks']['directness']='fail';self.check_fail()
    def test_does_not_claim_semantics(self):self.assertEqual(validate(self.i,self.r)['semantic_review_status'],'declared_by_reviewer_not_verified')
    # Schema 3: retained NR/ND evidence and AT witnesses
    def test_schema_old(self):self.r['schema_version']=2;self.check_fail()
    def test_threshold_mismatch(self):self.r['min_words']=3000;self.check_fail()
    def test_depth_missing(self):del self.r['narrative_review'];self.check_fail()
    def test_depth_fail(self):self.r['narrative_review']['status']='fail';self.check_fail()
    def test_depth_no_requirements(self):self.r['narrative_review']['requirements']=[];self.check_fail()
    def test_depth_excerpt_invented(self):self.r['narrative_review']['requirements'][0]['excerpt']='Không có trong bản cuối';self.check_fail()
    def test_depth_excerpt_wrong_range(self):self.r['narrative_review']['requirements'][0]['start']=2;self.check_fail()
    def test_depth_mode_invalid(self):self.r['narrative_review']['requirements'][0]['mode']='magic';self.check_fail()
    def test_depth_summary_reason(self):self.r['narrative_review']['requirements'][0]['mode']='summary';self.r['narrative_review']['requirements'][0]['intent']='compress';self.check_fail()
    def test_depth_summary_valid(self):
        self.i,self.r=fixture(intent='compress');self.r['narrative_review']['requirements'][0].update(mode='summary',reason='Giả lập nén thời gian.');self.assertTrue(validate(self.i,self.r)['passed'])
    def test_depth_constraint_absence(self):
        self.i,self.r=fixture(intent='constraint');self.r['narrative_review']['requirements'][0].update(mode='constraint',reason='Giả lập kiểm ràng buộc.');del self.r['narrative_review']['requirements'][0]['excerpt'];self.assertTrue(validate(self.i,self.r)['passed'])
    def test_depth_duplicate_id(self):self.r['narrative_review']['requirements']*=2;self.check_fail()
    def test_depth_unresolved_candidate(self):
        self.i,self.r=fixture('Họ bàn bạc rất lâu. Sau một hồi, cả hai thống nhất.'.encode());self.assertTrue(any(c['kind']=='depth_candidates' for c in self.i['candidates']));self.r['resolutions']=[];self.check_fail()
    def test_at_unit_missing(self):
        del self.r['units'][0]['at'];self.check_fail()
    def test_at_unit_fail(self):
        self.r['units'][0]['at']['status']='fail';self.check_fail()
    def test_at_challenge_missing(self):
        del self.r['units'][0]['at']['challenge'];self.check_fail()
    def test_at_challenge_not_repeat(self):
        self.r['units'][0]['at']['challenge']=self.r['units'][0]['at']['reader_effect'];self.check_fail()
    def test_at_unit_witness_invented(self):
        self.r['units'][0]['at']['witness']['excerpt']='Câu không hề xuất hiện.';self.check_fail()
    def test_at_unit_witness_wrong_paragraph(self):
        self.r['units'][0]['at']['witness']['paragraph']=2;self.check_fail()
    def test_at_intent_missing(self):
        del self.r['narrative_review']['requirements'][0]['intent'];self.check_fail()
    def test_at_develop_not_summary(self):
        q=self.r['narrative_review']['requirements'][0];q.update(mode='summary',reason='Giả lập');self.check_fail()
    def test_at_develop_witness_missing(self):
        del self.r['narrative_review']['requirements'][0]['witnesses'];self.check_fail()
    def test_at_develop_only_one_witness(self):
        self.r['narrative_review']['requirements'][0]['witnesses'].pop();self.check_fail()
    def test_at_develop_repeated_witness(self):
        w=self.r['narrative_review']['requirements'][0]['witnesses'];w[1]=w[0];self.check_fail()
    def test_at_develop_out_of_order(self):
        self.r['narrative_review']['requirements'][0]['witnesses'].reverse();self.check_fail()
    def test_at_develop_imaginary_excerpt(self):
        self.r['narrative_review']['requirements'][0]['witnesses'][1]['excerpt']='Không có';self.check_fail()
    def test_at_single_paragraph_allowed(self):
        i,r=fixture('Cửa đã mở. Mưa tạt vào, Lan lập tức kéo rèm.'.encode());self.assertTrue(validate(i,r)['passed'])
    def test_at_developed_narration_allowed(self):
        self.r['narrative_review']['requirements'][0].update(mode='narration',reason='Giả lập diễn biến qua lời kể.');self.assertTrue(validate(self.i,self.r)['passed'])
    def test_at_constraint_intent_mismatch(self):
        self.r['narrative_review']['requirements'][0]['intent']='constraint';self.check_fail()
    def test_schema_3_rejected(self):self.r['schema_version']=3;self.check_fail()
    def test_cli_rejects_lower_chapter_floor(self):
        with tempfile.TemporaryDirectory() as tmp:
            manuscript=Path(tmp)/'draft.md';manuscript.write_bytes(RAW)
            result=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'scripts'/'check_release.py'),str(manuscript),'--min-words','2000','--inventory'],capture_output=True)
            self.assertEqual(result.returncode,2);self.assertIn(b'3000',result.stderr)
    def test_continuity_missing(self):del self.r['continuity_review'];self.check_fail()
    def test_continuity_fail(self):self.r['continuity_review']['status']='fail';self.check_fail()
    def test_continuity_invalid_mode(self):self.r['continuity_review']['mode']='unknown';self.check_fail()
    def test_continuity_no_source(self):del self.r['continuity_review']['pairs'][0]['source'];self.check_fail()
    def test_continuity_no_register(self):self.r['continuity_review']['pairs'][0]['register']='';self.check_fail()
    def test_schema_3_rejected(self):self.r['schema_version']=3;self.check_fail()
    def test_cli_rejects_lower_chapter_floor(self):
        with tempfile.TemporaryDirectory() as tmp:
            manuscript=Path(tmp)/'draft.md';manuscript.write_bytes(RAW)
            result=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'scripts'/'check_release.py'),str(manuscript),'--min-words','2000','--inventory'],capture_output=True)
            self.assertEqual(result.returncode,2);self.assertIn(b'3000',result.stderr)
    def test_continuity_missing_turn(self):self.r['continuity_review']['pairs'][0]['turns'].pop();self.check_fail()
    def test_continuity_duplicate_turn(self):self.r['continuity_review']['pairs'][0]['turns']*=2;self.check_fail()
    def test_continuity_duplicate_pair(self):self.r['continuity_review']['pairs']*=2;self.check_fail()
    def test_continuity_invented_quote(self):self.r['continuity_review']['pairs'][0]['witness']['excerpt']='Không có trong bản cuối';self.check_fail()
    def test_continuity_no_dialogue(self):
        i,r=fixture('Mưa tới. Lan đóng cửa.'.encode());self.assertTrue(validate(i,r)['passed'])
    # Schema 5: explicit pre-draft intent contract, unit-level quality and comparative redundancy.
    def test_schema4_rejected(self):self.r['schema_version']=4;self.check_fail()
    def test_plan_missing(self):self.i=inventory(RAW);self.check_fail()
    def test_plan_hash(self):self.r['plan_sha256']='obsolete';self.check_fail()
    def test_plan_bad_scope(self):
        p=plan_for();p['scope']='chapter';self.assertTrue(inventory(RAW,0,plan_bytes(p))['plan_errors'])
    def test_plan_excluded_cannot_develop(self):
        p=plan_for();p['requirements'][0]['source_role']='excluded';self.assertTrue(inventory(RAW,0,plan_bytes(p))['plan_errors'])
    def test_plan_duplicates(self):
        p=plan_for();p['requirements']*=2;self.assertTrue(inventory(RAW,0,plan_bytes(p))['plan_errors'])
    def test_plan_missing_requirement(self):
        p=plan_for();p['requirements'].append(dict(p['requirements'][0],id='R2'));self.i=inventory(RAW,0,plan_bytes(p));self.r['plan_sha256']=self.i['plan_sha256'];self.check_fail()
    def test_plan_reclassified_at_end(self):
        self.r['narrative_review']['requirements'][0].update(intent='compress',mode='summary',reason='Đổi sau viết');self.check_fail()
    def test_plan_reworded_at_end(self):
        self.r['narrative_review']['requirements'][0]['requirement']='Giảm yêu cầu';self.check_fail()
    def test_process_missing(self):del self.r['narrative_review']['requirements'][0]['process'];self.check_fail()
    def test_process_same(self):
        p=self.r['narrative_review']['requirements'][0]['process'];p['effect']=p['entry'];self.check_fail()
    def test_development_missing(self):del self.r['units'][0]['development'];self.check_fail()
    def test_development_fail(self):self.r['units'][0]['development']['status']='fail';self.check_fail()
    def test_development_only_compressed(self):self.r['units'][0]['development']['mode']='compressed';self.check_fail()
    def test_development_witness_invalid(self):self.r['units'][0]['development']['witness']['excerpt']='Bịa';self.check_fail()
    def test_development_interiority(self):
        self.r['units'][0]['development']['mode']='interiority';self.r['narrative_review']['requirements'][0]['mode']='interiority';self.assertTrue(validate(self.i,self.r)['passed'])
    def test_agency_missing(self):del self.r['units'][0]['agency'];self.check_fail()
    def test_agency_fail(self):self.r['units'][0]['agency']['status']='fail';self.check_fail()
    def test_agency_empty_without_reason(self):self.r['units'][0]['agency']['actors']=[];self.check_fail()
    def test_agency_non_character_scene_allowed(self):
        self.i,self.r=fixture('Mưa dần ngập bờ. Những chiếc lá trôi về hạ lưu.'.encode())
        self.r['units'][0]['agency']={'status':'pass','actors':[],'reason':'Đoạn quan sát không có nhân vật.'};self.assertTrue(validate(self.i,self.r)['passed'])
    def test_agency_duplicate(self):self.r['units'][0]['agency']['actors']*=2;self.check_fail()
    def test_agency_not_evidence(self):self.r['units'][0]['agency']['actors'][0]['witness']['excerpt']='Bịa';self.check_fail()
    def test_voice_profile_missing(self):del self.r['continuity_review']['pairs'][0]['voice'];self.check_fail()
    def test_voice_swap_empty(self):self.r['continuity_review']['pairs'][0]['voice']['swap_test']='';self.check_fail()
    def test_signature_missing(self):del self.r['units'][0]['signature'];self.check_fail()
    def test_repetition_missing(self):del self.r['global_review']['repetition'];self.check_fail()
    def test_repetition_coverage(self):self.r['global_review']['repetition']['comparisons']=[];self.check_fail()
    def test_repetition_unresolved(self):self.r['global_review']['repetition']['comparisons'][0]['verdict']='unresolved';self.check_fail()
    def test_repetition_future_reference(self):self.r['global_review']['repetition']['comparisons'][0]['against_units']=[2];self.check_fail()
    def test_repetition_scope_mismatch(self):self.r['global_review']['repetition']['scope']='unavailable';self.check_fail()
    def test_repetition_history_missing(self):
        self.r['continuity_review']['mode']='continuation';self.r['global_review']['repetition']['scope']='available';self.check_fail()
    def test_repetition_history_unavailable_honest(self):
        self.r['continuity_review']['mode']='continuation';self.r['global_review']['repetition']['scope']='unavailable';self.assertTrue(validate(self.i,self.r)['passed'])
    def test_repetition_intentional_echo(self):
        self.r['continuity_review']['mode']='continuation'
        x=self.r['global_review']['repetition'];x.update(scope='available',sources=[{'id':'H1','locator':'Chương cũ thực có','pattern':'Tình thế A'}])
        x['comparisons'][0].update(against_sources=['H1'],verdict='intentional_echo',delta='Tái diễn có tích lũy khác.')
        self.assertTrue(validate(self.i,self.r)['passed'])
    def test_repetition_history_no_compare(self):
        self.r['continuity_review']['mode']='continuation'
        self.r['global_review']['repetition'].update(scope='available',sources=[{'id':'H1','locator':'Chương trước','pattern':'Mạch A'}])
        self.check_fail()
    def test_repetition_history_unrelated_reason_valid(self):
        self.r['continuity_review']['mode']='continuation'
        x=self.r['global_review']['repetition'];x.update(scope='partial',sources=[{'id':'H1','locator':'Chương trước','pattern':'Mạch A'}])
        x['comparisons'][0]['history_reason']='Nguồn chỉ chứa cảnh độc lập không liên quan.';self.assertTrue(validate(self.i,self.r)['passed'])
    def test_repetition_second_unit_needs_peer(self):
        self.r['units']=[make_unit(self.i,1,3),make_unit(self.i,4,len(self.i['paragraphs']))]
        r=self.r['global_review']['repetition'];r['comparisons']=[compare_unit(self.i,k,u) for k,u in enumerate(self.r['units'],1)]
        r['comparisons'][1]['against_units']=[];self.check_fail()
    def test_cli_plan_and_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);(t/'d.md').write_bytes(RAW);(t/'p.json').write_bytes(plan_bytes(plan_for()));(t/'r.json').write_text(json.dumps(self.r),encoding='utf-8')
            args=[sys.executable,str(Path(__file__).resolve().parents[1]/'scripts'/'check_release.py'),str(t/'d.md'),'--plan',str(t/'p.json')]
            inv=subprocess.run(args+['--inventory'],capture_output=True,check=True)
            self.assertEqual(json.loads(inv.stdout)['plan_sha256'],self.i['plan_sha256'])
            final=subprocess.run(args+['--review',str(t/'r.json')],capture_output=True)
            self.assertEqual(final.returncode,0,final.stdout.decode())
if __name__=='__main__':unittest.main()
