"""开馆前的问法核验单。

馆员把两张备选问法卡连同用途填入核验单，系统确定性地派出其中一张。
派出的问法必须在现场词回放里指对大字本架，本版才够资格发布；发布前
若收到一条晚到的错架记录，发版停下，原单仍保留当时派的问法和缘由。
"""
from hashlib import sha256

from domain.fragment import rank
from domain.inputs import fail, one, rows, text


def _phrase(body, key):
    phrase = text(body, key)
    if len(phrase.split()) > 5:
        fail('Index terms use 1–5 words in a supported language', 400, 'term_shape')
    return phrase


def _choose(verification, phrase_a, phrase_b):
    """同一核验单无论提交几次、由谁提交，都派同一张卡。"""
    digest = sha256(f'{verification}|{phrase_a.casefold()}|{phrase_b.casefold()}'.encode()).hexdigest()
    return 'a' if int(digest[:8], 16) % 2 == 0 else 'b'


def open_verification(conn, body, role):
    verification = text(body, 'verification')
    node = text(body, 'node')
    target = text(body, 'target')
    fragment = text(body, 'fragment')
    phrase_a = _phrase(body, 'phrase_a')
    purpose_a = text(body, 'purpose_a')
    phrase_b = _phrase(body, 'phrase_b')
    purpose_b = text(body, 'purpose_b')

    one(conn, 'SELECT * FROM nodes WHERE node=?', (node,),
        'Unknown terminal reference')
    label = one(conn, 'SELECT * FROM labels WHERE label=?', (target,), 'Unknown labels reference')
    association = one(
        conn,
        'SELECT f.fragment, f.label AS fragment_label, l.node FROM fragments f JOIN labels l USING(label) WHERE f.fragment=?',
        (fragment,),
        'Unknown fragments reference',
    )
    if association['node'] != node or label['node'] != node:
        fail('Verification cannot use another branch terminal', code='cross_branch_judgment')
    # 两张备选卡都应指到词卡归属的那个大字本架。
    if association['fragment_label'] != target:
        fail('Candidate cards must point at the shelf owning the term card', code='cross_branch_judgment')
    if phrase_a.casefold().split() == phrase_b.casefold().split():
        fail('The two candidate cards must be distinct questions', code='duplicate_candidate')

    # 两名馆员同时提交同一张核验单：先到的事务建单，后来者领同一张卡。
    existing = conn.execute(
        'SELECT * FROM verification_orders WHERE verification=?', (verification,),
    ).fetchone()
    if existing is not None:
        return {**dict(existing), 'found': True, 'redispatched': True}

    chosen = _choose(verification, phrase_a, phrase_b)
    chosen_phrase = phrase_a if chosen == 'a' else phrase_b
    row_id = conn.execute(
        """INSERT INTO verification_orders
           (verification, node, target, fragment, phrase_a, purpose_a, phrase_b,
            purpose_b, chosen, chosen_phrase)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (verification, node, target, fragment, phrase_a, purpose_a, phrase_b,
         purpose_b, chosen, chosen_phrase),
    ).lastrowid
    recorded = one(
        conn,
        'SELECT * FROM verification_orders WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'found': True, 'redispatched': False}


def verification_record(conn, body, role):
    verification = text(body, 'verification')
    item = one(
        conn,
        'SELECT * FROM verification_orders WHERE verification=?',
        (verification,),
        'Unknown verification reference',
    )
    return {**dict(item), 'found': True}


def verification_dispatch(conn, body, role):
    """回查当班被派出的问法卡，供接班馆员核对。"""
    verification = text(body, 'verification')
    item = one(
        conn,
        'SELECT verification,node,target,chosen,chosen_phrase,state,block_reason,release FROM verification_orders WHERE verification=?',
        (verification,),
        'Unknown verification reference',
    )
    return dict(item)


def phrase_variants(conn, body, role):
    """同一句问法无论怎样换大小写，只算一种问法。"""
    node = text(body, 'node')
    variant = text(body, 'variant')
    data = rows(
        conn,
        """SELECT query_key AS phrase,
                  count(*) AS replays,
                  count(DISTINCT query_term) AS spellings
             FROM shadow_runs
            WHERE node=? AND variant=?
            GROUP BY query_key
            ORDER BY phrase
            LIMIT 100""",
        (node, variant),
    )
    return {
        'records': data,
        'distinct_questions': len(data),
        'total_replays': sum(item['replays'] for item in data),
        'truncated': len(data) == 100,
    }


def verification_gate(conn, body, role):
    """按当前版本重新核算派出的问法在现场回放里是否指对了架。"""
    verification = text(body, 'verification')
    order = one(
        conn,
        'SELECT * FROM verification_orders WHERE verification=?',
        (verification,),
        'Unknown verification reference',
    )
    signatures = one(
        conn,
        """SELECT n.epoch, n.state, f.version AS fragment_version, l.version AS label_version
             FROM nodes n
             JOIN labels l USING(node)
             JOIN fragments f USING(label)
            WHERE n.node=? AND f.fragment=?""",
        (order['node'], order['fragment']),
    )

    # 先在线复算一次：派出的问法此刻必须仍然首选目标架。
    found = rank(conn, order['node'], order['chosen_phrase'], 'en')
    actual = found[0]['label'] if found else None
    routes_correctly = actual == order['target']

    data = rows(
        conn,
        """SELECT verdict, count(*) AS n
             FROM shadow_runs
            WHERE node=? AND variant=? AND node_epoch=? AND term_version=? AND label_version=?
              AND query_key=?
            GROUP BY verdict""",
        (order['node'], order['fragment'], signatures['epoch'],
         signatures['fragment_version'], signatures['label_version'],
         order['chosen_phrase'].casefold()),
    )
    counts = {item['verdict']: item['n'] for item in data}
    has_hit = counts.get('hit', 0) > 0
    has_fault = any(counts.get(name) for name in ('wrong', 'empty', 'unscored'))
    healthy = signatures['state'] == 'available'
    passed = routes_correctly and has_hit and not has_fault and healthy

    reasons = []
    if not routes_correctly:
        reasons.append('dispatched_phrase_misroutes')
    if not has_hit:
        reasons.append('no_matching_replay')
    if has_fault:
        reasons.append('late_faulty_replay')
    if not healthy:
        reasons.append('terminal_unavailable')
    return {
        'verification': verification,
        'chosen': order['chosen'],
        'chosen_phrase': order['chosen_phrase'],
        'target': order['target'],
        'passed': passed,
        'reasons': reasons,
        'counts': counts,
        'state': order['state'],
        'epoch': signatures['epoch'],
        'fragment_version': signatures['fragment_version'],
        'label_version': signatures['label_version'],
    }
