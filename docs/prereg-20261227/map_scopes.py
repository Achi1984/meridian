"""Reconcile publication scopes only. No strategy calculations, no remote access."""
import csv, json, glob, hashlib, sys, re
from pathlib import Path
from collections import Counter

HERE=Path(__file__).parent
# Explicitly reviewed main work packages. Numbers after ':' are inclusive range ends.
LEADS={
'M13.':'2340:5 2346:10 2349:15 2352:20 2355:25 2359:30 2362:35 2366:40 2369:45 2372:50 2375:55 2378:60 2381:65 2384:70 2387:75 2390:80 2393:85 2396:90 2399:95 2402:100',
'M14.':'2405:5 2408:10 2411:15 2414:20 2417:25 2420:30 2423:35 2426:40 2429:45 2432:50 2435:55 2438:60 2441:65 2444:70 2447:75 2450:80 2453:85 2456:90 2459:95 2462:100',
'M15.':'2465:5 2468:10 2471:15 2474:20 2477:25 2480:30 2483:35 2486:40 2489:45 2492:50 2495:55 2498:60 2501:65 2504:70 2507:75 2510:80 2513:90 2517:91 2518:93 2520:94',
'M16.':'2522:2','M17.':'2529:5 2531:7 2533:9 2536:10',
'M18.':'2544:10 2551:20 2555:21 2559:22 2570:23 2574:24 2578:25 2582:26 2586:27 2590:28 2594:29',
'M19.':'2606:10 2611:18 2615:28 2620:38 2625:48 2630:58 2635:68 2641:78 2646:88 2653:89 2655:95 2660:100 2665:101 2667:103 2670:104 2673:107 2675:108 2676:109 2678:115 2684:120 2690:125 2696:130 2701:135 2707:140 2712:145 2717:150 2722:155 2727:160 2732:165 2737:170 2742:175 2747:180 2751:185 2757:190 2761:195 2765:200 2769:205 2773:210 2778:240',
'M20.':'2925:40 2930:60 2935:80 2940:100 2945:120 2950:140 2955:160 2960:180 2965:200',
'M21.':'2970:50 2975:100 2980:150 2985:200','M22.':'2990:50 2995:100 3000:150 3005:200',
'M23.':'3010:50 3015:100 3020:150 3025:200',
'RE':'2757:5 2761:10 2765:15 2769:20 2773:25 2777:35 2778:40 2791:45 2795:50 2799:55 2803:65 2808:70 2815:75 2820:80 2830:90 2840:100 2849:110 2858:120 2868:130 2884:140 2904:150',
'GB':'2878:15 2900:25 2918:35','WS':'2892:20','MQ':'2565:5 2598:10 2602:15',
'MA':'2524:1 2527:2 0:3 2527:4 0:5 2524:6 2526:8 2535:9 2538:10',
'OS':'2539:2 2542:3'}
EXTRA={'OS01':('2539 2540 2542 2543 2546','2541'),'OS02':('2539 2540 2542 2543 2546','2541'),
       'OS03':('2542',''),'LS09':('','2163'),'LS07':('','2162 2163'),
       **{k:('','2207')for k in ('MR03.1','MR03.2','MR04','MR05','MR06')},
       **{'M-LS'+str(i):('','2167')for i in range(15,19)}}

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def compile_sources(index, folder):
    with open(index) as f:
        baseline={int(r['number']):r for r in csv.DictReader(f)}
    result={}
    for file in sorted(folder.glob('mermap_*.json')):
        for n,title,body,created,updated in json.loads(file.read_text()):
            n=int(n)
            if not 2160<=n<=3029:continue
            base=baseline[n]
            if digest(title)!=base['title_sha256'] or created!=base['created_utc']:
                raise ValueError(f'changed source {n}')
            role='task' if n==2165 or re.search('CLAUDE|COPILOT',title.upper()) else 'reference'
            row=[n,base['kind'],role,created,updated,digest(body or '')]
            if n in result and row!=result[n]:raise ValueError(n)
            result[n]=row
    if len(result)!=870:raise ValueError('incomplete')
    return [result[i] for i in sorted(result)]

def leaders():
    out={}
    for group,blocks in LEADS.items():
        prev=0
        for pair in blocks.split():
            leader,end=map(int,pair.split(':'))
            if end<=prev:raise ValueError(pair)
            for i in range(prev+1,end+1):
                out[group+f'{i:02}']=leader
            prev=end
    return out

def resolve(records, sources):
    leads=leaders()
    seen=set()
    for r in records:
        k=r['scope']
        if k in seen:raise ValueError(k)
        seen.add(k)
        plan=leads.get(k,0)
        refs=set(map(int,r['issue_refs'].split()))
        prs=set(map(int,r['pr_refs'].split()))
        if k in ('MA07','MA08'):refs.add(2526)
        if k=='MA04':refs.add(2527)
        if k.startswith('LS'):prs.discard(2167)
        if plan and plan not in refs:raise ValueError(k)
        if any(sources[n]['kind']!='issues' for n in refs) or any(sources[n]['kind']!='pull' for n in prs):
            raise ValueError('wrong source type')
        misc=refs-{plan}
        tasks={n for n in misc if sources[n]['role']=='task'}
        if not plan and not prs:raise ValueError('no source')
        role='work_package' if plan else 'pr_only'
        if k=='MA09':role='reference_only'
        if k in ('MA03','MA05'):role='range_only'
        def sort(values):return ' '.join(map(str,sorted(values)))
        yield [k,r['plan_status'],plan or '',role,sort(tasks),sort(misc-tasks),sort(prs),'document_only']

def emit(path,keys,rows):
    with open(path,'w',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(keys.split());w.writerows(rows)

def build(scopes,metadata,out):
    with open(metadata) as f:
        sources={int(x['number']):x for x in csv.DictReader(f)}
    with open(scopes) as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=1629 or set(sources)!=set(range(2160,3030)):raise ValueError('scope')
    rows.extend(dict(scope=k,issue_refs=v[0],pr_refs=v[1],plan_status='added') for k,v in EXTRA.items())
    data=list(resolve(rows,sources))
    emit(out,'scope previous lead_issue resolution task_issues related_issues pr_refs use',data)
    print(Counter((r[1],r[3]) for r in data))

if __name__=='__main__':
    if len(sys.argv)==5:
        emit(Path(sys.argv[3]),'number kind role created_utc updated_utc body_sha256',
             compile_sources(sys.argv[1],Path(sys.argv[2])))
        build(sys.argv[4],sys.argv[3],HERE/'map.csv')
    else:
        build(sys.argv[1],HERE/'map_sources.csv',sys.argv[2])
