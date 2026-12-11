"""馆签发布与线上兜底。"""
from domain.inputs import fail, integer, one, rows, text


def publish_term(conn, body, role):
    release = text(body, 'release')
    node = text(body, 'node')
    fragment = text(body, 'fragment')
    epoch = integer(body, 'epoch', 1)
    label_version = integer(body, 'label_version', 1)
    fragment_version = integer(body, 'fragment_version', 1)
    readiness=live_shadow_gate(conn,{'node':node,'fragment':fragment},role)
    if (epoch,label_version,fragment_version)!=(readiness['epoch'],readiness['label_version'],readiness['fragment_version']):
        fail('Versions need new shadow samples',code='shadow_version')
    if not readiness['passed']:
        fail('One or more query treatments misrouted a shelf label',code='shadow_failed')

    row_id = conn.execute(
        'INSERT INTO releases (release, node, fragment, epoch, label_version, fragment_version) VALUES (?, ?, ?, ?, ?, ?)',
        (release, node, fragment, epoch, label_version, fragment_version,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT release, node, fragment, epoch, label_version, fragment_version FROM releases WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def release_record(conn, body, role):
    release = text(body, 'release')
    item = one(
        conn,
        'SELECT * FROM releases WHERE release=?',
        (release,),
        'Unknown releases reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def release_history(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        'SELECT release,fragment,epoch,state FROM releases WHERE node=? ORDER BY issued_at,release  LIMIT 100',
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def term_versions(conn, body, role):
    fragment = text(body, 'fragment')

    data = rows(
        conn,
        'SELECT release,epoch,label_version,fragment_version FROM releases WHERE fragment=? ORDER BY epoch,fragment_version  LIMIT 100',
        (fragment,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def node_rollback_alerts(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        "SELECT release,fragment,state FROM releases WHERE node=? AND state='stale' ORDER BY fragment,release  LIMIT 100",
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def installed_branch_terms(conn, body, role):
    branch = text(body, 'branch')

    data = rows(
        conn,
        'SELECT r.release,r.fragment,n.branch FROM releases r JOIN nodes n USING(node) WHERE n.branch=? ORDER BY r.release  LIMIT 100',
        (branch,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def current_panel_publishers(conn, body, role):
    epoch = integer(body, 'epoch', 1)

    data = rows(
        conn,
        'SELECT node,count(*) publications FROM releases WHERE epoch=? GROUP BY node ORDER BY node  LIMIT 100',
        (epoch,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.shadow import live_shadow_gate
from domain.fragment import rank


def terminal_search(conn,body,role):
    node=text(body,'node'); term=text(body,'term'); language=text(body,'language'); current=integer(body,'at')
    panel=one(conn,'SELECT * FROM nodes WHERE node=?',(node,))
    aisle=rows(conn,"SELECT aisle,title,label FROM labels WHERE node=? AND state='readable' ORDER BY aisle LIMIT 40",(node,))
    if panel['state']!='available' or not 0<=current-panel['heartbeat']<=15:
        return {'mode':'aisle_map','matches':aisle,'reason':'terminal_lag'}
    proofs=rows(conn,"SELECT * FROM releases WHERE node=? AND epoch=? AND state='serving'",(node,panel['epoch']))
    valid={(x['fragment'],x['fragment_version'],x['label_version']) for x in proofs}
    selected=[{'label':x['label'],'title':x['title'],'fragment':x['fragment'],'score':x['score']} for x in rank(conn,node,term,language) if (x['fragment'],x['version'],x['label_version']) in valid]
    if not selected:
        return {'mode':'aisle_map','matches':aisle,'reason':'term_unpublished'}
    return {'mode':'keyword','matches':selected[:15],'reason':'live_release'}


def expire(conn):
    conn.execute("""
        UPDATE releases SET state='stale' WHERE state='serving' AND EXISTS (
          SELECT 1 FROM fragments f JOIN labels l USING(label) JOIN nodes n USING(node)
          WHERE f.fragment=releases.fragment AND (f.state!='approved' OR l.state!='readable'
          OR n.state!='available' OR n.epoch!=releases.epoch OR l.version!=releases.label_version OR f.version!=releases.fragment_version))
    """)
