
from __future__ import annotations

import ast
import csv
import hashlib
import itertools
import math
from collections import Counter, defaultdict
from pathlib import Path

PAINS = {
    'p_sweet_greasy': '甜腻糊嘴', 'p_bitter_weird': '苦涩怪味',
    'p_bland_watery': '寡淡无味', 'p_insomnia': '失眠心悸',
    'p_stomach': '肠胃不适', 'p_calorie': '热量焦虑', 'p_price': '价格嫌贵',
    'p_merch_scarce': '周边断货或规则坑', 'p_service_bad': '门店体验差',
}
PRODUCTS = {'yunman': '云漫可可', 'chengqiao': '橙巧可可（评论含Gelato）',
            'heisenlin': '可可黑森林', 'series_general': '可可系列整体或多款',
            'merch_pack': '联名周边或包材', 'other_drink': '其他饮品或品牌',
            'non_product_or_store': '非产品或门店', 'all_series': '可可系列多款或未指明',
            'merch_only': '联名周边为主', 'gelato_cake': 'Gelato或蛋糕'}
MOTIVES = {'taste': '口味品质', 'ip_merch': 'IP周边', 'promo_price': '价格优惠',
           'unspecified': '未指明', 'taste_driven': '口味驱动', 'ip_driven': 'IP驱动',
           'dual_driven': '口味与IP双重驱动', 'promo_driven': '优惠驱动', 'other': '其他或不明显'}
CONSUMER = '消费者笔记来源'
OFFICIAL = '官方或门店笔记来源'


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))  


def write_csv(path, rows, fields=None):
    rows = list(rows)
    fields = fields or (list(rows[0]) if rows else [])
    with Path(path).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='raise')
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()



def number(row, key):
    value = float(row[key])
    if not math.isfinite(value):
        raise ValueError('Non-finite numeric field: ' + key)
    return value


def high(row):
    if row['高把握度样本'] not in ('True', 'False'):
        raise ValueError('Unexpected confidence flag')
    return int(row['高把握度样本'] == 'True')


def load_definitions(path):

    tree = ast.parse(Path(path).read_text(encoding='utf-8-sig'))
    result = {}
    for statement in tree.body:
        if isinstance(statement, ast.Assign):
            for target in statement.targets:
                if isinstance(target, ast.Name) and target.id in ('NOTE_QUESTIONS', 'COMMENT_QUESTIONS'):
                    result[target.id] = ast.literal_eval(statement.value)
    if len(result) != 2:
        raise ValueError('Missing question definitions')
    if {k for k in result['COMMENT_QUESTIONS'] if k.startswith('p_')} != set(PAINS):
        raise ValueError('Pain schema changed')
    return result


def source_index(notes, official):
    result = {}
    for rows, source in ((notes, CONSUMER), (official, OFFICIAL)):
        for row in rows:
            key = row['笔记ID']
            if key in result:
                raise ValueError('Duplicate or overlapping note key')
            result[key] = (row, source)
    return result


def validate_join(comments, index):
    if len({r['评论ID'] for r in comments}) != len(comments):
        raise ValueError('Duplicate comment ID')
    for row in comments:
        if row['笔记ID'] not in index:
            raise ValueError('Orphan note reference')
        if row['作者ID'] != index[row['笔记ID']][0]['作者ID']:
            raise ValueError('Author mismatch')


def pain_sets(rows, threshold=0.5, per_note=False):

    if per_note:
        grouped = defaultdict(set)
        for row in rows:
            grouped[row['笔记ID']].update(k for k in PAINS if number(row, k + '_prob') >= threshold)
        return list(grouped.values())
    return [{k for k in PAINS if number(row, k + '_prob') >= threshold} for row in rows]


def pair_stats(rows, threshold=0.5, per_note=False):
    sets = pain_sets(rows, threshold, per_note)
    counts = Counter(p for hit in sets for p in hit)
    pairs = Counter(pair for hit in sets for pair in itertools.combinations(sorted(hit), 2))
    common_notes = defaultdict(set)
    for row, hit in zip(rows, pain_sets(rows, threshold)):
        for pair in itertools.combinations(sorted(hit), 2):
            common_notes[pair].add(row['笔记ID'])
    edges = []
    for a, b in itertools.combinations(sorted(PAINS), 2):
        joint = pairs[a, b]
        union = counts[a] + counts[b] - joint
        edges.append({'Source': a, 'Target': b, 'Type': 'Undirected', 'Weight': joint,
                      'Jaccard': joint / union if union else 0.0,
                      'CommonNotesSameComment': len(common_notes[a, b]),
                      'SourceHits': counts[a], 'TargetHits': counts[b], 'Units': len(sets)})
    return counts, edges, len(sets)


def interaction_graph_rows(comments):
    aggregate = defaultdict(list)
    for row in comments:
        a, b = row['评论人ID'], row['作者ID']
        if a != b:
            aggregate[a, b].append(row)
    edges = []
    for (a, b), rows in sorted(aggregate.items()):
        edges.append({'Source': a, 'Target': b, 'Type': 'Directed', 'Weight': len(rows),
                      'UniqueNotes': len({r['笔记ID'] for r in rows}),
                      'OfficialSourceComments': sum(r['来源'] == OFFICIAL for r in rows)})
    return edges


def pain_long(comments):
    for row in comments:
        for key, label in PAINS.items():
            yield {k: row[k] for k in ('评论ID', '笔记ID', '产品', '产品代码', '动机', '动机代码',
                                       '来源', '高把握度样本', '产品置信度', '动机置信度', '情感置信度')} | {
                '痛点': label, '痛点代码': key, '痛点概率': row[key + '_概率'],
                '痛点命中': row[key + '_命中'], '分母行': 1, '阈值': 0.5}


def stratified_sample(rows, size, stratum, id_key):

    groups = defaultdict(list)
    for row in rows:
        groups[stratum(row)].append(row)
    if size > len(rows):
        raise ValueError('Sample larger than population')
    quotas = {k: size * len(v) / len(rows) for k, v in groups.items()}
    allocated = {k: int(v) for k, v in quotas.items()}
    for k in sorted(groups, key=lambda k: (-(quotas[k] - allocated[k]), str(k)))[:size - sum(allocated.values())]:
        allocated[k] += 1
    sampled = []
    for key in sorted(groups, key=str):
        sampled.extend(sorted(groups[key], key=lambda r: hashlib.sha256(r[id_key].encode()).hexdigest())[:allocated[key]])
    return sampled

