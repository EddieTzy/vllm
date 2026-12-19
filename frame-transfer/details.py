import report,statistics as st
for j in '34':
    a,sa=report.read('A'+j);b,sb=report.read('B'+j)
    for group in sa:
        keys=[k for k in a if k[:2]==group]
        def stats(k):
            return [round(x,2) for x in report.metrics([k[0][i] for i in keys],k[1][group])]
        print(j,group,'req/s, TTFT mean and P95, completion mean and P95, tok/s')
        print(stats((a,sa)),stats((b,sb)),round((sa[group]/sb[group]-1)*100,2),'%')
    for c in (1,4):
        keys=[k for k in a if k[0]==c]
        for s in (True,False):
            sub=[k for k in keys if (k[2] in ['draw.mp4','pedestrians.avi','Big_Buck_Bunny_720_10s_10MB.mp4'])==s]
            print(j,c,'large' if s else 'others','faster',sum(b[k][0]<a[k][0] for k in sub),'of',len(sub),'delta sum ms',round(sum(b[k][0]-a[k][0] for k in sub)))
