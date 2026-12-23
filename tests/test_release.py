"""Synthetic ledger regression tests only; no claim of semantic review."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_release import inventory,validate,CHECKS
RAW='Trời tối. Gió thổi.\n\n“Chị về chưa?”\n\n“Chị về rồi.”\n\n---\n\nCửa đã đóng. Đèn vẫn sáng.\n\n“Mai gặp nhé.”'.encode()
def fixture(raw=RAW,min_words=0):
    i=inventory(raw,min_words);n=len(i['paragraphs']);excerpt=i['paragraphs'][0]['text'] if n else ''
    r={'schema_version':2,'sha256':i['sha256'],'min_words':min_words,'units':[{'start':1,'end':n,'checks':{k:'pass' for k in CHECKS},'evidence':'Dữ liệu giả lập test cấu trúc.'}],'global_review':{'status':'pass','evidence':'Giả lập.'},'narrative_review':{'status':'pass','evidence':'Giả lập.','requirements':[{'id':'R1','requirement':'Yêu cầu giả lập','start':1,'end':n,'mode':'scene','status':'pass','excerpt':excerpt,'evidence':'Giả lập.'}]},'resolutions':[{'id':c['id'],'status':'retained','reason':'Giả lập.'} for c in i['candidates']]};return i,r
class GateTests(unittest.TestCase):
    def setUp(self):self.i,self.r=fixture()
    def check_fail(self):self.assertFalse(validate(self.i,self.r)['passed'])
    def test_complete(self):self.assertTrue(validate(self.i,self.r)['passed'])
    def test_multiple_units(self):self.r['units']=[dict(self.r['units'][0],end=3),dict(self.r['units'][0],start=4)];self.assertTrue(validate(self.i,self.r)['passed'])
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
    # Schema 2 and NR/ND evidence
    def test_schema_old(self):self.r['schema_version']=1;self.check_fail()
    def test_threshold_mismatch(self):self.r['min_words']=2000;self.check_fail()
    def test_depth_missing(self):del self.r['narrative_review'];self.check_fail()
    def test_depth_fail(self):self.r['narrative_review']['status']='fail';self.check_fail()
    def test_depth_no_requirements(self):self.r['narrative_review']['requirements']=[];self.check_fail()
    def test_depth_excerpt_invented(self):self.r['narrative_review']['requirements'][0]['excerpt']='Không có trong bản cuối';self.check_fail()
    def test_depth_excerpt_wrong_range(self):self.r['narrative_review']['requirements'][0]['start']=2;self.check_fail()
    def test_depth_mode_invalid(self):self.r['narrative_review']['requirements'][0]['mode']='magic';self.check_fail()
    def test_depth_summary_reason(self):self.r['narrative_review']['requirements'][0]['mode']='summary';self.check_fail()
    def test_depth_summary_valid(self):
        self.r['narrative_review']['requirements'][0].update(mode='summary',reason='Giả lập nén thời gian.');self.assertTrue(validate(self.i,self.r)['passed'])
    def test_depth_constraint_absence(self):
        self.r['narrative_review']['requirements'][0].update(mode='constraint',reason='Giả lập kiểm ràng buộc.');del self.r['narrative_review']['requirements'][0]['excerpt'];self.assertTrue(validate(self.i,self.r)['passed'])
    def test_depth_duplicate_id(self):self.r['narrative_review']['requirements']*=2;self.check_fail()
    def test_depth_unresolved_candidate(self):
        self.i,self.r=fixture('Họ bàn bạc rất lâu. Sau một hồi, cả hai thống nhất.'.encode());self.assertTrue(any(c['kind']=='depth_candidates' for c in self.i['candidates']));self.r['resolutions']=[];self.check_fail()
if __name__=='__main__':unittest.main()
