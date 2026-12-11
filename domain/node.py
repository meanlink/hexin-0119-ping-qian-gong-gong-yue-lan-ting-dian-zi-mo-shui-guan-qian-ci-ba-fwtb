"""电子墨水控制点。"""
from domain.inputs import fail, integer, one, rows, text


def claim_node(conn, body, role):
    node = text(body, 'node')
    branch = text(body, 'branch')
    res_h = integer(body, 'res_h', 32,2048)
    res_w = integer(body, 'res_w', 32,2048)
    heartbeat = integer(body, 'heartbeat')


    row_id = conn.execute(
        'INSERT INTO nodes (node, branch, res_h, res_w, heartbeat) VALUES (?, ?, ?, ?, ?)',
        (node, branch, res_h, res_w, heartbeat,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT node, branch, res_h, res_w, heartbeat FROM nodes WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def node_record(conn, body, role):
    node = text(body, 'node')
    item = one(
        conn,
        'SELECT * FROM nodes WHERE node=?',
        (node,),
        'Unknown nodes reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def branch_nodes(conn, body, role):
    branch = text(body, 'branch')

    data = rows(
        conn,
        'SELECT node,heartbeat,epoch FROM nodes WHERE branch=? ORDER BY node  LIMIT 100',
        (branch,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def visible_widths(conn, body, role):
    branch = text(body, 'branch')
    threshold = integer(body, 'threshold', 32,2048)

    data = rows(
        conn,
        'SELECT node,res_w,res_h FROM nodes WHERE branch=? AND res_w>=? ORDER BY res_w,node  LIMIT 100',
        (branch, threshold,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def node_cadence(conn, body, role):
    at = integer(body, 'at')

    data = rows(
        conn,
        'SELECT node,branch,heartbeat FROM nodes WHERE heartbeat>=? ORDER BY heartbeat DESC,node  LIMIT 100',
        (at,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def suspended_nodes(conn, body, role):

    data = rows(
        conn,
        "SELECT node,branch,epoch FROM nodes WHERE state='suspended' ORDER BY branch,node  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def branch_sizes(conn, body, role):
    branch = text(body, 'branch')

    data = rows(
        conn,
        'SELECT branch,sum(res_h*res_w) pixels FROM nodes WHERE branch=? GROUP BY branch  LIMIT 100',
        (branch,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def display_sizes(conn, body, role):
    height = integer(body, 'height', 32,2048)
    width = integer(body, 'width', 32,2048)

    data = rows(
        conn,
        'SELECT node,res_h,res_w FROM nodes WHERE res_h>=? AND res_w>=? ORDER BY node  LIMIT 100',
        (height, width,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def suspend_node(conn, body, role):
    node = text(body, 'node')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM nodes WHERE node=?',
        (node,),
    )
    if previous['state'] != 'available':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['epoch'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE nodes SET state=?, epoch=epoch+1 WHERE node=?',
        ('suspended', node),
    )

    return dict(one(
        conn,
        'SELECT node, state, epoch FROM nodes WHERE node=?',
        (node,),
    ))




def heartbeat_node(conn,body,role):
    panel=node_record(conn,body,role)
    tick=integer(body,'heartbeat')
    if panel['state']!='available' or tick<=panel['heartbeat']:
        fail('Heartbeat does not advance an available node',code='heartbeat_rewind')
    conn.execute('UPDATE nodes SET heartbeat=? WHERE node=?',(tick,panel['node']))
    return node_record(conn,body,role)
