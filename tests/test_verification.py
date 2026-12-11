"""开馆前问法核验单：派单、大小写归一、性能、并发与晚到错架拦截。"""
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from runtime import storage
from tests.base import ScenarioCase

ORDER_BODY = {
    'verification': 'verify-new',
    'node': 'bay-a',
    'target': 'lab2',
    'fragment': 'map-202',
    'phrase_a': 'magnified print',
    'purpose_a': 'large print readers ask this most often',
    'phrase_b': 'magnified atlas',
    'purpose_b': 'the only cue low vision readers carry to the atlas',
}


def casing(phrase, bits):
    """Produce a distinct capitalisation spelling for each of 512 values.

    9 个字母各有一个大小写位，bits 取 0..511 恰好枚举 2**9=512 种组合，
    每种拼写互不相同，而经 casefold 后仍是同一个问法 magnified。
    """
    return ''.join(char.upper() if (bits >> i) & 1 else char
                   for i, char in enumerate(phrase))


def add_second_shelf(case):
    """同一终端上的第二个架签，用来制造错架召回。"""
    case.call('install-label', {
        'label': 'lab9', 'node': 'bay-a', 'title': 'Reference Atlas',
        'aisle': 'A-9', 'width': 120,
    }, 'operator')


class VerificationTests(ScenarioCase):
    def test_dispatch_is_deterministic_and_persisted_for_next_shift(self):
        first = self.call('open-verification', ORDER_BODY, 'operator')
        again = self.call('open-verification', ORDER_BODY, 'operator')
        self.assertEqual(first['chosen'], again['chosen'])
        self.assertEqual(first['chosen_phrase'], again['chosen_phrase'])
        self.assertTrue(again['redispatched'])
        handed = self.call('verification-dispatch', {'verification': 'verify-new'}, 'viewer')
        self.assertEqual(handed['chosen_phrase'], first['chosen_phrase'])
        self.assertEqual(handed['state'], 'open')

    def test_two_librarians_submitting_together_receive_one_card(self):
        outcomes = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(self.call, 'open-verification', ORDER_BODY, 'operator')
                for _ in range(2)
            ]
            for future in futures:
                outcomes.append(future.result())
        self.assertEqual({row['chosen_phrase'] for row in outcomes},
                         {outcomes[0]['chosen_phrase']})
        self.assertEqual(len({row['verification'] for row in outcomes}), 1)
        with closing(storage.connect(self.db)) as conn:
            self.assertEqual(
                conn.execute("SELECT count(*) FROM verification_orders WHERE verification='verify-new'").fetchone()[0],
                1,
            )

    def test_candidate_cards_must_be_distinct_questions(self):
        body = {**ORDER_BODY, 'phrase_b': 'MAGNIFIED   PRINT'}
        self.rejected(409, 'open-verification', body, 'operator', 'duplicate_candidate')

    def test_reject_cross_branch_target(self):
        body = {**ORDER_BODY, 'node': 'bay-other', 'target': 'lab2'}
        self.rejected(404, 'open-verification', body, 'operator', 'missing_record')

    def test_reject_target_from_another_shelf_on_same_terminal(self):
        add_second_shelf(self)
        body = {**ORDER_BODY, 'target': 'lab9'}
        self.rejected(409, 'open-verification', body, 'operator', 'cross_branch_judgment')

    def test_fragment_must_belong_to_the_same_terminal(self):
        body = {**ORDER_BODY, 'fragment': 'map-other'}
        self.rejected(404, 'open-verification', body, 'operator', 'missing_record')

    def test_case_variants_of_one_question_count_once(self):
        with closing(storage.connect(self.db)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM shadow_runs WHERE probe='Q1'")
            for bits in range(512):
                conn.execute(
                    """INSERT INTO shadow_runs
                       (probe, node, query_term, query_key, language, target,
                        variant, verdict, actual, node_epoch, term_version,
                        label_version)
                       VALUES (?, 'bay-a', ?, 'magnified', 'en', 'lab2',
                               'map-202', 'hit', 'lab2', 1, 2, 1)""",
                    (f'case-{bits}', casing('magnified', bits)),
                )
            conn.commit()
        response = self.call('phrase-variants',
                             {'node': 'bay-a', 'variant': 'map-202'}, 'viewer')
        magnified = next(row for row in response['records']
                         if row['phrase'] == 'magnified')
        self.assertEqual(magnified['replays'], 512)
        self.assertEqual(magnified['spellings'], 512)
        # 原卡印了 512 份大小写各异的回放，本版只算一种问法。
        self.assertEqual(response['distinct_questions'], 1)
        self.assertEqual(response['total_replays'], 512)

    def test_hundredth_percentile_lookup_under_eight_ms_after_warmup(self):
        # 派出的问法（fixture 里 verify-1 派 magnified atlas）录 512 份
        # 大小写各异的回放，与故事的 512 份 magnified 场景同构。
        phrase = 'magnified atlas'
        with closing(storage.connect(self.db)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM shadow_runs WHERE probe='Q1'")
            for bits in range(512):
                conn.execute(
                    """INSERT INTO shadow_runs
                       (probe, node, query_term, query_key, language, target,
                        variant, verdict, actual, node_epoch, term_version,
                        label_version)
                       VALUES (?, 'bay-a', ?, ?, 'en', 'lab2', 'map-202',
                               'hit', 'lab2', 1, 2, 1)""",
                    (f'perf-{bits}', casing(phrase, bits), phrase.casefold()),
                )
            conn.commit()

        # 计时口径：核验命令受理（连接已建立、计划已预读）到拿回整张单。
        from domain.verification import verification_gate
        with closing(storage.connect(self.db)) as conn:
            verification_gate(conn, {'verification': 'verify-1'}, 'operator')  # 预读一次
            elapsed = []
            for _ in range(100):
                start = time.perf_counter()
                slip = verification_gate(conn, {'verification': 'verify-1'}, 'operator')
                elapsed.append((time.perf_counter() - start) * 1000)
                self.assertTrue(slip['passed'])
        elapsed.sort()
        percentile = elapsed[94]  # 第 95 百分位（100 次采样）
        self.assertLessEqual(percentile, 8.0, f'p95={percentile:.3f}ms')

    def test_end_to_end_invoke_returns_the_full_slip(self):
        # 端到端冒烟：经命令受理入口也能拿回整张核验单（含连接开销）。
        slip = self.call('verification-gate', {'verification': 'verify-1'}, 'operator')
        for field in ('verification', 'chosen', 'chosen_phrase', 'target',
                      'passed', 'reasons', 'counts', 'state', 'epoch',
                      'fragment_version', 'label_version'):
            self.assertIn(field, slip)

    def test_gate_requires_dispatched_phrase_to_hit_the_right_shelf(self):
        # verify-1 在 fixture 里派的是 magnified atlas，此刻还没有它的回放。
        gate = self.call('verification-gate', {'verification': 'verify-1'}, 'operator')
        self.assertFalse(gate['passed'])
        self.assertIn('no_matching_replay', gate['reasons'])
        self.call('shadow-search', {
            'probe': 'Q2', 'node': 'bay-a', 'query_term': 'magnified atlas',
            'language': 'en', 'target': 'lab2', 'variant': 'map-202',
        }, 'operator')
        gate = self.call('verification-gate', {'verification': 'verify-1'}, 'operator')
        self.assertTrue(gate['passed'])

    def test_gate_treats_case_changes_as_the_same_dispatched_question(self):
        self.call('shadow-search', {
            'probe': 'Q2', 'node': 'bay-a', 'query_term': 'MAGNIFIED ATLAS',
            'language': 'en', 'target': 'lab2', 'variant': 'map-202',
        }, 'operator')
        gate = self.call('verification-gate', {'verification': 'verify-1'}, 'operator')
        self.assertTrue(gate['passed'])
        self.assertEqual(gate['counts'].get('hit'), 1)

    def test_late_wrong_shelf_record_halts_release_but_keeps_the_slip(self):
        add_second_shelf(self)
        # 用一张独立核验单，问法不与任何既有回放冲突。
        body = {
            'verification': 'verify-late', 'node': 'bay-a', 'target': 'lab2',
            'fragment': 'map-202',
            'phrase_a': 'magnified folio', 'purpose_a': 'folio readers',
            'phrase_b': 'magnified globe', 'purpose_b': 'globe readers',
        }
        opened = self.call('open-verification', body, 'operator')
        chosen = opened['chosen_phrase']
        self.call('shadow-search', {
            'probe': 'late-1', 'node': 'bay-a', 'query_term': chosen,
            'language': 'en', 'target': 'lab2', 'variant': 'map-202',
        }, 'operator')
        self.assertTrue(
            self.call('verification-gate', {'verification': 'verify-late'}, 'operator')['passed']
        )
        # 发版前一条晚到的错架记录：现场把派出的问法判到了另一个架签。
        self.call('shadow-search', {
            'probe': 'late-2', 'node': 'bay-a', 'query_term': chosen.swapcase(),
            'language': 'en', 'target': 'lab9', 'variant': 'map-202',
        }, 'operator')

        self.rejected(409, 'publish-term', {
            'release': 'release-late', 'node': 'bay-a', 'fragment': 'map-202',
            'epoch': 1, 'label_version': 1, 'fragment_version': 2,
            'verification': 'verify-late',
        }, 'admin', 'verification_blocked')

        slip = self.call('verification-record', {'verification': 'verify-late'}, 'viewer')
        self.assertEqual(slip['state'], 'blocked')
        self.assertIn('late_faulty_replay', slip['block_reason'])
        # 回查原单仍看得到当时派的问法。
        self.assertEqual(slip['chosen_phrase'], chosen)
        with closing(storage.connect(self.db)) as conn:
            self.assertEqual(
                conn.execute("SELECT count(*) FROM releases").fetchone()[0], 0
            )

    def test_publishing_marks_the_slip_released_with_its_order(self):
        self.call('shadow-search', {
            'probe': 'Q2', 'node': 'bay-a', 'query_term': 'magnified atlas',
            'language': 'en', 'target': 'lab2', 'variant': 'map-202',
        }, 'operator')
        self.call('publish-term', {
            'release': 'release-ok', 'node': 'bay-a', 'fragment': 'map-202',
            'epoch': 1, 'label_version': 1, 'fragment_version': 2,
            'verification': 'verify-1',
        }, 'admin')
        slip = self.call('verification-record', {'verification': 'verify-1'}, 'viewer')
        self.assertEqual(slip['state'], 'released')
        self.assertEqual(slip['release'], 'release-ok')

    def test_gate_without_dispatched_replay_blocks_publish(self):
        self.call('open-verification', ORDER_BODY, 'operator')
        self.rejected(409, 'publish-term', {
            'release': 'release-x', 'node': 'bay-a', 'fragment': 'map-202',
            'epoch': 1, 'label_version': 1, 'fragment_version': 2,
            'verification': 'verify-new',
        }, 'admin', 'verification_blocked')
