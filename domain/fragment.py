"""候选检索词。"""
from domain.inputs import fail, integer, one, rows, text


def record_fragment(conn, body, role):
    fragment = text(body, 'fragment')
    label = text(body, 'label')
    term = text(body, 'term')
    language = text(body, 'language')
    priority = integer(body, 'priority', 1,10)
    if language not in ('en','es','fr') or len(term.split())>5:
        fail('Index terms use 1–5 words in a supported language',400,'term_shape')

    row_id = conn.execute(
        'INSERT INTO fragments (fragment, label, term, language, priority) VALUES (?, ?, ?, ?, ?)',
        (fragment, label, term, language, priority,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT fragment, label, term, language, priority FROM fragments WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def fragment_record(conn, body, role):
    fragment = text(body, 'fragment')
    item = one(
        conn,
        'SELECT * FROM fragments WHERE fragment=?',
        (fragment,),
        'Unknown fragments reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def label_phrases(conn, body, role):
    label = text(body, 'label')

    data = rows(
        conn,
        'SELECT fragment,term,language FROM fragments WHERE label=? ORDER BY priority DESC,fragment  LIMIT 100',
        (label,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def term_collisions(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT term,language,count(*) uses FROM fragments WHERE language=? GROUP BY term,language ORDER BY uses DESC  LIMIT 100',
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def pending_terms(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        "SELECT fragment,state,label FROM fragments WHERE language=? AND state='draft' ORDER BY term,fragment  LIMIT 100",
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def approved_ranking(conn, body, role):
    language = text(body, 'language')

    data = rows(
        conn,
        "SELECT fragment,term,priority FROM fragments WHERE language=? AND state='approved' ORDER BY priority DESC,fragment  LIMIT 100",
        (language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def branch_keywords(conn, body, role):
    branch = text(body, 'branch')
    language = text(body, 'language')

    data = rows(
        conn,
        'SELECT r.fragment,r.term,r.priority FROM fragments r JOIN labels l USING(label) JOIN nodes n USING(node) WHERE n.branch=? AND r.language=? ORDER BY priority DESC,fragment  LIMIT 100',
        (branch, language,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def bounded_terms(conn, body, role):
    capacity = integer(body, 'capacity', 1,200)
    min_priority = integer(body, 'min_priority', 1,10)

    data = rows(
        conn,
        'SELECT term,fragment,label FROM fragments WHERE length(term)<=? AND priority>=? ORDER BY fragment  LIMIT 100',
        (capacity, min_priority,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def approve_term(conn, body, role):
    fragment = text(body, 'fragment')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM fragments WHERE fragment=?',
        (fragment,),
    )
    if previous['state'] != 'draft':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['version'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE fragments SET state=?, version=version+1 WHERE fragment=?',
        ('approved', fragment),
    )

    return dict(one(
        conn,
        'SELECT fragment, state, version FROM fragments WHERE fragment=?',
        (fragment,),
    ))



def retire_term(conn, body, role):
    fragment = text(body, 'fragment')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM fragments WHERE fragment=?',
        (fragment,),
    )
    if previous['state'] != 'approved':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['version'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE fragments SET state=?, version=version+1 WHERE fragment=?',
        ('retired', fragment),
    )

    return dict(one(
        conn,
        'SELECT fragment, state, version FROM fragments WHERE fragment=?',
        (fragment,),
    ))




def rank(conn,node,term,language):
    lexemes=term.casefold().split()
    matches=rows(conn,"SELECT f.*,l.title,l.version AS label_version FROM fragments f JOIN labels l USING(label) WHERE f.language=? AND l.node=? AND f.state='approved' AND l.state='readable' ORDER BY f.fragment",(language,node))
    scored=[]
    for item in matches:
        words=item['term'].casefold().split()
        common=len(set(words)&set(lexemes))
        if not common:
            continue
        score=2*int(words==lexemes)+common/max(1,len(lexemes))+item['priority']/100
        scored.append({**item,'score':round(score,5)})
    return sorted(scored,key=lambda x:(-x['score'],x['fragment']))
