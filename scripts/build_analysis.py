
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis_common import (PAINS, PRODUCTS, MOTIVES, CONSUMER, OFFICIAL, read_csv,
                             write_csv, sha256, number, high, load_definitions, source_index,
                             validate_join, pair_stats, interaction_graph_rows, pain_long,
                             stratified_sample)
import networkx as nx

INPUTS = ['03_jev_labeled/notes_jev_clean_labeled.csv',
          '03_jev_labeled/comments_jev_clean_labeled.csv',
          '02_preclean/notes_official_accounts.csv', '03_jev_labeled/jev_labeler.py']


def make_comments(rows, index):
    output = []
    comment_ids = {r['评论ID'] for r in rows}
    for r in rows:
        product, motive = r['product_choice'], r['motivation_choice']
        row = {'评论ID': r['评论ID'], '笔记ID': r['笔记ID'],
               '评论人ID': r['评论人ID'], '作者ID': r['作者ID'],
               '父评论ID': r['父评论ID'],
               '父评论在分析样本内': int(r['父评论ID'] in comment_ids),
               '产品': PRODUCTS[product], '产品代码': product, '动机': MOTIVES[motive], '动机代码': motive,
               '来源': index[r['笔记ID']][1], '高把握度样本': high(r),
               '评论层级': r['评论层级'], '评论点赞数': float(r['评论点赞数'] or 0),
               '情感': number(r, 'sentiment_score'), '意愿': number(r, 'repurchase_score'),
               '信息充分度': number(r, 'info_sufficiency_score'),
               '情感置信度': number(r, 'sentiment_conf'), '意愿置信度': number(r, 'repurchase_conf'),
               '产品置信度': number(r, 'product_conf'), '动机置信度': number(r, 'motivation_conf'),
               '信息充分度置信度': number(r, 'info_sufficiency_conf')}
        for key in PAINS:
            row[key + '_概率'] = number(r, key + '_prob')
            row[key + '_命中'] = int(row[key + '_概率'] >= 0.5)
        output.append(row)
    return output


def make_notes(rows, comments):
    counts = Counter(r['笔记ID'] for r in comments)
    output = []
    for r in rows:
        row = {'笔记ID': r['笔记ID'], '作者ID': r['作者ID'],
               '产品': PRODUCTS[r['main_product_choice']], '产品代码': r['main_product_choice'],
               '动机': MOTIVES[r['driver_choice']], '动机代码': r['driver_choice'],
               '来源': CONSUMER, '高把握度样本': high(r), '体裁代码': r['post_type_choice'],
               '笔记点赞数': float(r['笔记点赞数'] or 0), '保留分析评论数': counts[r['笔记ID']],
               '情感': number(r, 'sentiment_score'), '情感置信度': number(r, 'sentiment_conf'),
               '信息充分度': number(r, 'info_sufficiency_score'),
               '信息充分度置信度': number(r, 'info_sufficiency_conf'),
               '产品置信度': number(r, 'main_product_conf'), '动机置信度': number(r, 'driver_conf')}
        for key in ('note_pro_taste', 'note_pro_ip', 'note_pain_taste', 'note_pain_health', 'note_pain_ops'):
            row[key + '_概率'] = number(r, key + '_prob')
            row[key + '_命中'] = int(row[key + '_概率'] >= 0.5)
        output.append(row)
    return output


def summary_tables(comments):
    pain_summary, motive_summary = [], []
    
    for source in ('全部来源', CONSUMER, OFFICIAL):
        for confidence in ('全部样本', '仅高把握度'):
            selected = [r for r in comments if (source == '全部来源' or r['来源'] == source)
                        and (confidence == '全部样本' or r['高把握度样本'])]
            for product in sorted({r['产品代码'] for r in comments}):
                group = [r for r in selected if r['产品代码'] == product]
                n = len(group)
                for pain, label in PAINS.items():
                    hit = sum(r[pain + '_命中'] for r in group)
                    pain_summary.append({'来源切片': source, '把握度切片': confidence,
                                         '产品代码': product, '产品': PRODUCTS[product], '痛点代码': pain,
                                         '痛点': label, '命中评论数': hit, '分母评论数': n,
                                         '命中率': hit / n if n else '', '小样本提示': 'n<30，谨慎解读' if n < 30 else ''})
                for motive in ('taste', 'ip_merch', 'promo_price', 'unspecified'):
                    group_m = [r for r in group if r['动机代码'] == motive]
                    m = len(group_m)
                    motive_summary.append({'来源切片': source, '把握度切片': confidence,
                                           '产品代码': product, '产品': PRODUCTS[product], '动机代码': motive,
                                           '动机': MOTIVES[motive], '评论数': m, '产品分母评论数': n,
                                           '产品内动机占比': m / n if n else '',
                                           '平均意愿': sum(r['意愿'] for r in group_m) / m if m else '',
                                           '平均情感': sum(r['情感'] for r in group_m) / m if m else '',
                                           '小样本提示': 'n<30，谨慎解读' if m < 30 else ''})
    return pain_summary, motive_summary


def graph_outputs(directory, raw_comments):
    counts, all_edges, n = pair_stats(raw_comments)
    graph = nx.Graph(name='Pain co-occurrence; comment unit; threshold >= 0.5')
    for key in PAINS:
        graph.add_node(key, label=PAINS[key], Hits=counts[key], Rate=counts[key] / n)
    
    pain_edges = [e | {'Distance': 1 / e['Weight']} for e in all_edges if e['Weight']]
    for edge in pain_edges:
        graph.add_edge(edge['Source'], edge['Target'], weight=edge['Weight'],
                       **{k: edge[k] for k in ('Jaccard', 'CommonNotesSameComment', 'Units', 'Distance')})
    between = nx.betweenness_centrality(graph, weight='Distance', normalized=True)
    cluster = nx.clustering(graph, weight=None)
    nodes = []
    for i, key in enumerate(PAINS):
        attrs = graph.nodes[key]
        attrs.update(Degree=graph.degree(key), Strength=graph.degree(key, weight='weight'),
                     Betweenness=between[key], Clustering=cluster[key],
                     viz={'position': {'x': 400 * math.cos(i * 2 * math.pi / 9),
                                        'y': 400 * math.sin(i * 2 * math.pi / 9), 'z': 0.0},
                          'size': 12 + 28 * math.sqrt(counts[key] / max(counts.values())),
                          'color': {'r': 45 + i * 18, 'g': 110, 'b': 170, 'a': 1.0}})
        nodes.append({'Id': key, 'Label': PAINS[key], **{k: v for k, v in attrs.items() if k not in ('viz', 'label')}})
    write_csv(directory / 'pain_nodes.csv', nodes)
    write_csv(directory / 'pain_edges.csv', pain_edges)
    nx.write_gexf(graph, directory / 'pain_network.gexf', encoding='utf-8')
    edges = interaction_graph_rows(raw_comments)
    directed = nx.DiGraph(name='Commenter to note author; no loops; aggregate comment counts')
    for e in edges:
        directed.add_edge(e['Source'], e['Target'], weight=e['Weight'], UniqueNotes=e['UniqueNotes'],
                          OfficialSourceComments=e['OfficialSourceComments'])
    commenters = {r['评论人ID'] for r in raw_comments}
    authors = {r['作者ID'] for r in raw_comments}
    inode = []
    for i, key in enumerate(sorted(directed)):
        role = '评论人与作者' if key in commenters & authors else '笔记作者' if key in authors else '评论人'
        attrs = {'label': key, 'Role': role, 'InDegree': directed.in_degree(key),
                 'OutDegree': directed.out_degree(key), 'InStrength': directed.in_degree(key, weight='weight'),
                 'OutStrength': directed.out_degree(key, weight='weight')}
        inode.append({'Id': key, 'Label': key, **{k: v for k, v in attrs.items() if k != 'label'}})
        attrs['viz'] = {'position': {'x': float((i % 50) * 25), 'y': float((i // 50) * 25), 'z': 0.0},
                        'size': 3 + math.log1p(attrs['InStrength'] + attrs['OutStrength']) * 3,
                        'color': {'r': 210 if key in authors else 50, 'g': 120, 'b': 100 if key in authors else 190, 'a': 1.0}}
        directed.nodes[key].update(attrs)
    write_csv(directory / 'interaction_nodes.csv', inode)
    write_csv(directory / 'interaction_edges.csv', edges)
    nx.write_gexf(directed, directory / 'interaction_network.gexf', encoding='utf-8')
    stats = {'metric_source': 'Python NetworkX ' + nx.__version__ + '; NOT Gephi-computed',
             'pain': {'nodes': graph.number_of_nodes(), 'positive_edges': graph.number_of_edges(),
                      'comment_units': n, 'density': nx.density(graph), 'components': nx.number_connected_components(graph),
                      'weighted_clustering_used': False, 'betweenness_distance': '1 / co-occurrence count',
                      'edge_weight_sum': sum(e['Weight'] for e in all_edges)},
             'interaction': {'nodes': directed.number_of_nodes(), 'edges': directed.number_of_edges(),
                             'weight_sum': sum(e['Weight'] for e in edges), 'self_loops': nx.number_of_selfloops(directed),
                             'density': nx.density(directed), 'weak_components': nx.number_weakly_connected_components(directed),
                             'strong_components': nx.number_strongly_connected_components(directed),
                             'reciprocity': nx.reciprocity(directed)},
             'layout': 'Deterministic circular pain coordinates / grid interaction coordinates; not a Gephi layout result'}
    (directory / 'network_statistics.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    return stats, all_edges


def sensitivity(directory, comments):
    rows, node_rows = [], []
    _, baseline, _ = pair_stats(comments)
    base_top = {(e['Source'], e['Target']) for e in sorted(baseline, key=lambda e: (-e['Weight'], e['Source'], e['Target']))[:5]}
    stability = []
    for threshold in (0.4, 0.5, 0.6):
        for mode in ('all_comments', 'high_conf_comments', 'per_note_OR', 'consumer_source_comments'):
            selected = [r for r in comments if (mode != 'high_conf_comments' or high(r))
                        and (mode != 'consumer_source_comments' or r['来源'] == CONSUMER)]
            counts, edges, units = pair_stats(selected, threshold, mode == 'per_note_OR')
            top = {(e['Source'], e['Target']) for e in sorted(edges, key=lambda e: (-e['Weight'], e['Source'], e['Target']))[:5]}
            stability.append({'阈值': threshold, '口径': mode, '评论数': len(selected), '分母单位数': units,
                              '正权重边数': sum(e['Weight'] > 0 for e in edges),
                              '与基线前五边重合数': len(top & base_top), '基线前五边数': 5})
            for edge in edges:
                rows.append({'阈值': threshold, '口径': mode, **edge,
                             'JointRate': edge['Weight'] / units if units else 0})
            for pain in PAINS:
                node_rows.append({'阈值': threshold, '口径': mode, '痛点代码': pain, '痛点': PAINS[pain],
                                  '命中单位数': counts[pain], '分母单位数': units,
                                  '命中率': counts[pain] / units if units else 0})
    write_csv(directory / 'sensitivity_edges.csv', rows)
    write_csv(directory / 'sensitivity_nodes.csv', node_rows)
    write_csv(directory / 'sensitivity_stability.csv', stability)
    return stability


def review_sample(directory, notes, comments, official):
    result = []
    for kind, selected, id_key, product_key, motive_key in (
        ('评论', stratified_sample(comments, 100, lambda r: (r['来源'], high(r), r['product_choice']), '评论ID'), '评论ID', 'product_choice', 'motivation_choice'),
        ('笔记', stratified_sample(notes, 30, lambda r: (high(r), r['main_product_choice']), '笔记ID'), '笔记ID', 'main_product_choice', 'driver_choice')):
        for r in selected:
            text = r['评论内容'] if kind == '评论' else r['笔记正文']
            result.append({'记录类型': kind, '记录ID': r[id_key], '评论ID': r.get('评论ID', ''),
                           '评论人ID': r.get('评论人ID', ''), '作者ID': r['作者ID'],
                           '父评论ID': r.get('父评论ID', ''),
                           '笔记ID': r['笔记ID'], '来源': r.get('来源', CONSUMER),
                           '高把握度样本': high(r), '产品': PRODUCTS[r[product_key]], '动机': MOTIVES[r[motive_key]],
                           '抽样层': str((r.get('来源', CONSUMER), high(r), r[product_key])),
                           '原文': text, '笔记标题': r['笔记标题'], '审核状态': '待独立人工复核（确定性分层抽样）'})
    assert Counter(r['记录类型'] for r in result) == {'评论': 100, '笔记': 30}
    write_csv(directory / 'review_sample.csv', result)


def dictionary_rows(tables, definitions):
    specific = {
        '评论ID': '原始字符串；评论唯一键，长表中每个评论恰好9行',
        '笔记ID': '原始字符串；评论→notes_analysis为多对一，但官方来源无UGC标签笔记行，见note_source_index',
        '作者ID': '原始作者ID字符串',
        '评论人ID': '原始评论人ID字符串',
        '父评论ID': '可引用未纳入2096条样本的父评论；不可假设全量可关联',
        '来源': '消费者笔记来源 / 官方或门店笔记来源；指所属笔记，不是评论人身份',
        '产品': '评论与笔记类别不同；评论橙巧包含Gelato，不与笔记甜品类别强行合并',
        '动机': '模型推断的主要动机，不是用户自报购买原因',
        '高把握度样本': '整数0/1；评论=信息充分度>=1且情感置信度>=.55；笔记=信息充分度>=.8且动机置信度>=.55；不是人工核验',
        '情感': '连续模型分数0强负/1偏负/2中性或混合/3偏正/4强正；保留原值用于分布',
        '意愿': '连续模型分数0抗拒/1观望或一般/2积极尝试或复购；不是购买记录或真实复购',
        '平均意愿': '单元格评论连续意愿分数均值；不是转化率或真实复购率',
        '信息充分度': '连续模型分数0信息不足/1基本充分/2充分',
        '痛点命中': '整数0/1；痛点概率>=0.5。单表热图SUM([痛点命中])/COUNT([评论ID])；必须放产品与痛点维度',
        '分母行': '每条评论×痛点为1；按产品×痛点SUM分母行或COUNT评论ID；source/high筛选同时作用分子分母',
        '痛点概率': '模型noul true概率0–1；不是医学诊断/真实事件确认',
        '小样本提示': 'n<30谨慎解读；描述性样本不可外推总体',
        '来源切片': '互斥来源加一个全部来源合计；筛选单个切片，禁止叠加全部与明细',
        '把握度切片': '全部样本/仅高把握度两组有重叠；筛选单个切片，禁止跨切片相加',
    }
    rows = []
    for filename, data in tables.items():
        for key in data[0]:
            example = next((r[key] for r in data if r[key] != ''), '')
            description = specific.get(key, '按字段字面含义；计数为整数，比例0–1，空值表示分母为0')
            if key.endswith('置信度'):
                description = '原标签模型置信度0–1；并非人工准确率'
            for pain in PAINS:
                if key == pain + '_概率':
                    description = definitions['COMMENT_QUESTIONS'][pain]['instructions'] + '；原noul true概率0–1'
                if key == pain + '_命中':
                    description = PAINS[pain] + '，概率>=0.5为1，否则0'
            for note_key, question in definitions['NOTE_QUESTIONS'].items():
                if key == note_key + '_概率':
                    description = question['instructions'] + '；原noul true概率0–1'
                if key == note_key + '_命中':
                    description = question['instructions'] + '；概率>=0.5为1'
            rows.append({'数据表': filename, '字段': key, '类型': '数字' if isinstance(example, (int, float)) else '字符串',
                         '定义或口径': description, '示例': str(example)})
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent)
    root = parser.parse_args().root.resolve()
    geo, tab = root / '04_gephi', root / '05_tableau'
    geo.mkdir(exist_ok=True)
    tab.mkdir(exist_ok=True)
    before = {p: sha256(root / p) for p in INPUTS}
    definitions = load_definitions(root / INPUTS[3])
    notes, raw_comments, official = [read_csv(root / p) for p in INPUTS[:3]]
    index = source_index(notes, official)
    validate_join(raw_comments, index)
    assert len(notes) == 442 and len(raw_comments) == 2096
    assert len({r['笔记ID'] for r in notes}) == 442
    assert sum(index[r['笔记ID']][1] == OFFICIAL for r in raw_comments) == 280
    for r in raw_comments:
        r['来源'] = index[r['笔记ID']][1]
        for key in PAINS:
            assert 0 <= number(r, key + '_prob') <= 1
        assert 0 <= number(r, 'sentiment_score') <= 4
        assert 0 <= number(r, 'repurchase_score') <= 2
        assert high(r) == int(number(r, 'info_sufficiency_score') >= 1 and number(r, 'sentiment_conf') >= .55)
    for r in notes:
        assert high(r) == int(number(r, 'info_sufficiency_score') >= .8 and number(r, 'driver_conf') >= .55)
    comments = make_comments(raw_comments, index)
    analyzed_notes = make_notes(notes, comments)
    long = list(pain_long(comments))
    assert len(long) == 18864
    assert all(v == 9 for v in Counter(r['评论ID'] for r in long).values())
    assert len({r['评论ID'] for r in comments}) == 2096
    source_table = [{'笔记ID': key, '作者ID': r['作者ID'],
                     '来源': source, '是否有UGC标签': int(source == CONSUMER),
                     '保留分析评论数': sum(c['笔记ID'] == key for c in raw_comments)}
                    for key, (r, source) in index.items()]
    ps, ms = summary_tables(comments)
    tables = {'notes_analysis.csv': analyzed_notes, 'comments_analysis.csv': comments,
              'comments_pain_long.csv': long, 'note_source_index.csv': source_table,
              'product_pain_summary.csv': ps, 'motivation_product_summary.csv': ms}
    for filename, data in tables.items():
        write_csv(tab / filename, data)
    write_csv(tab / 'data_dictionary.csv', dictionary_rows(tables, definitions))
    stats, pairs = graph_outputs(geo, raw_comments)
    stability = sensitivity(geo, raw_comments)
    review_sample(geo, notes, raw_comments, official)
    
    findings = []
    overall = Counter(pain for r in comments for pain in PAINS if r[pain + '_命中'])
    for pain, count in overall.most_common(3):
        findings.append(f'{PAINS[pain]}：{count}/2096条评论（{count/2096:.2%}）达到0.5阈值。')
    for product in ('yunman', 'chengqiao', 'heisenlin'):
        selected = [r for r in comments if r['产品代码'] == product]
        count_p = Counter({pain: sum(r[pain + '_命中'] for r in selected) for pain in PAINS})
        pain, count = count_p.most_common(1)[0]
        findings.append(f'{PRODUCTS[product]}最常见痛点为{PAINS[pain]}：{count}/{len(selected)}条（{count/len(selected):.2%}）。')
    for e in sorted(pairs, key=lambda e: (-e['Weight'], e['Source'], e['Target']))[:3]:
        findings.append(f'{PAINS[e["Source"]]}×{PAINS[e["Target"]]}同评论共现：{e["Weight"]}/2096；Jaccard={e["Jaccard"]:.4f}；涉及{e["CommonNotesSameComment"]}篇共同笔记。')
    for mode, label in (('high_conf_comments', '高把握度评论'), ('per_note_OR', '每笔记OR')):
        item = next(s for s in stability if s['阈值'] == .5 and s['口径'] == mode)
        findings.append(f'阈值0.5，{label}与全部评论基线前五共现边重合{item["与基线前五边重合数"]}/5；分母{item["分母单位数"]}。按笔记聚合改变分析单位，不能笼统宣称排名完全稳健。')
    instructions = '''口径与使用限制
1. notes_analysis仅442篇通过标签清洗的消费者笔记；评论2096条，其中官方或门店笔记来源280条、消费者笔记来源1816条。note_source_index含442+72=514个笔记索引，用于完整评论关联，官方来源没有伪造的UGC标签。
2. 所有评论、笔记、评论人、作者及父评论ID保留源文件原始字符串，包含父评论ID的0或空值，不生成反向映射。
3. 标签定义通过AST字面量读取03 labeler，绝不导入或执行。9痛点为noul true概率>=0.5；不是疾病诊断或核实事件。情感连续0–4，尝试或复购意愿连续0–2，不能称真实复购或购买转化。
4. 痛点网络单位为评论，Weight=同条评论两痛点同时命中数；Jaccard=共同命中/(A命中+B命中-共同命中)。CommonNotesSameComment=至少出现一条该共现评论的去重笔记数，不等于两痛点分别在同笔记不同评论出现。
5. 敏感性包含阈值0.4/0.5/0.6×全部评论/仅高把握度/每笔记OR/仅消费者来源。per_note_OR先在每笔记聚合所有评论的痛点并集，再共现；允许A和B来自不同评论，会产生同评论网络不存在的新边，是跨评论的笔记内共现替代口径，不是同一评论共现的稳健复现。分母268个实际有评论笔记，不是442。不同口径分母不能混用。所有36个痛点对含零值输出以便比较；前五边重合使用权重降序和ID字典序打破并列，仅描述排名，不宣称因果或统计显著。
6. 互动网络commenter→所属笔记author，有向聚合每对用户评论数，无自环；不代表回复树、社交关注或真实关系。Python指标明确来自NetworkX，布局为确定性圆形/网格初始坐标，未声称Gephi计算/社区发现已完成。痛点degree为正边邻居数、strength为共现权重之和；betweenness使用1/weight距离且归一化，clustering无权。
7. Tableau热图直接单数据源comments_pain_long：行=产品，列=痛点，颜色=SUM([痛点命中])/COUNT([评论ID])，来源与高把握度样本作普通筛选。每评论每痛点恰一行，分母包含未命中评论。不可在不含痛点维度时把九倍长表当评论计数；不可只过滤痛点命中=1后再算比例；不使用跨表FIXED分母。
8. 连续意愿/情感分布用comments_analysis，一评论一行；笔记分布用notes_analysis。summary按来源切片与把握度切片预计算，各筛选单个切片；全部与明细重叠禁止叠加。动机占比为该产品中该动机评论数/该产品全部评论数；小样本n<30仅描述。样本经抓取、规则和模型筛选且评论嵌套在笔记中，不能外推总体、不能因果归因。
9. review_sample独立放04_gephi而非Tableau：100评论按来源×高把握度×产品、30消费者笔记按高把握度×产品分层，最大余数比例分配，层内SHA256排序确定性抽样。保留原始ID和评论内容或笔记正文，未完成独立人工审核，不能声称已审核准确率。
'''
    (geo / 'insights_and_methods.txt').write_text(instructions + '\n实际描述性洞察\n' + '\n'.join(findings) + '\n', encoding='utf-8')
    
    exported = {}
    for folder in (geo, tab):
        for path in sorted(folder.glob('*.csv')):
            data = read_csv(path)
            assert path.read_bytes().startswith(b'\xef\xbb\xbf')
            assert data and all(None not in r for r in data)
            exported[str(path.relative_to(root))] = {'rows': len(data), 'sha256': sha256(path)}
    for name in ('pain_network.gexf', 'interaction_network.gexf'):
        graph = nx.read_gexf(geo / name)
        assert graph.number_of_nodes() > 0 and nx.number_of_selfloops(graph) == 0
    after = {p: sha256(root / p) for p in INPUTS}
    assert before == after, 'Input file changed during build'
    manifest = {'input_sha256_before': before, 'input_sha256_after': after,
                'inputs_unchanged': before == after, 'python': sys.version,
                'assertions': {'notes': 442, 'comments': 2096, 'official_source_comments': 280,
                               'consumer_source_comments': 1816, 'long_rows': 18864,
                               'comment_notes': len({r['笔记ID'] for r in raw_comments}),
                               'high_conf_comments': sum(high(r) for r in raw_comments),
                               'high_conf_notes': sum(high(r) for r in notes),
                               'no_orphan_notes': True, 'authors_match': True, 'csv_bom_shape_pass': True,
                               'gexf_roundtrip_pass': True}, 'csv_outputs': exported}
    (geo / 'quality_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'quality': manifest['assertions'], 'network': stats, 'findings': findings}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
