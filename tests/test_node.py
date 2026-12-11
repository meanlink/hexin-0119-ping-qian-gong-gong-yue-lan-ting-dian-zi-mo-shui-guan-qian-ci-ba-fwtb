from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('node-record', {'node': 'bay-a'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'claim-node', {'node': None, 'branch': 'east', 'res_h': 200, 'res_w': 440, 'heartbeat': 100}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'claim-node', {'node': 'bay-a', 'branch': 'east', 'res_h': 200, 'res_w': 440, 'heartbeat': 100}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'node-record', {'node': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'claim-node', {'node': 'bay-a', 'branch': 'east', 'res_h': 200, 'res_w': 440, 'heartbeat': 100}, role='admin', code='constraint')

    def test_branch_nodes(self):
        response = self.call('branch-nodes', {'branch': 'east'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_visible_widths(self):
        response = self.call('visible-widths', {'branch': 'east', 'threshold': 400}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_node_cadence(self):
        response = self.call('node-cadence', {'at': 80}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_suspended_nodes(self):
        response = self.call('suspended-nodes', {}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_branch_sizes(self):
        response = self.call('branch-sizes', {'branch': 'east'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_display_sizes(self):
        response = self.call('display-sizes', {'height': 100, 'width': 400}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_rewinding_terminal(self):
        self.rejected(409, 'heartbeat-node', {'node': 'bay-a', 'heartbeat': 99}, role='operator', code='heartbeat_rewind')
