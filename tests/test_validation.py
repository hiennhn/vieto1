"""Regression tests for form checks; narrative meaning is reviewed separately."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_prose import analyze,inspect_physical_dialogue,sections_from_markdown,sentence_count
from check_dialogue import report

def narration(n,k):return '\n\n'.join(['Mưa rơi.']*k+['Trời tối. Gió thổi.']*(n-k))
class FormTests(unittest.TestCase):
    def test_8_percent_exact(self):self.assertFalse(report(narration(25,2),0)['passed'])
    def test_just_below(self):self.assertTrue(report(narration(13,1),0)['passed'])
    def test_just_above(self):self.assertFalse(report(narration(12,1),0)['passed'])
    def test_50_3(self):self.assertTrue(report(narration(50,3),0)['passed'])
    def test_50_4(self):self.assertFalse(report(narration(50,4),0)['passed'])
    def test_final_section(self):self.assertFalse(report(narration(25,1)+'\n\n---\n\n'+narration(25,2),0)['passed'])
    def test_words_2999(self):self.assertFalse(report('“'+' '.join(['từ']*2999)+'.”',3000)['passed'])
    def test_words_3000(self):self.assertTrue(report('“'+' '.join(['từ']*3000)+'.”',3000)['passed'])
    def test_old_failure_report(self):
        raw='Mưa rơi. Gió thổi.\n“Chị về chưa?”\n“Chị về rồi.”';r=report(raw,0)
        self.assertFalse(r['passed']);self.assertFalse(r['dialogue_layout_passed']);self.assertEqual([e['line'] for e in r['missing_dialogue_blank_lines']],[2,3]);self.assertFalse(analyze(raw)['passed'])
    def test_blank_lines_pass(self):self.assertTrue(report('Mưa rơi. Gió thổi.\n\n“Chị về chưa?”\n\n“Chị về rồi.”',0)['passed'])
    def test_whitespace_blank(self):self.assertTrue(report('“Chị về chưa?”\n \t\n“Chị về rồi.”',0)['passed'])
    def test_crlf(self):self.assertFalse(report('“Chị về chưa?”\r\n“Chị về rồi.”',0)['passed'])
    def test_ascii_quotes(self):self.assertFalse(report('"Đi đâu?"\n"Ra chợ."',0)['passed'])
    def test_guillemets(self):self.assertFalse(report('«Đi đâu?»\n«Ra chợ.»',0)['passed'])
    def test_dash_turns(self):self.assertFalse(report('— Đi đâu?\n— Ra chợ.',0)['passed'])
    def test_last_block_layout(self):
        r=report('“Vâng.”\n\n***\n\n“Đi đâu?”\n“Ra chợ.”',0);self.assertFalse(r['passed']);self.assertEqual(r['missing_dialogue_blank_lines'][0]['section'],2)
    def test_wrapped_speech(self):self.assertTrue(report('“Chị nghĩ ngày mai\nchúng ta sẽ đi.”\n\n“Được.”',0)['passed'])
    def test_wrapped_narration(self):self.assertTrue(report('Trời mưa.\nGió thổi mạnh.\n\n“Về thôi.”',0)['passed'])
    def test_same_speaker_continuation(self):
        r=report('“Chị về rồi.” Mai đặt túi xuống. “Em ăn cơm chưa?”',0);self.assertTrue(r['passed']);self.assertFalse(r['speaker_review_required'])
    def test_two_speakers_ambiguous(self):
        r=report('“Chị về chưa?” Mai hỏi. Lan đáp: “Rồi.”',0);self.assertTrue(r['speaker_review_required']);self.assertTrue(r['context_review_required']);self.assertEqual(r['semantic_review_status'],'not_assessed_by_script')
    def test_quote_title(self):
        r=report('Cô đọc cuốn sách “Nhà cũ”. Trời đã tối.',0);self.assertTrue(r['passed']);self.assertFalse(r['embedded_dialogue'])
    def test_quote_name_wrap_candidate(self):
        r=inspect_physical_dialogue('Tên cuốn sách là\n“Nhà cũ”');self.assertTrue(r['physical_dialogue_passed']);self.assertEqual(len(r['physical_dialogue_candidates']),1)
    def test_embedded_dialogue(self):self.assertFalse(report('Mưa rơi. Gió thổi. “Chị về chưa?”',0)['passed'])
    def test_indirect_candidate(self):self.assertTrue(report('Cô nói rằng hôm nay trời mưa. Anh nghe xong bước ra cửa.',0)['indirect_speech_candidates'])
    def test_speech_summary_variants(self):
        for excerpt in ('Nàng dặn nô tì thu dọn bàn.', 'Ông sai người hầu đi lấy xe.', 'Cô giải thích cặn kẽ về lịch trình.', 'Họ bàn bạc rất lâu.', 'Hai người trao đổi thêm vài câu.', 'Sau khi thương lượng, cô đi về.', 'Cô nói thêm mấy câu.', 'Họ bàn xong rồi.'):
            with self.subTest(excerpt=excerpt):
                self.assertTrue(report(excerpt+' Trời đã tối.',0)['indirect_speech_candidates'])
    def test_speech_summary_soft_and_final_section(self):
        r=report('“Vâng.”\n\n---\n\nCô dặn người hầu chuẩn bị xe. Trời đã tối.',0)
        self.assertTrue(r['passed']);self.assertEqual(r['indirect_speech_candidates'][0]['section'],2)
    def test_direct_quote_not_indirect(self):
        r=report('“Hôm qua cô nói rằng trời mưa.” Mai đặt túi xuống.',0)
        self.assertFalse(r['indirect_speech_candidates'])
    def test_silence_not_summary(self):
        r=report('“Chị muốn đi không?”\n\nLan im lặng. Cô đặt túi xuống.',0)
        self.assertFalse(r['indirect_speech_candidates'])
    def test_motif(self):self.assertTrue(report('Cô chỉnh tay áo. Trời tối.\n\n---\n\nCô vuốt tay áo. Gió thổi.',0)['motif_candidates'])
    def test_heading_and_rule(self):self.assertTrue(report('# Chương\n“Chị về chưa?”\n---\n“Rồi.”',0)['passed'])
    def test_fenced_ignored(self):self.assertFalse(inspect_physical_dialogue('```txt\n“Chị về chưa?”\n“Rồi.”\n```')['missing_dialogue_blank_lines'])
    def test_blockquote_not_categorical(self):self.assertFalse(inspect_physical_dialogue('> “Chị về chưa?”\n> “Rồi.”')['missing_dialogue_blank_lines'])
    # 1.16.0
    def test_physical_paragraph_not_auto_split(self):self.assertEqual(len(sections_from_markdown('Trời tối.\n“Về thôi.”')[0]),1)
    def test_abbreviation(self):self.assertEqual(sentence_count('Cô gặp BS. Minh.'),1)
    def test_ellipsis(self):self.assertEqual(sentence_count('Nàng im lặng…'),1)
    def test_status_not_counted(self):
        s='“Chào.”\n\n*Chương 12 — bản thảo chưa xác lập canon. Đã đối chiếu canon hiện hành và truy xuất vieto1 1.15.0; chưa chạy kiểm định tự động check_release.*';self.assertEqual(report(s,0)['words'],1)
    def test_long_end_chapter_status_not_counted(self):
        s='“Chào.”\n\n*Hết Chương 13 — Bản thảo chưa xác lập canon. Dữ kiện mới chưa chốt; đã đối chiếu nguồn, đã nạp skill và đạt kiểm định kỹ thuật trên toàn chương.*'
        r=report(s,0);self.assertEqual(r['words'],1);self.assertEqual(len(sections_from_markdown(s)[0]),1)
    def test_end_chapter_ordinary_italic_not_discarded(self):
        s='*Hết chương này, nàng sẽ nghỉ ngơi. Nàng vẫn còn việc phải làm trong ngày mai.*'
        # Existing END_NOTE recognizes short standalone end notes; long prose remains.
        s=s.replace('Nàng vẫn còn việc phải làm trong ngày mai.','Nàng vẫn còn rất nhiều việc phải làm trong ngày mai và sẽ quay lại tìm cuốn sách trên bàn khi trời sáng.')
        self.assertTrue(report(s,0)['words']>1)
    def test_italic_story_not_discarded(self):self.assertEqual(report('*Nàng nhớ nhà.*',0)['words'],3)
    def test_quote_leading_classification(self):self.assertTrue(report('“Nhà cũ” là tên cuốn sách. Cô mở ra.',0)['classification_candidates'])
    def test_depth_soft(self):
        r=report('Họ bàn bạc rất lâu. Sau một hồi, cả hai thống nhất.',0);self.assertTrue(r['passed']);self.assertTrue(r['depth_candidates'])
    def test_depth_dialogue_not_flagged(self):self.assertFalse(report('“Sau một hồi, chị sẽ quay lại.”',0)['depth_candidates'])
    def test_tail_cluster_not_hard(self):
        r=report(narration(30,0)+'\n\nMưa rơi.\n\nTrời tối.',0);self.assertTrue(r['passed']);self.assertTrue(r['rhythm_candidates'])
    def test_repeated_phrase_soft(self):self.assertTrue(report('\n\n'.join(['Nàng lập tức đứng lên. Trời mưa.']*4),0)['repeated_phrase_candidates'])
    def test_adjacent_quote_candidates(self):self.assertTrue(report('“Đi đâu?” “Ra chợ.”',0)['ambiguous_dialogue'])
    def test_bom(self):
        from check_release import inventory
        self.assertEqual(inventory('\ufeff“Chào.”'.encode('utf-8'))['form']['words'],1)
if __name__=='__main__':unittest.main()
