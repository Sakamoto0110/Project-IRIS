"""Collect runtime and visual evidence from this Iris release without modifying game inputs."""
from pathlib import Path
from hashlib import sha256
import json
import re

out = Path(__file__).resolve().parents[1]/'release'
lumen = Path.home()/'dev/Lumen'
qa = lumen/'.governance/state/qualification/bridge-no-mirror/lod'
original = lumen/'build/iris-0.8.0.0/DevOps'
play = original.with_name('DevOps-IrisPlay')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def aggregate(tags):
    details={}
    for tag in tags:
        audited = tag.startswith(('base','play'))
        current = play if tag.startswith(('play','native')) else original
        folder = qa/tag
        result = read(folder/'result.json')
        trace = read(folder/'trace.json')
        log = (folder/'native.log').read_text()
        assert 'frame cap: none; vsync: off' in log
        assert 'NVIDIA GeForce RTX 5060 Ti' in log
        capture = next(i[2]['result']['value'] for i in trace if i[1]['method']=='world.capture')
        assert (capture['width'],capture['height']) == (2560,1080)
        calls = [i for i in trace if i[1]['method']=='world.stats']
        assert len(calls)==4 and all(not i[2]['result']['value']['paused'] for i in calls)
        assert result['frames']==calls[-1][2]['result']['frame']-calls[0][2]['result']['frame']
        assert abs(result['seconds']-(calls[-1][0]-calls[0][0]))<1e-6
        assert len(result['windows'])==3 and abs(result['ups']-60)<.25
        if audited:
            assert 'VERIFY mode=0 free=1 actors=3 mirror=1 meshes=1385 feeds=3 actual=2560x1080 smaa=4 msaa=16 scale=100 rejected=0' in log
            loaded = re.findall('^READ (.+) ([0-9]+)$',log,re.M)
            assert len(set(loaded))==3
            for name,size in loaded:
                assert Path(name).is_relative_to(current) and Path(name).stat().st_size==int(size)
        details[tag] = result
    frames=sum(d['frames'] for d in details.values())
    seconds=sum(d['seconds'] for d in details.values())
    return dict(fps=frames/seconds, ms=1000*seconds/frames, frames=frames, seconds=seconds, runs=details)


def verify():
    assert digest(play/'Lumen.exe') == digest(original/'Lumen.exe')
    assert digest(play/'pixie.dll') == digest(original/'pixie.dll')
    data={'player':digest(play/'Lumen.exe'),'runtime':digest(play/'pixie.dll'),'raw':str(qa)}
    sdk=read(play/'pixie-test-build.json')['sdkId']
    for name,a,b in [('thirdPerson','stock','native'),('freeCamera','base','play')]:
        data[name]={k:aggregate([tag+'A0',tag+'B0']) for k,tag in [('source',a),('play',b)]}
        source, candidate=data[name].values()
        print(name,source['fps'],candidate['fps'],candidate['fps']/source['fps']-1,source['ms']-candidate['ms'])
    data['unpairedLaunch']=aggregate(['native0'])
    data['models']={}
    count=0
    for profile in ('play','focus','crowd','styles'):
        dest=out/profile
        stats=read(dest/'stats.json')
        views=read(dest/'views/summary.json')
        items={}
        for key,row in stats.items():
            actor=key.split('/')[0]
            study=actor.startswith('NPC-')
            name={'iris-gameplay':'iris','violeta-api':'violeta'}.get(actor,'depth' if study else actor)
            source=views[name]
            model=(key+('/gameplay' if profile=='styles' else '')+'.glb')
            sha=digest(dest/'assets/npcs'/model)
            probe=read(dest/('native-'+actor+'.json'))
            assert sha == source['candidate'] == probe['sha256']
            assert probe['sdkId']==sdk and probe['ok'] and probe['morphWeights']==21 and probe['blinkOffsetMeters']>0
            assert probe['joints']==(62 if study else 64)
            assert len(probe['playback'])==(1 if study else 22)
            if not study: assert probe['lumenLocomotionBound']
            if profile!='styles':
                assert sha==row['after'] and source['ref']==row['before']==digest(original/'assets/npcs'/model)
                assert (row['outputTriangles'],row['outputVertices'])==(source['after'],probe['vertices'])
                if profile=='play': assert sha == digest(play/'assets/npcs'/model)
            else:
                assert row['play']['sha256']==sha and row['original']['sha256']==source['ref']
            count+=source['groups']['all']['count']
            items[name]={'sha256':sha,'source':source['before'],'triangles':source['after'],'vertices':probe['vertices'],
                         'comparisons':source['groups']['all']}
        data['models'][profile]=items
    assert count==177
    data['pairs']=count
    (out/'audit.json').write_text(json.dumps(data,indent=2)+'\n')
    print('Validated',count,'matched renders and',sum(map(len,data['models'].values())),'native loads')


if __name__ == '__main__':
    verify()
