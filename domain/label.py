"""馆签文字与物理架。"""
from domain.inputs import fail, integer, one, rows, text


def install_label(conn, body, role):
    label = text(body, 'label')
    node = text(body, 'node')
    title = text(body, 'title')
    aisle = text(body, 'aisle')
    width = integer(body, 'width', 1,2048)
    kiosk=one(conn,'SELECT * FROM nodes WHERE node=?',(node,))
    if width>kiosk['res_w'] or 8*len(title)>width or kiosk['state']!='available':
        fail('Text does not fit this live panel',code='glyph_overflow')

    row_id = conn.execute(
        'INSERT INTO labels (label, node, title, aisle, width) VALUES (?, ?, ?, ?, ?)',
        (label, node, title, aisle, width,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT label, node, title, aisle, width FROM labels WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def label_record(conn, body, role):
    label = text(body, 'label')
    item = one(
        conn,
        'SELECT * FROM labels WHERE label=?',
        (label,),
        'Unknown labels reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def aisle_labels(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        'SELECT label,title,aisle FROM labels WHERE node=? ORDER BY aisle,label  LIMIT 100',
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def operator_folio(conn, body, role):
    max_width = integer(body, 'max_width', 1,2048)

    data = rows(
        conn,
        'SELECT label,node,width,version FROM labels WHERE width<=? ORDER BY width,label  LIMIT 100',
        (max_width,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def exact_aisle(conn, body, role):
    node = text(body, 'node')
    aisle = text(body, 'aisle')

    data = rows(
        conn,
        'SELECT label,title,node FROM labels WHERE node=? AND aisle=? ORDER BY label  LIMIT 100',
        (node, aisle,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def title_prefix(conn, body, role):
    node = text(body, 'node')
    length = text(body, 'length')
    prefix = text(body, 'prefix')

    data = rows(
        conn,
        'SELECT label,title FROM labels WHERE node=? AND substr(lower(title),1,length(?))=lower(?) ORDER BY title  LIMIT 100',
        (node, length, prefix,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def labels_removed(conn, body, role):
    node = text(body, 'node')

    data = rows(
        conn,
        "SELECT label,aisle,version FROM labels WHERE node=? AND state='archived' ORDER BY label  LIMIT 100",
        (node,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def layout_gaps(conn, body, role):
    branch = text(body, 'branch')

    data = rows(
        conn,
        'SELECT n.node,n.res_w-l.width spare,l.label FROM nodes n JOIN labels l USING(node) WHERE n.branch=? ORDER BY spare,l.label  LIMIT 100',
        (branch,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def archive_label(conn, body, role):
    label = text(body, 'label')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM labels WHERE label=?',
        (label,),
    )
    if previous['state'] != 'readable':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['version'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE labels SET state=?, version=version+1 WHERE label=?',
        ('archived', label),
    )

    return dict(one(
        conn,
        'SELECT label, state, version FROM labels WHERE label=?',
        (label,),
    ))
