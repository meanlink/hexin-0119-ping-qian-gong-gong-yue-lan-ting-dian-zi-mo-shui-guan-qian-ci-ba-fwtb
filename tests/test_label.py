from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('label-record', {'label': 'lab2'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'install-label', {'label': None, 'node': 'bay-a', 'title': 'Large Print', 'aisle': 'A-1', 'width': 100}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'label-record', {'label': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'install-label', {'label': 'lab2', 'node': 'bay-a', 'title': 'Large Print', 'aisle': 'A-1', 'width': 100}, role='operator', code='constraint')

    def test_aisle_labels(self):
        response = self.call('aisle-labels', {'node': 'bay-a'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_operator_folio(self):
        response = self.call('operator-folio', {'max_width': 100}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_exact_aisle(self):
        response = self.call('exact-aisle', {'node': 'bay-a', 'aisle': 'A-1'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_title_prefix(self):
        response = self.call('title-prefix', {'node': 'bay-a', 'length': 'large', 'prefix': 'large'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_labels_removed(self):
        response = self.call('labels-removed', {'node': 'bay-a'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_layout_gaps(self):
        response = self.call('layout-gaps', {'branch': 'east'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_overlong_glyph_track(self):
        self.rejected(409, 'install-label', {'label': 'long', 'node': 'bay-a', 'title': 'Large Print', 'aisle': 'A-1', 'width': 20}, role='operator', code='glyph_overflow')
