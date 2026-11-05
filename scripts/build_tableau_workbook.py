






from __future__ import annotations

import argparse
import copy
import csv
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

PRODUCTS = ("yunman", "chengqiao", "heisenlin")
SHEET_HEAT = "01 三饮品九痛点提及率"
SHEET_DIST = "02 动机与意愿分布"
DASHBOARD = "可可系列 评论痛点与意愿"
PAIN_FILE = "comments_pain_long.csv"
COMMENT_FILE = "comments_analysis.csv"
ROOT = Path(__file__).resolve().parents[1]


def node(parent, tag, text=None, **attrs):
    result = ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})
    if text is not None:
        result.text = str(text)
    return result


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        if not fields or len(fields) != len(set(fields)):
            raise ValueError(f"Missing or duplicate CSV headers: {path}")
        rows = list(reader)
    if not rows or any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"Empty or irregular CSV: {path}")
    return fields, rows


def number(row, key):
    value = float(row[key])
    if not math.isfinite(value):
        raise ValueError(f"Non-finite {key}")
    return value


def check_inputs(pain, comments):
    required = {"评论ID", "产品", "产品代码", "动机", "来源", "高把握度样本"}
    for rows, extra in ((pain, {"痛点", "痛点代码", "痛点命中"}),
                        (comments, {"意愿"})):
        missing = (required | extra) - rows[0].keys()
        if missing:
            raise ValueError(f"Required CSV columns missing: {sorted(missing)}")
        if any(row["高把握度样本"] not in ("0", "1") for row in rows):
            raise ValueError("高把握度样本 must be integer 0/1")
    ids = {r["评论ID"] for r in comments}
    comment_index = {r["评论ID"]: r for r in comments}
    if len(ids) != len(comments):
        raise ValueError("comments_analysis must have one row per comment")
    if any(not 0 <= number(r, "意愿") <= 2 for r in comments):
        raise ValueError("Willingness outside 0–2")
    if len({r["痛点代码"] for r in pain}) != 9:
        raise ValueError("Exactly nine pain codes required")
    pairs = set()
    groups = defaultdict(set)
    for row in pain:
        key = (row["评论ID"], row["痛点代码"])
        if key in pairs or row["评论ID"] not in ids:
            raise ValueError("Duplicated pain/comment pair or orphan comment")
        for field in ("产品", "产品代码", "动机", "来源", "高把握度样本"):
            if row[field] != comment_index[row["评论ID"]][field]:
                raise ValueError(f"Pain/comment metadata mismatch: {field}")
        pairs.add(key)
        groups[row["评论ID"]].add(row["痛点代码"])
        if number(row, "痛点命中") not in (0, 1):
            raise ValueError("痛点命中 must be 0/1, including non-hits")
    if set(groups) != ids or any(len(v) != 9 for v in groups.values()):
        raise ValueError("Each comment must have all nine pain rows, including non-hits")
    for code in PRODUCTS:
        if not any(r["产品代码"] == code for r in comments):
            raise ValueError(f"No observations for product {code}")
    return {code: next(r["产品"] for r in comments if r["产品代码"] == code) for code in PRODUCTS}


def column(parent, name, datatype="string", role="dimension", kind="nominal", formula=None, caption=None):
    attrs = {"name": f"[{name}]", "datatype": datatype, "role": role, "type": kind}
    if caption:
        attrs["caption"] = caption
    col = ET.SubElement(parent, "column", attrs)
    if formula is not None:
        node(col, "calculation", **{"class": "tableau", "formula": formula})
    return col


def datasource(parent, name, caption, filename, directory, fields, rows, kind):
    ds = node(parent, "datasource", name=name, caption=caption, inline="true", version="18.1")
    conn = node(ds, "connection", **{"class": "textscan", "directory": directory,
                "filename": filename, "password": "", "server": ""})
    relation = node(conn, "relation", name=filename, table=f"[{filename.replace('.', '#')}]", type="table")
    cols = node(relation, "columns", character_set="UTF-8", header="yes", locale="zh_CN", separator=",")
    numeric = {"高把握度样本", "产品置信度", "动机置信度", "情感置信度", "痛点概率", "痛点命中",
               "分母行", "阈值", "意愿", "情感"}
    integer = {"高把握度样本", "痛点命中", "分母行"}
    types = {}
    for ordinal, field in enumerate(fields):
        dtype = "integer" if field in integer else "real" if field in numeric else "string"
        types[field] = dtype
        node(cols, "column", datatype=dtype, name=field, ordinal=ordinal)
    node(ds, "aliases", enabled="yes")
    for field in fields:
        is_dimension = field not in numeric or field == "高把握度样本"
        c = column(ds, field, types[field], "dimension" if is_dimension else "measure",
                   "nominal" if is_dimension else "quantitative")
        if field == "痛点命中":
            c.set("default-format", "p0.0%")
    column(ds, "小样本提示", formula='IF COUNT([评论ID]) < 30 THEN "小样本 n<30，仅作探索" ELSE "n≥30，仍非随机样本" END')
    if kind == "distribution":
        column(ds, "意愿分箱", datatype="real", kind="ordinal",
               formula="IF [意愿] >= 2 THEN 1.9 ELSE ROUND(FLOOR([意愿] * 10) / 10, 1) END",
               caption="意愿分箱")
        column(ds, "面板样本量", datatype="integer", role="measure", kind="quantitative",
               formula="{ FIXED [产品], [动机] : COUNT([评论ID]) }")
        column(ds, "面板提示", formula='IF MIN([面板样本量]) < 30 THEN "面板小样本 n<30，仅作探索" ELSE "面板 n≥30，仍非随机样本" END')
    return ds


def instance(parent, field, derivation="None", kind="nominal"):
    prefix = {"None": "none", "Avg": "avg", "Count": "cnt", "Min": "min", "User": "usr"}[derivation]
    suffix = {"nominal": "nk", "ordinal": "ok", "quantitative": "qk"}[kind]
    name = f"[{prefix}:{field}:{suffix}]"
    node(parent, "column-instance", column=f"[{field}]", derivation=derivation, name=name, pivot="key", type=kind)
    return name


def categorical_filter(view, ds, reference, values, context=False):
    f = node(view, "filter", **{"class": "categorical", "column": f"[{ds}].{reference}"})
    if context:
        f.set("context", "true")
    group = node(f, "groupfilter", function="union", level=reference)
    for value in sorted(set(values), key=str):
        node(group, "groupfilter", function="member", level=reference, member=str(value) if isinstance(value, int) else '"' + value.replace('"', '\\"') + '"')


def worksheet(parent, name, ds, rows, products, heat):
    dsname = ds.get("name")
    sheet = node(parent, "worksheet", name=name)
    table = node(sheet, "table")
    view = node(table, "view")
    sources = node(view, "datasources")
    node(sources, "datasource", caption=ds.get("caption"), name=dsname)
    deps = node(view, "datasource-dependencies", datasource=dsname)
    for col in ds.findall("column"):
        deps.append(copy.deepcopy(col))
    refs = {}
    specs = [("产品", "None", "nominal"), ("产品代码", "None", "nominal"),
             ("来源", "None", "nominal"), ("高把握度样本", "None", "nominal"),
             ("评论ID", "Count", "quantitative"), ("小样本提示", "User", "nominal")]
    specs += [("痛点", "None", "nominal"), ("痛点命中", "Avg", "quantitative")] if heat else [
        ("动机", "None", "nominal"), ("意愿分箱", "None", "ordinal"),
        ("面板样本量", "Min", "quantitative"), ("面板提示", "User", "nominal")]
    for field, derivation, kind in specs:
        refs[field] = instance(deps, field, derivation, kind)
    categorical_filter(view, dsname, refs["产品代码"], PRODUCTS, context=not heat)
    categorical_filter(view, dsname, refs["来源"], [r["来源"] for r in rows], context=not heat)
    categorical_filter(view, dsname, refs["高把握度样本"], [0, 1], context=not heat)
    node(view, "aggregation", value="true")
    style = node(table, "style")
    rule = node(style, "style-rule", element="worksheet")
    
    node(rule, "format", attr="font-family", value="Noto Serif SC")
    node(rule, "format", attr="font-size", value="10")
    if heat:
        rule = node(style, "style-rule", element="mark")
        node(rule, "format", attr="mark-labels-show", value="true")
    panes = node(table, "panes")
    pane = node(panes, "pane", selection_relaxation_option="selection-relaxation-allow")
    pview = node(pane, "view")
    node(pview, "breakdown", value="auto")
    node(pane, "mark", **{"class": "Square" if heat else "Bar"})
    enc = node(pane, "encodings")
    qualify = lambda field: f"[{dsname}].{refs[field]}"
    if heat:
        node(enc, "color", column=qualify("痛点命中"))
        node(enc, "text", column=qualify("痛点命中"))
        node(enc, "tooltip", column=qualify("评论ID"))
        node(enc, "tooltip", column=qualify("小样本提示"))
        node(table, "rows", qualify("痛点"))
        node(table, "cols", qualify("产品"))
    else:
        node(enc, "color", column=qualify("产品"))
        node(enc, "tooltip", column=qualify("评论ID"))
        node(enc, "tooltip", column=qualify("面板样本量"))
        node(enc, "tooltip", column=qualify("面板提示"))
        node(table, "rows", f'({qualify("动机")} * {qualify("评论ID")})')
        node(table, "cols", f'({qualify("产品")} / {qualify("意愿分箱")})')
    node(sheet, "simple-id", uuid="{C18C53BA-9713-4A46-88ED-000000000001}" if heat else "{C18C53BA-9713-4A46-88ED-000000000002}")
    return refs


def dashboard(parent, comments):
    dash = node(parent, "dashboard", name=DASHBOARD)
    node(dash, "style")
    node(dash, "size", maxheight=1200, maxwidth=1500, minheight=1200, minwidth=1500)
    node(dash, "datasources")
    zones = node(dash, "zones")
    title = node(zones, "zone", **{"h": "8000", "id": "0", "type-v2": "text", "w": "100000", "x": "0", "y": "0"})
    formatted = node(title, "formatted-text")
    selected = [r for r in comments if r["产品代码"] in PRODUCTS]
    panel_counts = Counter((r["产品"], r["动机"]) for r in selected)
    small_count = sum(n < 30 for n in panel_counts.values())
    subtitle = (f"可可系列｜评论痛点与意愿分布（全样本三饮品n={len(selected)}；{small_count}/{len(panel_counts)}动机面板n<30）\n"
                "痛点色深=AVG(痛点命中)，分母含未提及评论；意愿按0.1分箱、柱高=评论数，非均值。末箱[1.9,2.0]。\n"
                "来源/高把握度筛选在各工作表右侧；面板当前n与小样本警示见悬浮提示。观察性评论样本不代表总体。")
    node(formatted, "run", subtitle, fontsize="11")
    for i, (name, y, h) in enumerate(((SHEET_HEAT, 8000, 36000), (SHEET_DIST, 44000, 56000)), 1):
        node(zones, "zone", **{"h": str(h), "id": str(i), "name": name, "w": "100000", "x": "0", "y": str(y)})
    node(dash, "devicelayouts")
    node(dash, "simple-id", uuid="{C18C53BA-9713-4A46-88ED-000000000003}")
    return dash


def windows(parent, refs):
    for name, ds, references in refs:
        window = node(parent, "window", **{"class": "worksheet", "name": name})
        cards = node(window, "cards")
        left = node(cards, "edge", name="left")
        strip = node(left, "strip", size="160")
        for card in ("pages", "filters", "marks"):
            node(strip, "card", type=card)
        top = node(cards, "edge", name="top")
        for card in ("columns", "rows", "title"):
            strip = node(top, "strip", size="2147483647")
            node(strip, "card", type=card)
        right = node(cards, "edge", name="right")
        strip = node(right, "strip", size="220")
        for field in ("来源", "高把握度样本"):
            node(strip, "card", type="filter", pane_specification_id="0", param=f"[{ds}].{references[field]}")


def build(directory, pain_fields, pain, comment_fields, comments, products):
    wb = ET.Element("workbook", {"original-version": "18.1", "source-build": "2024.2.2 (20242.24.0807.0327)",
                    "source-platform": "win", "version": "18.1", "xmlns:user": "http://www.tableausoftware.com/xml/user"})
    node(wb, "document-format-change-manifest")
    preferences = node(wb, "preferences")
    node(preferences, "preference", name="ui.encoding.shelf.height", value="24")
    node(preferences, "preference", name="ui.shelf.height", value="26")
    datasources = node(wb, "datasources")
    heat = datasource(datasources, "pain", "评论痛点", PAIN_FILE, directory, pain_fields, pain, "pain")
    dist = datasource(datasources, "comments", "评论连续意愿", COMMENT_FILE, directory, comment_fields, comments, "distribution")
    worksheets = node(wb, "worksheets")
    r1 = worksheet(worksheets, SHEET_HEAT, heat, pain, products, True)
    r2 = worksheet(worksheets, SHEET_DIST, dist, comments, products, False)
    windows(node(wb, "windows"), [(SHEET_HEAT, "pain", r1), (SHEET_DIST, "comments", r2)])
    ET.indent(wb, space="  ")
    return ET.tostring(wb, encoding="utf-8", xml_declaration=True)


def validate(xml_bytes):
    root = ET.fromstring(xml_bytes)
    assert len(root.findall("./worksheets/worksheet")) == 2
    assert len(root.findall("./dashboards/dashboard")) == 0
    for sheet in root.findall("./worksheets/worksheet"):
        dep = sheet.find("./table/view/datasource-dependencies")
        assert dep is not None
        assert len({n.get("name") for n in dep}) == len(list(dep)), "Duplicate column declarations"
        for inst in dep.findall("column-instance"):
            assert any(c.get("name") == inst.get("column") for c in dep.findall("column"))
        assert sheet.find("./table/rows").text and sheet.find("./table/cols").text


def attach_native_extracts(xml_bytes, native_package, expected_fields):

    root = ET.fromstring(xml_bytes)
    blobs = {}
    mappings = {}
    with ZipFile(native_package) as archive:
        workbooks = [name for name in archive.namelist() if name.lower().endswith('.twb')]
        if len(workbooks) != 1:
            raise ValueError('Native package must contain exactly one TWB')
        native = ET.fromstring(archive.read(workbooks[0]))
        manifest = root.find('document-format-change-manifest')
        manifest.clear()
        for feature in native.find('document-format-change-manifest'):
            manifest.append(copy.deepcopy(feature))
        native_sources = {}
        for source in native.findall('./datasources/datasource'):
            csv_connections = source.findall('./connection/named-connections/named-connection/connection')
            for connection in csv_connections:
                filename = connection.get('filename')
                if filename in expected_fields:
                    native_sources[filename] = source
        for generated in list(root.find('datasources')):
            old_name = generated.get('name')
            filename = PAIN_FILE if old_name == 'pain' else COMMENT_FILE
            if filename not in native_sources:
                raise ValueError(f'Native TWBX missing source {filename}; export both CSV data sources first')
            original = native_sources[filename]
            extract = original.find('extract')
            hyper = original.find('./extract/connection')
            if extract is None or hyper is None or hyper.get('class') != 'hyper' or extract.get('enabled') != 'true':
                raise ValueError(f'Native source {filename} must have enabled real Hyper extract')
            member = hyper.get('dbname', '').replace('\\', '/')
            
            if member not in archive.namelist() or not member.lower().endswith('.hyper'):
                raise ValueError(f'Hyper must be inside native ZIP, not external: {member}')
            records = original.findall('./extract/connection/metadata-records/metadata-record')
            actual_fields = {record.findtext('remote-name') for record in records if record.get('class') == 'column'}
            if actual_fields != set(expected_fields[filename]):
                raise ValueError(f'Native extract fields do not match current CSV: {filename}')
            copied = copy.deepcopy(original)
            copied.set('caption', generated.get('caption'))
            native_name = copied.get('name')
            mappings[old_name] = native_name
            target_member = 'Data/Extracts/' + Path(filename).stem + '.hyper'
            copied.find('./extract/connection').set('dbname', target_member)
            blobs[target_member] = archive.read(member)
            
            
            extract_position = list(copied).index(copied.find('extract'))
            for col in generated.findall('column'):
                previous = next((c for c in copied.findall('column') if c.get('name') == col.get('name')), None)
                if previous is not None:
                    copied.remove(previous)
                    extract_position -= 1
                copied.insert(extract_position, copy.deepcopy(col))
                extract_position += 1
            for connection in copied.findall('./connection/named-connections/named-connection/connection'):
                if connection.get('class') == 'textscan':
                    connection.set('directory', 'Data')
            parent = root.find('datasources')
            index = list(parent).index(generated)
            parent.remove(generated)
            parent.insert(index, copied)
        
        for element in root.iter():
            for attr, value in list(element.attrib.items()):
                if attr in ('datasource', 'name') and value in mappings:
                    element.set(attr, mappings[value])
                else:
                    for old, new in mappings.items():
                        value = value.replace(f'[{old}].', f'[{new}].')
                    element.set(attr, value)
            if element.text:
                for old, new in mappings.items():
                    element.text = element.text.replace(f'[{old}].', f'[{new}].')
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True), blobs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "05_tableau")
    parser.add_argument("--native-package", type=Path, required=True,
                        help="First export a local native TWBX containing BOTH current CSV sources and real Hyper extracts. Re-export after CSV changes.")
    parser.add_argument("--output", type=Path, default=ROOT / "05_tableau" / "cocoa_comments_dashboard.twbx")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    if output.suffix.lower() != ".twbx":
        parser.error("--output must end in .twbx")
    data_dir = args.data_dir.resolve()
    pf, pain = read_csv(data_dir / PAIN_FILE)
    cf, comments = read_csv(data_dir / COMMENT_FILE)
    products = check_inputs(pain, comments)
    packaged, extract_blobs = attach_native_extracts(
        build("Data", pf, pain, cf, comments, products), args.native_package.resolve(),
        {PAIN_FILE: pf, COMMENT_FILE: cf})
    
    
    validate(packaged)
    output.parent.mkdir(parents=True, exist_ok=True)
    twb = output.with_suffix(".twb")
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr(twb.name, packaged)
        for member, blob in extract_blobs.items():
            archive.writestr(member, blob)
        for filename in (PAIN_FILE, COMMENT_FILE):
            archive.write(data_dir / filename, "Data/" + filename)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        validate(archive.read(twb.name))
        for member, blob in extract_blobs.items():
            assert archive.read(member) == blob
        for filename in (PAIN_FILE, COMMENT_FILE):
            assert archive.read("Data/" + filename) == (data_dir / filename).read_bytes()
    selected = [r for r in comments if r["产品代码"] in PRODUCTS]
    panels = Counter((r["产品"], r["动机"]) for r in selected)
    bins = Counter((r["产品"], r["动机"], min(19, math.floor(number(r, "意愿") * 10))) for r in selected)
    assert sum(bins.values()) == len(selected)
    print(f"TWBX: {output}")
    print(f"Native source package: {args.native_package.resolve()}; real Hyper extracts copied={len(extract_blobs)}")
    print("IMPORTANT: after CSV changes, re-export the native TWBX before regenerating. No Hyper API content query is performed.")
    print(f"Input comments={len(comments)}, pain rows={len(pain)}; three-drink comments={len(selected)}")
    print(f"Distribution panels={len(panels)}, observed 0.1-wide bins={len(bins)}, small panels n<30={sum(n < 30 for n in panels.values())}")
    print("PASS: XML structure, comment×nine-pain completeness, numeric bounds, ZIP CRC, bundled CSV byte equality.")
    print("NOT VERIFIED: opening/rendering in Tableau Public 2024.2; perform that check locally, without publishing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
