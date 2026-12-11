"""现场词影子回放。"""
from domain.inputs import fail, one, rows, text


def shadow_search(conn, body, role):
    probe = text(body, 'probe')
    node = text(body, 'node')
    query_term = text(body, 'query_term')
    language = text(body, 'language')
    target = text(body, 'target')
    variant = text(body, 'variant')
    association=one(conn,'SELECT n.epoch,l.version AS label_version,l.node,f.version FROM fragments f JOIN labels l USING(label) JOIN nodes n USING(node) WHERE f.fragment=?',(variant,))
    expected=one(conn,'SELECT node FROM labels WHERE label=?',(target,))
    if association['node']!=node or expected['node']!=node:
        fail('Shadow judgments cannot use another branch terminal',code='cross_branch_judgment')
    found=rank(conn,node,query_term,language)
    actual=found[0]['label'] if found else None
    verdict='hit' if target==actual else 'wrong' if actual else 'empty'

    row_id = conn.execute(
        'INSERT INTO shadow_runs (probe, node, query_term, query_key, language, target, variant) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (probe, node, query_term, query_term.casefold(), language, target, variant,),
    ).lastrowid
    conn.execute('UPDATE shadow_runs SET verdict=?,actual=?,node_epoch=?,term_version=?,label_version=? WHERE probe=?',(verdict,actual,association['epoch'],association['version'],association['label_version'],probe))
    recorded = one(
        conn,
        'SELECT probe, node, query_term, language, target, variant FROM shadow_runs WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def shadow_record(conn, body, role):
    probe = text(body, 'probe')
    item = one(
        conn,
        'SELECT * FROM shadow_runs WHERE probe=?',
        (probe,),
        'Unknown shadow runs reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def probe_history(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        'SELECT probe,target,actual,verdict FROM shadow_runs WHERE node=? ORDER BY probe  LIMIT 100',
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def false_first(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        "SELECT probe,target,actual FROM shadow_runs WHERE node=? AND verdict='wrong' ORDER BY probe  LIMIT 100",
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def extra_misses(conn, body, role):
    variant = text(body, 'variant')

    data = rows(
        conn,
        "SELECT query_term,target,verdict FROM shadow_runs WHERE variant=? AND verdict NOT IN ('hit','unscored') ORDER BY probe  LIMIT 100",
        (variant,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def top_expected(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        "SELECT target,count(*) hits FROM shadow_runs WHERE node=? AND verdict='hit' GROUP BY target ORDER BY target  LIMIT 100",
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def multilingual_shadow(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        'SELECT language,count(*) samples FROM shadow_runs WHERE node=? GROUP BY language ORDER BY language  LIMIT 100',
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def outdated_run(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        'SELECT s.probe,s.node_epoch,n.epoch FROM shadow_runs s JOIN nodes n USING(node) WHERE s.node=? AND s.node_epoch!=n.epoch ORDER BY probe  LIMIT 100',
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.fragment import rank


def live_shadow_gate(conn,body,role):
    node=text(body,'node'); fragment=text(body,'fragment')
    signatures=one(conn,"SELECT n.epoch,n.state,f.version,l.version AS label_version FROM nodes n JOIN labels l USING(node) JOIN fragments f USING(label) WHERE n.node=? AND f.fragment=?",(node,fragment))
    data=rows(conn,"SELECT verdict,count(*) n FROM shadow_runs WHERE node=? AND variant=? AND node_epoch=? AND term_version=? AND label_version=? GROUP BY verdict",(node,fragment,signatures['epoch'],signatures['version'],signatures['label_version']))
    counts={x['verdict']:x['n'] for x in data}
    passed=counts.get('hit',0)>0 and not any(counts.get(x) for x in ('wrong','empty','unscored')) and signatures['state']=='available'
    return {'passed':passed,'counts':counts,'epoch':signatures['epoch'],'fragment_version':signatures['version'],'label_version':signatures['label_version']}
