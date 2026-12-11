from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('shadow-record', {'probe': 'Q1'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'shadow-search', {'probe': None, 'node': 'bay-a', 'query_term': 'magnified', 'language': 'en', 'target': 'lab2', 'variant': 'map-202'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'shadow-record', {'probe': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'shadow-search', {'probe': 'Q1', 'node': 'bay-a', 'query_term': 'magnified', 'language': 'en', 'target': 'lab2', 'variant': 'map-202'}, role='operator', code='constraint')

    def test_probe_history(self):
        response = self.call('probe-history', {'node': 'bay-a'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_false_first(self):
        response = self.call('false-first', {'node': 'bay-a'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_extra_misses(self):
        response = self.call('extra-misses', {'variant': 'map-202'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_top_expected(self):
        response = self.call('top-expected', {'node': 'bay-a'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_multilingual_shadow(self):
        response = self.call('multilingual-shadow', {'node': 'bay-a'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_outdated_run(self):
        response = self.call('outdated-run', {'node': 'bay-a'}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_reject_unknown_test_target(self):
        self.rejected(404, 'shadow-search', {'probe': 'Q1', 'node': 'bay-a', 'query_term': 'magnified', 'language': 'en', 'target': 'unknown', 'variant': 'map-202'}, role='operator', code='missing_record')
