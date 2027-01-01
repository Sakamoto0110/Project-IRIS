import json, csv
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from collections import Counter
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline import inputs

args = inputs()
stage, root = args.stage, args.root

class Inspect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs=[]
        self.ids=set()
        self.counts=Counter()
        self.images=set()
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        self.counts[tag]+=1
        if 'id' in attrs:
            assert attrs['id'] not in self.ids
            self.ids.add(attrs['id'])
        if tag=='img':
            self.images.add(attrs['src'])
        for key in ('src','href'):
            if key in attrs:self.refs.append(attrs[key])
def get(file):return (root/file).read_text('utf8')
def data(file):return json.JSONDecoder().raw_decode(get(file).split('const data=',1)[1])[0]
def link(url):
    ref=unquote(url)
    path,_,a=ref.partition('#')
    assert (root/path).resolve().is_relative_to(root.resolve()) and (root/path).is_file(),url
    if a:
        assert 'id="'+a+'"' in get(path)
a=Inspect();a.feed(get('comparacao-02.html'))
assert a.counts['article']==44
assert len(a.images)==a.counts['img']
b=Inspect();b.feed(get('galeria-revisada.html'))
for ref in a.refs+b.refs:link(ref)
source=data('index.html')
selected=data('galeria-revisada.html')
assert len(source['groups'])==len(selected['groups'])==20
csvrows=list(csv.DictReader((root/'resultados-revisados.csv').open(encoding='utf-8-sig'),delimiter=';'))
assert len(csvrows)==140
for before,now in zip(source['groups'],selected['groups']):
    assert before['key']==now['key'] and len(before['rows'])==len(now['rows'])
    for prev,item in zip(before['rows'],now['rows']):
        assert item['n']==prev['n'] and item['name']==prev['name']
        csvrow=csvrows[item['n']-1]
        assert int(csvrow['Number'])==item['n']
        assert unquote(item.get('big',''))==csvrow['Selected 2x']
        assert unquote(item['json'])==csvrow['Selected manifest']
        for key in ['raw','big','json','upJson','previous','compare']:
            if key in item:link(item[key])
        if prev['note']=='outfit':
            assert item.get('compare')
            if not item['note']:
                assert item['previous']==prev['big'] and item['id']==prev['id']+'-r1'
        elif prev["n"]==1:assert item["id"]=="001-faceShape-b275-oval-v2" and item["state"]=="ready"
        else:assert prev==item
print('Verified all 20 fields, 140 selection records, 44 before/after slots,',len(a.images),'comparison images and all local links.')
print(Counter(row['Selected version'] for row in csvrows))
