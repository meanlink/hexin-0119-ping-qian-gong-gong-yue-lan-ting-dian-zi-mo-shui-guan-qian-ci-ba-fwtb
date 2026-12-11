from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_reject_nonconforming_field(self):
        self.rejected(400, 'publish-term', {'release': None, 'node': 'bay-a', 'fragment': 'map-202', 'epoch': 1, 'label_version': 1, 'fragment_version': 1}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'publish-term', {'release': 'release-1', 'node': 'bay-a', 'fragment': 'map-202', 'epoch': 1, 'label_version': 1, 'fragment_version': 1}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'release-record', {'release': 'not-registered'}, role='viewer', code='missing_record')

    def test_release_history(self):
        response = self.call('release-history', {'node': 'bay-a'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_term_versions(self):
        response = self.call('term-versions', {'fragment': 'map-202'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_node_rollback_alerts(self):
        response = self.call('node-rollback-alerts', {'node': 'bay-a'}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_installed_branch_terms(self):
        response = self.call('installed-branch-terms', {'branch': 'east'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_current_panel_publishers(self):
        response = self.call('current-panel-publishers', {'epoch': 1}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_reject_old_shadow_ref(self):
        self.rejected(409, 'publish-term', {'release': 'release-1', 'node': 'bay-a', 'fragment': 'map-202', 'epoch': 1, 'label_version': 1, 'fragment_version': 1}, role='admin', code='shadow_version')

    def test_degrade_aged_heartbeat(self):
        response = self.call('terminal-search', {'node': 'bay-a', 'term': 'magnified', 'language': 'en', 'at': 140}, role='viewer')
        self.assertEqual(response['reason'], 'terminal_lag')
