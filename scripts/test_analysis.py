
import ast
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis_common import (PAINS, CONSUMER, OFFICIAL, read_csv, sha256, load_definitions,
                             source_index, validate_join, pair_stats, interaction_graph_rows,
                             stratified_sample)
import networkx as nx

ROOT = Path(__file__).resolve().parent.parent


def fixture(cid, note, hits, commenter='u01', author='u02'):
    return {'评论ID': cid, '笔记ID': note, '评论人ID': commenter, '作者ID': author, '来源': CONSUMER,
            **{p + '_prob': str(hits.get(p, 0)) for p in PAINS}}


class PrimitiveTests(unittest.TestCase):
    def test_cooccurrence_jaccard_threshold_and_common_notes(self):
        a, b = 'p_sweet_greasy', 'p_bitter_weird'
        rows = [fixture('1', 'n1', {a: .5, b: .7}), fixture('2', 'n1', {a: .9, b: .8}),
                fixture('3', 'n2', {a: .5}), fixture('4', 'n3', {b: .9}), fixture('5', 'n4', {})]
        counts, edges, units = pair_stats(rows)
        e = next(e for e in edges if {e['Source'], e['Target']} == {a, b})
        self.assertEqual((counts[a], counts[b], e['Weight'], units), (3, 3, 2, 5))
        self.assertEqual(e['Jaccard'], .5)
        self.assertEqual(e['CommonNotesSameComment'], 1)
        self.assertEqual(len(edges), 36)
        self.assertEqual(pair_stats(rows, .6)[0][a], 1)

    def test_per_note_or_includes_different_comments(self):
        a, b = 'p_sweet_greasy', 'p_bitter_weird'
        rows = [fixture('1', 'n1', {a: 1}), fixture('2', 'n1', {b: 1})]
        e = next(e for e in pair_stats(rows, per_note=True)[1] if {e['Source'], e['Target']} == {a, b})
        self.assertEqual(e['Weight'], 1)
        self.assertEqual(e['Units'], 1)
        self.assertEqual(e['CommonNotesSameComment'], 0)
        self.assertEqual(sum(e['Weight'] for e in pair_stats(rows)[1]), 0)

    def test_interaction_direction_aggregation_and_no_loops(self):
        rows = [fixture('1', 'n1', {}), fixture('2', 'n2', {}), fixture('3', 'n3', {}, 'u02', 'u02')]
        edges = interaction_graph_rows(rows)
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0]['Source'], 'u01')
        self.assertEqual(edges[0]['Target'], 'u02')
        self.assertEqual((edges[0]['Weight'], edges[0]['UniqueNotes']), (2, 2))

    def test_join_failures(self):
        index = source_index([{'笔记ID': 'n1', '作者ID': 'u02'}], [])
        validate_join([fixture('1', 'n1', {})], index)
        for rows in ([fixture('1', 'missing', {})], [fixture('1', 'n1', {}, author='bad')],
                     [fixture('1', 'n1', {}), fixture('1', 'n1', {})]):
            with self.assertRaises(ValueError):
                validate_join(rows, index)
        with self.assertRaises(ValueError):
            source_index([{'笔记ID': 'n1'}], [{'笔记ID': 'n1'}])

    def test_sample_deterministic(self):
        rows = [{'id': str(i), 'g': str(i % 3)} for i in range(60)]
        first = stratified_sample(rows, 13, lambda r: r['g'], 'id')
        second = stratified_sample(list(reversed(rows)), 13, lambda r: r['g'], 'id')
        self.assertEqual(first, second)
        self.assertEqual(len({r['id'] for r in first}), 13)

    def test_ast_no_execution(self):
        definitions = load_definitions(ROOT / '03_jev_labeled/jev_labeler.py')
        self.assertEqual(len([k for k in definitions['COMMENT_QUESTIONS'] if k.startswith('p_')]), 9)
        self.assertEqual(len(definitions['COMMENT_QUESTIONS']['repurchase']['criteria']), 3)


class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.comments = read_csv(ROOT / '05_tableau/comments_analysis.csv')
        cls.long = read_csv(ROOT / '05_tableau/comments_pain_long.csv')
        cls.notes = read_csv(ROOT / '05_tableau/notes_analysis.csv')
        cls.raw = read_csv(ROOT / '03_jev_labeled/comments_jev_clean_labeled.csv')

    def test_counts_ids_and_relationships(self):
        self.assertEqual((len(self.notes), len(self.comments), len(self.long)), (442, 2096, 18864))
        self.assertEqual(sum(r['来源'] == OFFICIAL for r in self.comments), 280)
        self.assertEqual(sum(int(r['高把握度样本']) for r in self.comments), 1739)
        index = {r['笔记ID']: r for r in read_csv(ROOT / '05_tableau/note_source_index.csv')}
        self.assertEqual(len(index), 514)
        for row in self.comments:
            self.assertEqual(row['作者ID'], index[row['笔记ID']]['作者ID'])
            self.assertEqual(row['来源'], index[row['笔记ID']]['来源'])
        self.assertTrue(all(v == 9 for v in Counter(r['评论ID'] for r in self.long).values()))
        self.assertEqual(len({(r['评论ID'], r['痛点代码']) for r in self.long}), 18864)
        for raw, exported in zip(self.raw, self.comments):
            self.assertEqual(exported['评论ID'], raw['评论ID'])
            self.assertEqual(exported['笔记ID'], raw['笔记ID'])
            self.assertEqual(float(exported['意愿']), float(raw['repurchase_score']))
            self.assertEqual(float(exported['情感']), float(raw['sentiment_score']))

    def test_filtered_denominators_and_summary(self):
        summaries = read_csv(ROOT / '05_tableau/product_pain_summary.csv')
        for source in ('全部来源', CONSUMER, OFFICIAL):
            for high_only in (False, True):
                base = [r for r in self.comments if (source == '全部来源' or r['来源'] == source)
                        and (not high_only or r['高把握度样本'] == '1')]
                lng = [r for r in self.long if (source == '全部来源' or r['来源'] == source)
                       and (not high_only or r['高把握度样本'] == '1')]
                for product in {r['产品代码'] for r in self.comments}:
                    selected = [r for r in base if r['产品代码'] == product]
                    for pain in PAINS:
                        cells = [r for r in lng if r['产品代码'] == product and r['痛点代码'] == pain]
                        self.assertEqual(len(cells), len(selected))
                        numerator = sum(int(r['痛点命中']) for r in cells)
                        self.assertEqual(numerator, sum(int(r[pain + '_命中']) for r in selected))
                        s = next(r for r in summaries if r['来源切片'] == source and r['把握度切片'] == ('仅高把握度' if high_only else '全部样本') and r['产品代码'] == product and r['痛点代码'] == pain)
                        self.assertEqual(int(s['分母评论数']), len(cells))
                        self.assertEqual(int(s['命中评论数']), numerator)
                        if len(cells):
                            self.assertAlmostEqual(float(s['命中率']), numerator / len(cells))
                        self.assertEqual(bool(s['小样本提示']), len(cells) < 30)

    def test_motivation_product_summary(self):
        data = read_csv(ROOT / '05_tableau/motivation_product_summary.csv')
        for s in data:
            group = [r for r in self.comments if r['产品代码'] == s['产品代码']
                     and (s['来源切片'] == '全部来源' or r['来源'] == s['来源切片'])
                     and (s['把握度切片'] == '全部样本' or r['高把握度样本'] == '1')]
            motive = [r for r in group if r['动机代码'] == s['动机代码']]
            self.assertEqual((int(s['评论数']), int(s['产品分母评论数'])), (len(motive), len(group)))
            if motive:
                self.assertAlmostEqual(float(s['平均意愿']), sum(float(r['意愿']) for r in motive) / len(motive))
            self.assertEqual(bool(s['小样本提示']), len(motive) < 30)

    def test_graph_roundtrip_and_recomputed_edges(self):
        g = nx.read_gexf(ROOT / '04_gephi/pain_network.gexf')
        d = nx.read_gexf(ROOT / '04_gephi/interaction_network.gexf')
        self.assertEqual(g.number_of_nodes(), 9)
        self.assertFalse(g.is_directed())
        self.assertTrue(d.is_directed())
        self.assertEqual(nx.number_of_selfloops(d), 0)
        self.assertEqual(sum(float(e['weight']) for _, _, e in d.edges(data=True)), 2096)
        for edge in pair_stats(self.raw)[1]:
            if edge['Weight']:
                self.assertEqual(float(g[edge['Source']][edge['Target']]['weight']), edge['Weight'])
        self.assertTrue(all('viz' in attrs for _, attrs in g.nodes(data=True)))

    def test_gexf_matches_csv_metrics(self):
        for prefix in ('pain', 'interaction'):
            graph = nx.read_gexf(ROOT / '04_gephi' / f'{prefix}_network.gexf')
            nodes = read_csv(ROOT / '04_gephi' / f'{prefix}_nodes.csv')
            edges = read_csv(ROOT / '04_gephi' / f'{prefix}_edges.csv')
            self.assertEqual((len(nodes), len(edges)), (len(graph), graph.number_of_edges()))
            for row in nodes:
                attrs = graph.nodes[row['Id']]
                self.assertEqual(attrs['label'], row['Label'])
                for key, value in row.items():
                    if key not in ('Id', 'Label'):
                        self.assertEqual(str(attrs[key]), value)
            for row in edges:
                attrs = graph[row['Source']][row['Target']]
                self.assertEqual(float(attrs['weight']), float(row['Weight']))
                keys = ('Jaccard', 'CommonNotesSameComment', 'Units', 'Distance') if prefix == 'pain' else ('UniqueNotes', 'OfficialSourceComments')
                for key in keys:
                    self.assertAlmostEqual(float(attrs[key]), float(row[key]))

    def test_per_note_or_creates_pairs_absent_from_same_comment_network(self):
        pairs = read_csv(ROOT / '04_gephi/sensitivity_edges.csv')
        added = [r for r in pairs if r['阈值'] == '0.5' and r['口径'] == 'per_note_OR'
                 and int(r['Weight']) > 0 and int(r['CommonNotesSameComment']) == 0]
        self.assertEqual(len(added), 10)
        self.assertTrue(all(r['Units'] == '268' for r in added))

    def test_sensitivity_monotonicity(self):
        data = read_csv(ROOT / '04_gephi/sensitivity_nodes.csv')
        for mode in {r['口径'] for r in data}:
            for pain in PAINS:
                rows = sorted((r for r in data if r['口径'] == mode and r['痛点代码'] == pain), key=lambda r: float(r['阈值']))
                values = [int(r['命中单位数']) for r in rows]
                self.assertEqual(values, sorted(values, reverse=True))

    def test_manifest_hashes_and_review(self):
        manifest = json.loads((ROOT / '04_gephi/quality_manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['input_sha256_before'], manifest['input_sha256_after'])
        for file, digest in manifest['input_sha256_after'].items():
            self.assertEqual(sha256(ROOT / file), digest)
        for file, meta in manifest['csv_outputs'].items():
            self.assertEqual(sha256(ROOT / file), meta['sha256'])
            self.assertEqual(len(read_csv(ROOT / file)), meta['rows'])
        review = read_csv(ROOT / '04_gephi/review_sample.csv')
        self.assertEqual(Counter(r['记录类型'] for r in review), {'评论': 100, '笔记': 30})
        self.assertTrue(all('待独立人工复核' in r['审核状态'] for r in review))
        self.assertFalse((ROOT / '05_tableau/review_sample.csv').exists())


if __name__ == '__main__':
    unittest.main()
