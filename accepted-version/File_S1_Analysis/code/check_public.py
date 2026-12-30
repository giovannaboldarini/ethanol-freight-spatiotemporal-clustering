"""Check arithmetic and relationships in the aggregate files without loading quotations."""
import csv, math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def read(f,folder='tables'):
    with (root/folder/(f+'.csv')).open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))
def check(condition,label):
    if not condition:
        raise ValueError(label)
    print('PASS',label)
def close(x,y):
    return math.isclose(float(x),float(y),abs_tol=.00005)
s=read('01_selection')
check(sum(int(r['routes']) for r in s)==872 and sum(int(r['quotations']) for r in s)==10481,'Routes and quotation totals')
check(int(s[1]['routes'])-int(s[1]['with_price'])==39,'Insufficient records with no observed price')
pre,post=read('03_information')
for r in [pre,post]:
    check(sum(int(r[c]) for c in ['observed','linear','KNN'])==int(r['n'])*23==int(r['cells']),r['stage'])
check(all(sum(int(r[c]) for r in read('03_information_by_quarter'))==int(post[c]) for c in ['observed','linear','KNN']),'Quarterly cell counts')
g={(r['method'],int(r['k'])):r for r in read('04_geometry')}
check(g['median_completed',3]['differing_pairs']=='0' and close(g['median_completed',3]['silhouette_same_DTW'],g['DTW',3]['own_silhouette']),'Completed median partition and common scoring')
check(close(g['DTW',2]['own_silhouette'],.7171) and close(g['DTW',3]['own_silhouette'],.6625),'Two and three groups')
for folder,target in [('tables',.8328),('versions',1.)]:
    v=read('04_zero_radius_audit',folder)[0]
    check(close(v['ARI_unconstrained'],target) and close(v['max_distance_difference'],0),'Zero radius, tslearn '+v['tslearn'])
v=read('controlled_comparison','versions')
check(len(v)==20 and all(len(set(round(float(a['ARI_vs_unrestricted']),8) for a in v if a['tslearn']==t and int(a['radius'])==r))==1 for r in range(5) for t in ['0.10.0','0.11.0']),'Agreement across the two scikit-learn versions within each tslearn release')
check(all(int(r['n_used'])+int(r['noise'])==42 for r in read('05_density_selected')),'Assigned and noise totals')
check(all(r['historical_labels']=='False' and r['discordant_pairs']=='0' and r['noise_disagreements']=='0' for r in read('06_density_comparison')),'Agreement among density reruns only')
f=read('07_figure5')
check(len(f)==69 and sum(int(r['n_observed']) for r in f)==691 and any(r['price_rank']=='3' and r['quarter']=='2026Q2' and r['n_observed']=='0' for r in f),'Profile coverage')
s={r['scenario']:r for r in read('08_sensitivity')}
check(all(close(s[k]['ARI_common'],1.) for k in ['KNN_3','KNN_7','strict_short_gaps','KNN_only','early_IQR','2026Q2_cut_completed']),'Fixed-panel checks')
check(close(s['threshold_14']['ARI_common'],.3736) and close(s['2026Q2_rebuild']['ARI_common'],.4558),'Eligibility and endpoint')
check([int(r['high_exact']) for r in read('09_stability')]==[19,23,42],'Upper group stability')
print('These checks use published aggregates. Refitting requires the restricted input.')
