"""Synthetic ledger regression tests only; no claim of semantic review."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_release import inventory,validate,CHECKS,SCHEMA_VERSION
RAW='Trời tối. Gió thổi.\n\n“Chị về chưa?”\n\n“Chị về rồi.”\n\n---\n\nCửa đã đóng. Đèn vẫn sáng.\n\n“Mai gặp nhé.”'.encode()
def fixture(raw=RAW,min_words=0):
    i=inventory(raw,min_words);n=len(i['paragraphs']);excerpt=i['paragraphs'][0]['text'] if n else ''
    witness=lambda pid: {'paragraph':pid,'excerpt':i['paragraphs'][pid-1]['text']} if n else {}
    r={'schema_version':SCHEMA_VERSION,'sha256':i['sha256'],'min_words':min_words,'units':[{'start':1,'end':n,'checks':{k:'pass' for k in CHECKS},'evidence':'Dữ liệu giả lập test cấu trúc.','at':{'status':'pass','reader_effect':'Căn cứ mô phỏng chức năng.','challenge':'Căn cứ mô phỏng phản chứng.','witness':witness(1)}}],'global_review':{'status':'pass','evidence':'Giả lập.'},'narrative_review':{'status':'pass','evidence':'Giả lập.','requirements':[{'id':'R1','requirement':'Yêu cầu giả lập','start':1,'end':n,'mode':'scene','intent':'develop','status':'pass','excerpt':excerpt,'evidence':'Giả lập.','witnesses':[witness(1),witness(n)] if n>1 else [witness(1)]}]},'resolutions':[{'id':c['id'],'status':'retained','reason':'Giả lập.'} for c in i['candidates']]};return i,r
class GateTests(unittest.TestCase):
    def setUp(self):self.i,self.r=fixture()
    def check_fail(self):self.assertFalse(validate(self.i,self.r)['passed'])
    def test_complete(self):self.assertTrue(validate(self.i,self.r)['passed'])
    def test_multiple_units(self):self.r['units']=[dict(self.r['units'][0],end=3),dict(self.r['units'][0],start=4,at=dict(self.r['units'][0]['at'],witness={'paragraph':4,'excerpt':self.i['paragraphs'][3]['text']}))];self.assertTrue(validate(self.i,self.r)['passed'])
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
    def test_words_hard(self):self.i,self.r=fixture(RAW,2000);self.check_fail()
    def test_empty(self):self.i,self.r=fixture(b'');self.check_fail()
    def test_candidate_complete(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.assertTrue(self.i['candidates']);self.assertTrue(validate(self.i,self.r)['passed'])
    def test_candidate_missing(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.r['resolutions']=[];self.check_fail()
    def test_candidate_unresolved(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.r['resolutions'][0]['status']='unresolved';self.check_fail()
    def test_candidate_duplicate(self):self.i,self.r=fixture('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”'.encode());self.r['resolutions']*=2;self.check_fail()
    def test_candidate_unknown(self):self.r['resolutions'].append({'id':'x','status':'retained','reason':'giả'});self.check_fail()
    def test_does_not_claim_semantics(self):self.assertEqual(validate(self.i,self.r)['semantic_review_status'],'declared_by_reviewer_not_verified')
    # Schema 3: retained NR/ND evidence and AT witnesses
    def test_schema_old(self):self.r['schema_version']=2;self.check_fail()
    def test_threshold_mismatch(self):self.r['min_words']=2000;self.check_fail()
    def test_depth_missing(self):del self.r['narrative_review'];self.check_fail()
    def test_depth_fail(self):self.r['narrative_review']['status']='fail';self.check_fail()
    def test_depth_no_requirements(self):self.r['narrative_review']['requirements']=[];self.check_fail()
    def test_depth_excerpt_invented(self):self.r['narrative_review']['requirements'][0]['excerpt']='Không có trong bản cuối';self.check_fail()
    def test_depth_excerpt_wrong_range(self):self.r['narrative_review']['requirements'][0]['start']=2;self.check_fail()
    def test_depth_mode_invalid(self):self.r['narrative_review']['requirements'][0]['mode']='magic';self.check_fail()
    def test_depth_summary_reason(self):self.r['narrative_review']['requirements'][0]['mode']='summary';self.r['narrative_review']['requirements'][0]['intent']='compress';self.check_fail()
    def test_depth_summary_valid(self):
        self.r['narrative_review']['requirements'][0].update(mode='summary',intent='compress',reason='Giả lập nén thời gian.');self.assertTrue(validate(self.i,self.r)['passed'])
    def test_depth_constraint_absence(self):
        self.r['narrative_review']['requirements'][0].update(mode='constraint',intent='constraint',reason='Giả lập kiểm ràng buộc.');del self.r['narrative_review']['requirements'][0]['excerpt'];self.assertTrue(validate(self.i,self.r)['passed'])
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
if __name__=='__main__':unittest.main()
