"""业务命令和角色边界。"""
from domain import node, label, fragment, shadow, release, verification

OPERATIONS = {
    'claim-node': (node.claim_node, ('admin',)),
    'node-record': (node.node_record, ('viewer', 'operator', 'admin')),
    'branch-nodes': (node.branch_nodes, ('viewer', 'operator', 'admin')),
    'visible-widths': (node.visible_widths, ('viewer', 'operator', 'admin')),
    'node-cadence': (node.node_cadence, ('viewer', 'operator', 'admin')),
    'suspended-nodes': (node.suspended_nodes, ('admin',)),
    'branch-sizes': (node.branch_sizes, ('operator', 'admin')),
    'display-sizes': (node.display_sizes, ('viewer', 'operator', 'admin')),
    'suspend-node': (node.suspend_node, ('admin',)),
    'heartbeat-node': (node.heartbeat_node, ('operator', 'admin')),
    'install-label': (label.install_label, ('operator', 'admin')),
    'label-record': (label.label_record, ('viewer', 'operator', 'admin')),
    'aisle-labels': (label.aisle_labels, ('viewer', 'operator', 'admin')),
    'operator-folio': (label.operator_folio, ('operator', 'admin')),
    'exact-aisle': (label.exact_aisle, ('viewer', 'operator', 'admin')),
    'title-prefix': (label.title_prefix, ('viewer', 'operator', 'admin')),
    'labels-removed': (label.labels_removed, ('operator', 'admin')),
    'layout-gaps': (label.layout_gaps, ('operator', 'admin')),
    'archive-label': (label.archive_label, ('admin',)),
    'record-fragment': (fragment.record_fragment, ('operator', 'admin')),
    'fragment-record': (fragment.fragment_record, ('viewer', 'operator', 'admin')),
    'label-phrases': (fragment.label_phrases, ('viewer', 'operator', 'admin')),
    'term-collisions': (fragment.term_collisions, ('viewer', 'operator', 'admin')),
    'pending-terms': (fragment.pending_terms, ('operator', 'admin')),
    'approved-ranking': (fragment.approved_ranking, ('viewer', 'operator', 'admin')),
    'branch-keywords': (fragment.branch_keywords, ('viewer', 'operator', 'admin')),
    'bounded-terms': (fragment.bounded_terms, ('operator', 'admin')),
    'approve-term': (fragment.approve_term, ('admin',)),
    'retire-term': (fragment.retire_term, ('admin',)),
    'shadow-search': (shadow.shadow_search, ('operator', 'admin')),
    'shadow-record': (shadow.shadow_record, ('viewer', 'operator', 'admin')),
    'probe-history': (shadow.probe_history, ('viewer', 'operator', 'admin')),
    'false-first': (shadow.false_first, ('operator', 'admin')),
    'extra-misses': (shadow.extra_misses, ('viewer', 'operator', 'admin')),
    'top-expected': (shadow.top_expected, ('operator', 'admin')),
    'multilingual-shadow': (shadow.multilingual_shadow, ('viewer', 'operator', 'admin')),
    'outdated-run': (shadow.outdated_run, ('admin',)),
    'live-shadow-gate': (shadow.live_shadow_gate, ('operator', 'admin')),
    'publish-term': (release.publish_term, ('admin',)),
    'release-record': (release.release_record, ('viewer', 'operator', 'admin')),
    'release-history': (release.release_history, ('viewer', 'operator', 'admin')),
    'term-versions': (release.term_versions, ('viewer', 'operator', 'admin')),
    'node-rollback-alerts': (release.node_rollback_alerts, ('admin',)),
    'installed-branch-terms': (release.installed_branch_terms, ('operator', 'admin')),
    'current-panel-publishers': (release.current_panel_publishers, ('operator', 'admin')),
    'terminal-search': (release.terminal_search, ('viewer', 'operator', 'admin')),
    'open-verification': (verification.open_verification, ('operator', 'admin')),
    'verification-record': (verification.verification_record, ('viewer', 'operator', 'admin')),
    'verification-dispatch': (verification.verification_dispatch, ('viewer', 'operator', 'admin')),
    'verification-gate': (verification.verification_gate, ('operator', 'admin')),
    'phrase-variants': (verification.phrase_variants, ('viewer', 'operator', 'admin')),
}

# Business decisions must be recomputed against current revisions and controls.
NO_REPLAY = frozenset(OPERATIONS)


def worker_once(conn):
    release.expire(conn)
