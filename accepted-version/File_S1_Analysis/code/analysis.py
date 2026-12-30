"""Municipal ethanol freight analysis. See README.md for input schema and scope."""
from pathlib import Path
import argparse
import sys
from importlib.metadata import version
from itertools import combinations
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import mannwhitneyu, spearmanr
from sklearn.cluster import DBSCAN, HDBSCAN, KMeans
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from sklearn.impute import KNNImputer
from sklearn.metrics import (adjusted_rand_score as ari, silhouette_score as sil,
                             calinski_harabasz_score as ch, davies_bouldin_score as db)
from threadpoolctl import threadpool_limits
from tslearn.clustering import TimeSeriesKMeans
from tslearn.metrics import cdist_dtw
from hdbscan import HDBSCAN as HDB_legacy

def require(ok, message):
    if not ok:
        raise ValueError(message)

def cross_scale():
    """Summarise archived scenario statistics, including the regional units."""
    tables={}
    def save(key,obj):
        tables[key]=pd.DataFrame(obj)
    archive=Path(__file__).resolve().parents[1]/"archive"
    archived4=pd.read_csv(archive/"tab4.csv")
    archived5=pd.read_csv(archive/"tab5.csv")
    summed=archived4.groupby("method").agg(scenarios=("n","size"),mean_n=("n","mean"),
            mean_silhouette=("silhouette","mean"),mean_DB=("DB","mean"),mean_ARI=("ARI","mean")).reset_index()
    save("10_table4_from_archive",summed)
    assoc=[]
    for key in ["pct_observed_pre","pct_KNN_pre","retained"]:
        rho,p=spearmanr(archived5[key],archived5.silhouette)
        assoc.append(dict(variable=key,scenarios=12,rho=rho,p_two_sided=p))
    save("10_Spearman_from_archive",assoc)
    return tables

def study(path, fast=False):
    # Keep the source order of routes, which affects seeded initialisation.
    data=pd.read_csv(path,sep=None,engine="python",encoding="utf-8-sig")
    data.columns = data.columns.astype(str).str.strip()
    require("Data" in data and data.columns.is_unique,"Check input header and Data column.")
    dates = pd.to_datetime(data.pop("Data"), format="mixed", dayfirst=True, errors="coerce")
    data.index = dates
    data = data.loc[dates.between("2021-01-01","2026-07-31").to_numpy()].sort_index()
    data = data.apply(pd.to_numeric,errors="coerce")
    require(data.shape==(700,872) and data.count().sum()==10481,
            "Expected the restricted study matrix (700 rows, 872 route columns and 10,481 quotations).")
    # IPCA index, Brazil, December 1993 = 100. January 2021 through July 2026.
    # Source: https://sidra.ibge.gov.br/tabela/1737 (variable 2266).
    levels = [
        5574.49,5622.43,5674.72,5692.31,5739.56,5769.98,5825.37,5876.05,5944.21,6018.51,6075.69,6120.04,
        6153.09,6215.24,6315.93,6382.88,6412.88,6455.85,6411.95,6388.87,6370.34,6407.93,6434.20,6474.09,
        6508.40,6563.07,6609.67,6649.99,6665.28,6659.95,6667.94,6683.28,6700.66,6716.74,6735.55,6773.27,
        6801.72,6858.17,6869.14,6895.24,6926.96,6941.51,6967.89,6966.50,6997.15,7036.33,7063.77,7100.50,
        7111.86,7205.03,7245.38,7276.54,7295.46,7312.97,7331.98,7323.91,7359.06,7365.68,7378.94,7403.29,
        7427.72,7479.71,7545.53,7596.09,7640.15,7652.37,7657.73]
    months = pd.period_range("2021-01","2026-07",freq="M")
    ipca = pd.Series(levels,index=months)
    factors = (ipca.iloc[-1]/ipca).reindex(data.index.to_period("M")).to_numpy()
    real = data.mul(factors,axis=0)
    q = real.groupby(real.index.to_period("Q-DEC").astype(str)).mean().T
    require(q.shape==(872,23) and q.columns[-1]=="2026Q3","Unexpected quarterly calendar.")
    tables = {}
    def save(key, rows):
        table = pd.DataFrame(rows).reset_index(drop=True)
        require(len(table)>0, "Empty result: "+key)
        tables[key]=table
    packages=["numpy","pandas","scipy","scikit-learn","tslearn","numba","threadpoolctl","hdbscan"]
    save("00_environment", [dict(package="Python",version=sys.version.split()[0])] +
         [dict(package=p,version=version(p)) for p in packages])
    save("00_IPCA",dict(month=months.astype(str),index_IPCA=levels,factor=ipca.iloc[-1]/ipca.to_numpy()))

    def fill(a, mode="reference"):
        if mode=="KNN_only":
            return a.copy()
        if mode=="strict":

            b=a.interpolate(axis=1,limit_area="inside")
            for r in a.index:
                s=a.loc[r].isna()
                long_gap=s & (s.groupby((~s).cumsum()).transform("sum")>2)
                b.loc[r,long_gap]=np.nan
            return b

        return a.interpolate(method="linear",axis=1,limit=2,limit_area="inside")

    def complete(b,neighbors=5):
        require(b.notna().any(axis=0).all(),"No donors in a period.")
        values=KNNImputer(n_neighbors=neighbors,weights="distance",metric="nan_euclidean").fit_transform(b)
        return pd.DataFrame(values,index=b.index,columns=b.columns)

    def prepare(panel, threshold=12, neighbors=5, mode="reference"):
        a=panel.loc[panel.count(axis=1)>=threshold].astype(float)
        med=a.median(axis=1)
        lo,hi=med.quantile([.25,.75])
        eligible=med.between(lo-1.5*(hi-lo),hi+1.5*(hi-lo))
        if mode=="early_IQR":
            a=a.loc[eligible]
        b=fill(a,mode)
        b=b.dropna(axis=1,how="all")
        a=a.loc[:,b.columns]
        c=complete(b,neighbors)
        return a,b,c.loc[eligible.reindex(c.index)]

    a,b,m=prepare(q)
    raw=q.loc[m.index,m.columns]
    require(m.shape==(42,23) and len(a)==43 and m.index.is_unique and np.isfinite(m.values).all(),
            "Unexpected quarterly panel.")
    def decomposition(x,y):
        obs=x.notna()
        lin=x.isna() & y.notna()
        knn=y.isna()
        require((obs.astype(int)+lin.astype(int)+knn.astype(int)).eq(1).all().all(),"Overlapping masks.")
        return dict(n=len(x),cells=x.size,observed=int(obs.values.sum()),linear=int(lin.values.sum()),
                    KNN=int(knn.values.sum()),observed_pct=100*obs.values.mean(),
                    linear_pct=100*lin.values.mean(),KNN_pct=100*knn.values.mean())
    cover=q.count(axis=1)
    masks={"retained":q.index.isin(m.index),"insufficient":(cover<12).to_numpy(),
           "outlier":q.index.isin(a.index.difference(m.index))}
    share=[]
    for name,mask in masks.items():
        p=q.loc[mask]
        count=int(data[p.index].count().sum())
        share.append(dict(group=name,routes=len(p),routes_pct=100*len(p)/len(q),
                          with_price=int(p.notna().any(axis=1).sum()),observed_quarters=int(p.count().sum()),
                          quotations=count,quotation_pct=100*count/data.count().sum(),
                          complete_raw=int(p.notna().all(axis=1).sum()),
                          median_quarters=p.count(axis=1).median(),median_freight=p.median(axis=1).median()))
    save("01_selection",share)
    require(sum(v["quotations"] for v in share)==10481 and sum(v["routes"] for v in share)==872,
            "Check selection totals.")
    comp=[]
    for what,s in {"observed_periods":cover,"median_freight":q.median(axis=1),
                   "SD":q.std(axis=1,ddof=1),"CV_pct":100*q.std(axis=1)/q.mean(axis=1).replace(0,np.nan)}.items():
        x=s[masks["retained"]].dropna()
        y=s[masks["insufficient"]].dropna()
        u,p=mannwhitneyu(x,y,alternative="two-sided",method="asymptotic",use_continuity=True)
        comp.append(dict(measure=what,n_retained=len(x),n_excluded=len(y),retained_median=x.median(),
                         excluded_median=y.median(),U=u,p_two_sided=p))
    save("02_Mann_Whitney",comp)
    parts=[dict(stage="eligible_before_IQR",**decomposition(a,b)),
           dict(stage="retained_after_IQR",**decomposition(raw,b.loc[m.index]))]
    save("03_information",parts)
    save("03_information_by_quarter",[dict(quarter=t,**decomposition(raw[[t]],b.loc[m.index,[t]])) for t in m])

    def order(labs,frame):
        s=pd.Series(np.asarray(labs),index=frame.index)
        ranks=frame.mean(axis=1).groupby(s).mean().sort_values().index
        return s.map(dict(zip(ranks,range(1,len(ranks)+1)))).astype(int)

    def dtw(frame,k=3,seed=42,n_init=5,radius=None,score=True):
        f=frame.to_numpy(dtype=float)
        ts=((f-f.mean())/f.std(ddof=0))[:,:,None]
        mp=None if radius is None else dict(global_constraint="sakoe_chiba",sakoe_chiba_radius=radius)
        model=TimeSeriesKMeans(n_clusters=k,metric="dtw",metric_params=mp,n_init=n_init,
                              max_iter=60,max_iter_barycenter=20,random_state=seed,n_jobs=1)
        labs=model.fit_predict(ts)
        require(len(np.unique(labs))==k,"Unexpected cluster count.")
        if not score:
            return order(labs,frame)
        D=cdist_dtw(ts,n_jobs=1,**(mp or {}))
        np.fill_diagonal(D,0)
        return order(labs,frame),sil(D,labs,metric="precomputed"),D

    def km(x,k=3,n_init=20):
        return KMeans(n_clusters=k,n_init=n_init,random_state=42,algorithm="lloyd").fit_predict(x)
    def partition_diff(s,t):
        require(s.index.is_unique and t.index.is_unique and set(s.index)==set(t.index),"Unaligned indices.")
        x=s.to_numpy()
        y=t.reindex(s.index).to_numpy()
        return int(np.triu((x[:,None]==x)!=(y[:,None]==y),1).sum())

    ref,ref_sil,D=dtw(m)
    geom=[]
    for k in range(2,7):
        lab,score,d=(ref,ref_sil,D) if k==3 else dtw(m,k)
        geom.append(dict(method="DTW",k=k,own_silhouette=score,ARI_same_k=1,
                         differing_pairs=0,silhouette_same_DTW=score,
                         sizes_ascending_price="/".join(map(str,lab.value_counts().sort_index()))))
        if k==2:
            cross=pd.crosstab(lab,ref)
            save("04_k2_k3",cross.rename(columns=lambda g:f"k3_{g}").rename_axis("k2").reset_index())
        if k>3:
            continue
        no_warp,sw,_=dtw(m,k,radius=0)
        tests=[("DTW_radius_0",no_warp,sw)]
        for method,values in [("median_completed",m.median(axis=1)),("mean_completed",m.mean(axis=1)),
                              ("median_observed",raw.median(axis=1))]:
            x=values.to_numpy()[:,None]
            cl=order(km(x,k),m)
            tests.append((method,cl,sil(x,cl)))
        for name,cl,own in tests:
            geom.append(dict(method=name,k=k,own_silhouette=own,ARI_same_k=ari(lab,cl),
                             differing_pairs=partition_diff(lab,cl),silhouette_same_DTW=sil(d,cl,metric="precomputed"),
                             sizes_ascending_price="/".join(map(str,cl.value_counts().sort_index()))))
    save("04_geometry",geom)

    # The no-warp check must use GLOBAL scaling, unlike the Table 8 baseline.
    z=(m.values-m.values.mean())/m.values.std()
    series=z[:,:,None]
    mp=dict(global_constraint="sakoe_chiba",sakoe_chiba_radius=0)
    fixed=TimeSeriesKMeans(n_clusters=3,metric="dtw",metric_params=mp,
        random_state=42,n_init=5,max_iter=60,max_iter_barycenter=20,n_jobs=1)
    v=fixed.fit_predict(series)
    centers=fixed.cluster_centers_[:,:,0]
    means=np.vstack([z[v==j].mean(axis=0) for j in range(3)])
    ordered=order(v,m)
    save("04_zero_radius_audit",[dict(tslearn=version("tslearn"),sklearn=version("scikit-learn"),
        max_distance_difference=np.abs(cdist(z,z)-cdist_dtw(series,**mp)).max(),
        max_center_difference=np.abs(centers-means).max(),ARI_global_Euclidean=ari(v,km(z)),
        ARI_unconstrained=ari(v,ref),price_rank_changes=int((ordered!=ref).sum()))])
    save("04_zero_radius_transition",pd.crosstab(ref,ordered).rename_axis("unconstrained").reset_index())
    if fast:
        for rad in range(5):
            t,sc,_=dtw(m,radius=rad)
            save("radius_"+str(rad),[dict(ARI=ari(ref,t),silhouette=sc)])
        return tables
    X=StandardScaler().fit_transform(m)
    eu=km(X)
    def grid_density(x):


        rows=[]
        n=len(x)
        def register(model,est,ms,size=None,eps=None,quantile=None):
            v=est.fit_predict(x)
            use=v!=-1
            sizes=np.unique(v[use],return_counts=True)[1]
            if not 1<len(sizes)<sum(use):
                return
            rows.append(dict(model=model,eps=eps,quantile=quantile,min_samples=ms,
                             min_cluster_size=size,clusters=len(sizes),n_used=int(use.sum()),
                             noise=int((~use).sum()),noise_pct=100*(~use).mean(),
                             smallest=int(min(sizes)),smallest_pct=100*min(sizes)/sum(use),
                             silhouette=sil(x[use],v[use]),CH=ch(x[use],v[use]),DB=db(x[use],v[use]),
                             labels=v))
        for ms in sorted({3,4,5,max(3,int(round(np.sqrt(n))))}):
            kd=NearestNeighbors(n_neighbors=ms).fit(x).kneighbors(x)[0][:,-1]
            seen=set()
            for h in [.55,.65,.75,.85,.90,.95]:
                eps=float(np.round(np.quantile(kd,h),6))
                if eps>0 and eps not in seen:
                    register("DBSCAN",DBSCAN(eps=eps,min_samples=ms),ms,eps=eps,quantile=h)
                    seen.add(eps)
        for size in sorted({max(floor,int(np.ceil(n*p))) for floor,p in
                            [(3,.05),(4,.08),(5,.10),(5,.15)]}):
            for ms in [None,3,5]:
                register("HDBSCAN",HDBSCAN(min_cluster_size=size,min_samples=ms,
                                            cluster_selection_method="eom"),ms,size=size)
        winners={}
        for name in ["DBSCAN","HDBSCAN"]:
            valid=[item for item in rows if item["model"]==name]
            require(valid,name+" produced no valid partition.")
            pool=[r for r in valid if r["noise_pct"]<=30 and r["smallest_pct"]>=5]
            pool=pool or [r for r in valid if r["noise_pct"]<=40] or valid
            pick=min(pool,key=lambda r:(-r["silhouette"],r["noise_pct"],r["DB"]))
            winners[name]=pick["labels"]
            for r in valid:
                r["selected"]=(r is pick)
        return pd.DataFrame(rows).drop(columns="labels"),winners
    grid,winners=grid_density(X)
    save("05_density_valid_grid",grid)
    selected=grid[grid.selected].copy()
    save("05_density_selected",selected)
    # Compare the prespecified grid with direct fits and with an alternative
    # implementation. These are reruns. No saved individual labels are assumed.
    direct={"DBSCAN":DBSCAN(eps=1.835242,min_samples=5).fit_predict(X),
            "HDBSCAN":HDBSCAN(min_cluster_size=3,min_samples=5,cluster_selection_method="eom").fit_predict(X)}


    kd=NearestNeighbors(n_neighbors=5).fit(X).kneighbors(X)[0][:,-1]
    legacy={"DBSCAN":DBSCAN(eps=float(np.quantile(kd,.55)),min_samples=5).fit_predict(X)}
    if HDB_legacy is not None:
        legacy["HDBSCAN"]=HDB_legacy(min_cluster_size=4,min_samples=None,metric="euclidean",
                                     cluster_selection_method="eom").fit_predict(X)
    audits=[]
    for name,labs in winners.items():
        for source,other in [("fixed_original_spec",direct.get(name)),("alternative_rerun",legacy.get(name))]:
            if other is None:
                audits.append(dict(model=name,comparison=source,status="UNAVAILABLE",historical_labels=False))
                continue
            s=pd.Series(labs,index=m.index)
            t=pd.Series(other,index=m.index)
            bad=int(((s==-1)!=(t==-1)).sum())
            count=partition_diff(s,t)
            keep=(s!=-1)&(t!=-1)
            audits.append(dict(model=name,comparison=source,historical_labels=False,
                               status="MATCH" if bad==0 and count==0 else "DIFFERENT",
                               noise_disagreements=bad,discordant_pairs=count,all_pairs=len(m)*(len(m)-1)//2,
                               ARI_all=ari(s,t),ARI_common_nonnoise=ari(s[keep],t[keep])))
    save("06_density_comparison",audits)
    save("06_noise_by_price",[dict(method=name,price_rank=g,reference_n=int((ref==g).sum()),
           noise=int(((labs==-1)&(ref==g)).sum()),assigned=int(((labs!=-1)&(ref==g)).sum()))
           for name,labs in winners.items() for g in [1,2,3]])


    profiles=[]
    for method,labels in [("DTW",ref.to_numpy()),("KMeans",eu)]:
        v=pd.Series(labels,index=m.index)
        ranks=raw.median(axis=1).groupby(v).median().drop(-1,errors="ignore").sort_values().index
        for rank,g in enumerate(list(ranks)+([-1] if (v==-1).any() else []),1):
            ids=v.index[v==g]
            for basis,frame in [("observed",raw),("completed",m)]:
                sub=frame.loc[ids]
                means=sub.mean(axis=1)
                sd=sub.std(axis=1,ddof=1)
                cv=100*sd/means.replace(0,np.nan)
                adjacent=sub.pct_change(axis=1,fill_method=None).abs()*100
                profiles.append(dict(model=method,price_group=str(rank) if g!=-1 else "noise",
                    basis=basis,n=len(sub),median_periods=sub.count(axis=1).median(),
                    mean_of_route_means=means.mean(),median_of_route_medians=sub.median(axis=1).median(),
                    median_SD=sd.median(),mean_SD=sd.mean(),median_CV_pct=cv.median(),
                    median_adjacent_pairs=adjacent.count(axis=1).median(),
                    median_of_median_abs_adjacent_pct=adjacent.median(axis=1).median(),
                    mean_change_first_last=(sub.iloc[:,-1]-sub.iloc[:,0]).mean() if basis=="completed" else np.nan,
                    mean_slope=np.polyfit(np.arange(sub.shape[1]),sub.values.T,1)[0].mean() if basis=="completed" else np.nan))
    save("07_profiles",profiles)
    z=m.sub(m.mean(axis=1),axis=0).div(m.std(axis=1).replace(0,1),axis=0)
    save("07_figure5",[dict(quarter=t,price_rank=g,mean_completed=m.loc[ref==g,t].mean(),
                            mean_z_completed=z.loc[ref==g,t].mean(),n_observed=raw.loc[ref==g,t].count(),
                            n_routes=int((ref==g).sum())) for g in [1,2,3] for t in m.columns])

    def compare(lab):
        common=ref.index.intersection(lab.index)
        u=ref.loc[common]
        v=lab.loc[common]
        high=u==3
        alt=v==3
        return dict(common_n=len(common),lost_n=len(ref)-len(common),added_n=len(lab)-len(common),
                    ARI_common=ari(u,v),high_ref_common=int(high.sum()),high_new_common=int(alt.sum()),
                    high_intersection=int((high&alt).sum()),high_union=int((high|alt).sum()),
                    high_Jaccard=(high&alt).sum()/(high|alt).sum() if (high|alt).any() else np.nan)
    sensitivity=[]
    def assess(name,frame,radius=None):
        l,s,_=dtw(frame,radius=radius)
        row=dict(scenario=name,n=len(frame),periods=frame.shape[1],silhouette=s,
                 n_upper=int(l.eq(3).sum()),**compare(l))
        sensitivity.append(row)
        return row
    assess("reference",m)
    for rad in range(5):
        row=assess("warping_radius_"+str(rad),m,rad)
    for name,panel in [
        ("KNN_3",prepare(q,neighbors=3)[2]),
        ("KNN_7",prepare(q,neighbors=7)[2]),
        ("strict_short_gaps",prepare(q,mode="strict")[2]),
        ("KNN_only",prepare(q,mode="KNN_only")[2]),
        ("early_IQR",prepare(q,mode="early_IQR")[2]),
        ("threshold_10",prepare(q,threshold=10)[2]),
        ("threshold_14",prepare(q,threshold=14)[2])]:
        row=assess(name,panel)
    for end in ["2026Q2","2025Q4"]:
        cols=q.columns[q.columns<=end]


        cut=m.loc[:,cols]
        fixed=complete(fill(a[cols])).loc[m.index]
        rebuild=prepare(q[cols])[2]
        for scope,frame in [("cut_completed",cut),("refill_fixed",fixed),("rebuild",rebuild)]:
            row=assess(end+"_"+scope,frame)
    save("08_sensitivity",sensitivity)

    variants=[dtw(m,seed=i,score=False) for i in range(20)]
    trials=[("seeds_0_19",5,[compare(v) for v in variants]),
            ("drop_one_quarter",3,[compare(dtw(m.drop(columns=[t]),n_init=3,score=False))
                                   for t in m.columns]),
            ("drop_one_route",3,[compare(dtw(m.drop(index=[r]),n_init=3,score=False))
                                 for r in m.index])]
    stability=[]
    for name,starts,rows in trials:
        info=pd.DataFrame(rows)
        ar=info.ARI_common
        j=info.high_Jaccard
        pairs=np.mean([ari(u,v) for u,v in combinations(variants,2)]) if starts==5 else np.nan
        stability.append(dict(experiment=name,n_init=starts,repetitions=len(ar),ARI_mean=ar.mean(),
                              ARI_min=ar.min(),ARI_pairwise_mean=pairs,high_Jaccard_min=j.min(),
                              high_Jaccard_median=j.median(),high_exact=int((j==1).sum())))
    save("09_stability",stability)
    # All four municipal scales. The Table 4 experiment uses the post-fence
    # donor pool, unlike the main imputation. Complete cases follow interpolation.
    by_scale,table4,pooled=[],[],[]
    for period,times,threshold in [
        ("Monthly",real.index.to_period("M").astype(str),36),
        ("Quarterly",real.index.to_period("Q").astype(str),12),
        ("Semiannual",real.index.year*2+(real.index.month>6).astype(int),6),
        ("Annual",real.index.year,3)]:
        panel=real.groupby(times).mean().T
        aa,bb,mm=prepare(panel,threshold)
        x=StandardScaler().fit_transform(mm)
        labs=km(x)
        typical=mm.median(axis=0).to_numpy()
        delta=typical-typical.mean()
        ac1=np.dot(delta[1:],delta[:-1])/np.dot(delta,delta)
        by_scale.append(dict(time=period,pre_n=len(aa),post_n=len(mm),silhouette=sil(x,labs),
                             acf_lag1=ac1,**{"pre_"+k:v for k,v in decomposition(aa,bb).items() if k!="n"},
                             **{"post_"+k:v for k,v in decomposition(aa.loc[mm.index],bb.loc[mm.index]).items() if k!="n"}))
        if period=="Monthly":
            for group in np.unique(labs):
                vals=mm.loc[labs==group].values.flatten()
                pooled.append(dict(cluster=int(group),n=int(sum(labs==group)),mean_pooled=vals.mean(),
                                   SD_population=vals.std(ddof=0),CV_population_pct=100*vals.std(ddof=0)/vals.mean()))
        after=bb.loc[mm.index]
        ref4=pd.Series(km(StandardScaler().fit_transform(complete(after)),n_init=50),index=after.index)
        for key,frame in [(f"KNN_{j}",complete(after,j)) for j in (3,5,7)]+[("CC_after_linear",after.dropna())]:
            if len(frame)<6:
                table4.append(dict(time=period,method=key,n=len(frame),usable=False))
                continue
            u=StandardScaler().fit_transform(frame)
            lab4=km(u,n_init=50)
            val=sil(u,lab4)
            table4.append(dict(time=period,method=key,n=len(frame),usable=True,
                               silhouette=val,DB=db(u,lab4),ARI=ari(ref4.loc[frame.index],lab4)))
    save("11_C1_scales",by_scale)
    save("11_C1_table4",table4)
    save("11_monthly_pooled",pooled)

    tables.update(cross_scale())
    return tables

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv",type=Path,help="Restricted nominal quotation matrix")
    parser.add_argument("--out",type=Path,default=Path("aggregate_results"))
    parser.add_argument("--alignment-only",action="store_true")
    args=parser.parse_args()
    if args.alignment_only and args.csv is None:
        parser.error("--alignment-only requires --csv")
    with threadpool_limits(limits=1):
        tables=study(args.csv,args.alignment_only) if args.csv else cross_scale()
    args.out.mkdir(exist_ok=True,parents=True)
    for name,table in tables.items():
        table.to_csv(args.out/(name+".csv"),index=False)
    print("Aggregate tables written:",len(tables))
