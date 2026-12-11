from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('fragment-record', {'fragment': 'map-202'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'record-fragment', {'fragment': None, 'label': 'lab2', 'term': 'magnified', 'language': 'en', 'priority': 5}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'fragment-record', {'fragment': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'record-fragment', {'fragment': 'map-202', 'label': 'lab2', 'term': 'magnified', 'language': 'en', 'priority': 5}, role='operator', code='constraint')

    def test_label_phrases(self):
        response = self.call('label-phrases', {'label': 'lab2'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_term_collisions(self):
        response = self.call('term-collisions', {'language': 'en'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_pending_terms(self):
        response = self.call('pending-terms', {'language': 'en'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_approved_ranking(self):
        response = self.call('approved-ranking', {'language': 'en'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_branch_keywords(self):
        response = self.call('branch-keywords', {'branch': 'east', 'language': 'en'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_bounded_terms(self):
        response = self.call('bounded-terms', {'capacity': 15, 'min_priority': 5}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_language_code(self):
        self.rejected(400, 'record-fragment', {'fragment': 'map-202', 'label': 'lab2', 'term': 'magnified', 'language': 'it', 'priority': 5}, role='operator', code='term_shape')
