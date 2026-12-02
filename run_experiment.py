"""IEFS lab: predict high electricity consumption in the next 6-hour block.
Use the published package, never a bundled learner. All splits are chronological.
"""
from __future__ import annotations
import argparse, json, os, time
from dataclasses import asdict
from pathlib import Path
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from importlib.metadata import version
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix
from iefs import ModelAdapter, InterpretabilityMonitor, LinguisticScale, check_fidelity
from iefs.models import IEFNN, ENFSUni0
from iefs.metrics import rule_relevance, similarity_matrix, activation_similarity, consistency_matrix
from iefs.visualization import plot_rule, plot_explanation, plot_matrix

ROOT=Path(__file__).resolve().parent
DIST='interpretable-evolving-fuzzy-systems'
VERSION='0.3.0a2'
CLIMATE=['HDH18_prev','CDH22_prev','humidity_prev','radiation_prev','target_hour_UTC','Weekend=Yes']
LAGS=['energy_prev_MWh','energy_yesterday_MWh']
MODELS=['IEFNN','ENFS-Uni0']
DOMAIN_UPPER=dict(zip(CLIMATE,[180.,180.,100.,1000.,18.,1.]))
ANCHORS=dict(zip(CLIMATE,[(6,24),(6,24),(40,75),(100,400),(6,12),(.25,.75)]))


def load_examples(path):
    raw=pd.read_csv(path,parse_dates=['block_start_utc']).set_index('block_start_utc')
    raw.index=pd.to_datetime(raw.index,utc=True)
    expected=pd.date_range(raw.index[0],raw.index[-1],freq='6h')
    if not raw.index.is_unique or not raw.index.equals(expected):
        raise ValueError('Expected sorted uninterrupted 6-hour UTC grid; retain missing energy as NaN.')
    cols=['energy_mwh','heating_degree_hours_18','cooling_degree_hours_22','humidity_pct','radiation_w_m2']
    raw=raw[cols].apply(pd.to_numeric,errors='raise')
    if (raw.dropna()<0).any().any():raise ValueError('Negative energy or weather aggregate')
    d=pd.DataFrame(index=raw.index)
    d['energy_target_MWh']=raw.energy_mwh
    for dest,src in zip(CLIMATE[:4],cols[1:]):d[dest]=raw[src].shift(1)
    d['target_hour_UTC']=raw.index.hour
    d['Weekend=Yes']=(raw.index.dayofweek>=5).astype(int)
    d[LAGS[0]]=raw.energy_mwh.shift(1)
    d[LAGS[1]]=raw.energy_mwh.shift(4)
    # Never compress gaps before creating lag features.
    validation_start=raw.index[len(raw)//2];test_start=raw.index[3*len(raw)//4]
    d=d.dropna().copy()
    if not np.isfinite(d.to_numpy()).all():raise ValueError('Nonfinite input')
    d['phase']=np.where(d.index<validation_start,'bootstrap',np.where(d.index<test_start,'validation','test'))
    boot=d[d.phase=='bootstrap']
    if len(boot)<100 or min((d.phase==p).sum() for p in ['validation','test'])<50:raise ValueError('Insufficient eligible data')
    threshold=float(boot.energy_target_MWh.quantile(.70))
    d['target']=(d.energy_target_MWh>=threshold).astype(int)
    for phase in ['bootstrap','validation','test']:
        if d.loc[d.phase==phase,'target'].nunique()!=2:raise ValueError(f'{phase} has only one class; do not retune on test.')
    return raw,d,threshold,validation_start,test_start


def normalise(data,names):
    boot=data[data.phase=='bootstrap'];energy_upper=float(1.25*boot.energy_target_MWh.max())
    high=np.array([DOMAIN_UPPER.get(n,energy_upper) for n in names])
    u=data[names].to_numpy(float)/high;clipped=(u<0)|(u>1)
    ecut=tuple(boot.energy_target_MWh.quantile([1/3,2/3]));cuts=np.array([ANCHORS.get(n,ecut) for n in names]).T/high
    # Fixed semantic descriptors; never modify the learner's fuzzy sets.
    scale=LinguisticScale(tuple(names),cuts)
    scales=pd.DataFrame({'feature':names,'lower':0.,'upper':high,'low_medium_cut':cuts[0]*high,'medium_high_cut':cuts[1]*high})
    for phase in ['bootstrap','validation','test']:scales[f'clipped_{phase}']=clipped[data.phase.to_numpy()==phase].sum(axis=0)
    return u.clip(0,1),high,scale,scales


def scores(y,pred):
    cm=confusion_matrix(y,pred,labels=[0,1]);return dict(accuracy=float(accuracy_score(y,pred)),balanced_accuracy=float(balanced_accuracy_score(y,pred)),macro_f1=float(f1_score(y,pred,average='macro',labels=[0,1],zero_division=0)),positive_f1=float(f1_score(y,pred,zero_division=0)),tn=int(cm[0,0]),fp=int(cm[0,1]),fn=int(cm[1,0]),tp=int(cm[1,1]))


def factory(name,d,cap,seed):
    if name=='IEFNN':return IEFNN(max_rules=cap)
    if name=='ENFS-Uni0':return ENFSUni0(d,2,max_rules=cap,random_state=seed,bootstrap=8)
    raise ValueError(name)


def native_scores(name,model,x):
    return np.asarray(model.explain_one(x)['scores']) if name=='IEFNN' else model._forward_scores(x)


def validate_candidate(name,cap,seed,X,y,b,v):
    start=time.perf_counter();model=factory(name,X.shape[1],cap,seed);model.fit(X[:b].copy(),y[:b].copy());adapter=ModelAdapter(model)
    pred=[];counts=[];terms=[]
    for i in range(b,v):
        pred.append(model.predict_one(X[i]));counts.append(len(model.rules))
        if (i-b)%48==0:terms.append(sum(int((r.impact>=.2).sum()) for r in adapter.snapshot().rules))
        model.learn_one(X[i],int(y[i]));assert len(model.rules)<=cap
    base=adapter.snapshot();terms.append(sum(int((r.impact>=.2).sum()) for r in base.rules))
    result=dict(model=name,rule_cap=cap,seed=seed,mean_rules=float(np.mean(counts)),max_rules=int(max(counts)),final_rules=len(base.rules),mean_effective_terms=float(np.mean(terms)),seconds=time.perf_counter()-start,**scores(y[b:v],pred))
    return model,adapter,result


def baselines(X,y,data,b,v,threshold,label):
    major=int(np.bincount(y[:b],minlength=2).argmax());pred={'Majority':np.full(len(y)-b,major,dtype=int)}
    # Simple eight-cell calendar lookup: learn from past labels only.
    # Four UTC block-start hours x weekend/weekday. This is a strong sanity check.
    table=np.zeros((4,2,2),dtype=int);cal=[]
    slots=data.target_hour_UTC.to_numpy(int)//6;weekends=data['Weekend=Yes'].to_numpy(int)
    for i in range(len(y)):
        a,w=slots[i],weekends[i]
        if i>=b:
            count=table[a,w];cal.append(int(count.argmax()) if count.sum() else major)
        table[a,w,int(y[i])]+=1
    pred['Calendar lookup']=np.array(cal)
    if label=='climate_energy':
        pred['Persistence']=(data[LAGS[0]].iloc[b:].to_numpy()>=threshold).astype(int)
        pred['Yesterday']=(data[LAGS[1]].iloc[b:].to_numpy()>=threshold).astype(int)
    linear=SGDClassifier(loss='log_loss',alpha=.001,random_state=42,shuffle=False)
    linear.partial_fit(X[:b],y[:b],classes=np.array([0,1]));lp=[]
    for i in range(b,len(y)):
        lp.append(int(linear.predict(X[i:i+1])[0]));linear.partial_fit(X[i:i+1],y[i:i+1])
    pred['Online logistic']=np.array(lp);rows=[]
    for name,p in pred.items():
        for phase,a,z in [('validation',b,v),('test',v,len(y))]:rows.append(dict(feature_set=label,phase=phase,model=name,**scores(y[a:z],p[a-b:z-b])))
    return rows,pred


def json_default(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    return str(x)


def save_snapshot(out,base,scale,high,ref):
    for fname,cutoff in [('rules_full.txt',0.),('rules_compact.txt',.2)]:
        (out/fname).write_text('\n'.join(scale.render(base,min_impact=cutoff))+'\n',encoding='utf-8')
    records=[]
    for r in base.rules:
        for j,n in enumerate(scale.names):records.append(dict(rule_id=r.id,feature=n,linguistic_term=scale.term(j,r.center[j]),center_original=float(r.center[j]*high[j]),sigma_original=float(r.sigma[j]*high[j]),impact=float(r.impact[j]),displayed=bool(r.impact[j]>=.2),operator=r.connector,class0_score=float(r.consequent[0]),class1_score=float(r.consequent[1]),preferred_class=int(np.argmax(r.consequent)) if not np.isclose(r.consequent[0],r.consequent[1],rtol=0,atol=1e-10) else 'tie'))
    pd.DataFrame(records).to_csv(out/'rules_physical.csv',index=False)
    relevance=pd.DataFrame(rule_relevance(base,ref));relevance.to_csv(out/'rule_relevance.csv',index=False)
    w=relevance.relative_absolute_contribution.to_numpy();impacts=np.array([r.impact for r in base.rules]);weighted=w@impacts if np.isfinite(w).all() and w.sum()>0 else np.full(base.d,np.nan)
    pd.DataFrame(dict(feature=scale.names,mean_rule_impact=impacts.mean(0),contribution_weighted_impact=weighted)).to_csv(out/'feature_impact.csv',index=False)
    for name,mat in [('geometry_similarity',similarity_matrix(base)),('activation_similarity',activation_similarity(base,ref)),('conflict',consistency_matrix(base,ref))]:
        pd.DataFrame(mat,index=[r.id for r in base.rules],columns=[r.id for r in base.rules]).to_csv(out/(name+'.csv'))
    chosen=str(relevance.iloc[int(np.argmax(np.nan_to_num(w,nan=-1.)))].id)
    plot_rule(base,chosen,scale,[[0]*base.d,[1]*base.d],path=out/'rule_memberships.png')
    plot_matrix(activation_similarity(base,ref),[r.id for r in base.rules],title='Native activation similarity on past reference window',path=out/'activation_similarity.png')
    # Show the same Gaussian antecedent in original units.
    r=next(r for r in base.rules if r.id==chosen);fig,ax=plt.subplots(base.d,1,figsize=(8,1.8*base.d),squeeze=False)
    for j,a in enumerate(ax[:,0]):
        u=np.linspace(0,high[j],300);c=r.center[j]*high[j];s=r.sigma[j]*high[j]
        a.plot(u,np.exp(-.5*((u-c)/s)**2));a.axvline(c,ls=':',color='gray');a.set(title=f'{scale.names[j]} | {scale.term(j,r.center[j])} | impact {r.impact[j]:.3f}',ylim=(0,1.05),ylabel='Membership');a.grid(alpha=.15)
    fig.suptitle(f'{base.name} - rule {r.id} in physical units',y=1.0);fig.tight_layout();fig.savefig(out/'rule_physical.png',dpi=150,bbox_inches='tight');plt.close(fig)


def test_selected(out,name,model,adapter,scale,high,X,y,data,v,threshold):
    out.mkdir(parents=True,exist_ok=True)
    mon=InterpretabilityMonitor(epsilon=.1,threshold=.2,alpha=.5,domain=[[0]*X.shape[1],[1]*X.shape[1]],literature=True)
    pred=[];counts=[];checks=[];local_saved=set()
    def checkpoint(i,stamp):
        base=adapter.snapshot();mon.observe(i,base,X[max(0,i-120):i])['checkpoint_utc']=stamp.isoformat()
        report=check_fidelity(base,X[max(0,i-20):i],native_predict=model.predict_one,native_scores=lambda x:native_scores(name,model,x))
        if not report.passed:raise AssertionError(f'Fidelity failed: {report}')
        checks.append(dict(checkpoint_utc=stamp.isoformat(),**asdict(report)))
        return base
    for i in range(v,len(y)):
        p=int(model.predict_one(X[i]));pred.append(p);counts.append(len(model.rules))
        if (i-v)%48==0:checkpoint(i,data.index[i])
        # These explanatory examples are selected retrospectively, but use the actual pre-update snapshot.
        tag='correct_high' if p==y[i]==1 else ('misclassified' if p!=y[i] else None)
        if tag and tag not in local_saved:
            base=adapter.snapshot();ex=base.explain(X[i]);assert int(ex['prediction'])==p
            local=dict(timestamp_utc=data.index[i].isoformat(),selection=tag,actual_class=int(y[i]),prediction=p,energy_target_MWh=float(data.energy_target_MWh.iloc[i]),threshold_MWh=threshold,feature_values={k:float(data[k].iloc[i]) for k in scale.names},explanation=ex,rule_text=scale.render(base,min_impact=.2))
            (out/f'local_{tag}.json').write_text(json.dumps(local,default=json_default,indent=2),encoding='utf-8');plot_explanation(ex,path=out/f'local_{tag}.png');local_saved.add(tag)
        model.learn_one(X[i],int(y[i]))
    base=checkpoint(len(y),data.index[-1]+pd.Timedelta(hours=6));pd.DataFrame(checks).to_csv(out/'fidelity.csv',index=False);mon.export_csv(out/'temporal_metrics.csv');save_snapshot(out,base,scale,high,X[-120:])
    p=data.iloc[v:][['energy_target_MWh','target']].copy();p['prediction']=pred;p['n_rules_pre_update']=counts;p.to_csv(out/'predictions.csv',index_label='target_block_start_utc')
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True);h=pd.DataFrame(mon.history);ts=pd.to_datetime(h.checkpoint_utc)
    axes[0].plot(ts,h.n_rules,marker='o');axes[0].set_ylabel('Rules')
    axes[1].plot(ts,h.native_completeness,marker='o',label='Native firing');axes[1].plot(ts,h.geometric_completeness,marker='s',label='Geometric');axes[1].legend();axes[1].set_ylim(-.04,1.04);axes[1].set_ylabel('Empirical coverage')
    axes[2].plot(ts,h.distinguishability,marker='o',label='Geometry');axes[2].plot(ts,h.activation_distinguishability,marker='s',label='Activation');axes[2].legend();axes[2].set_ylim(-.04,1.04);axes[2].set_ylabel('Distinguishability');axes[2].set_xlabel('Checkpoint UTC')
    for a in axes:a.grid(alpha=.2)
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(out/'temporal_interpretability.png',dpi=150);plt.close(fig)
    last=mon.history[-1];return dict(**scores(y[v:],pred),mean_rules=float(np.mean(counts)),max_rules=int(max(counts)),final_rules=len(base.rules),final_mean_effective_length=float(last['mean_effective_length']),final_native_completeness=float(last['native_completeness']),final_geometric_completeness=float(last['geometric_completeness']),final_distinguishability=float(last['distinguishability']),final_activation_distinguishability=float(last['activation_distinguishability']),final_consistency=float(last['consistency']),fidelity_checks=sum(r['n_samples'] for r in checks)),p


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,default=ROOT/'data/Lisboa_CP1000_6h.csv');p.add_argument('--region',default='Lisboa CP4 1000 (teaching pilot)');p.add_argument('--out',type=Path,default=ROOT/'results_run');p.add_argument('--budgets',type=int,nargs='+',default=[3,5,10]);p.add_argument('--seed',type=int,default=42);p.add_argument('--tolerance',type=float,default=.02);args=p.parse_args()
    if version(DIST)!=VERSION:raise RuntimeError('Install IEFS '+VERSION)
    if args.out.resolve().is_relative_to((ROOT/'results').resolve()):
        raise ValueError('Historical teacher results are archived in results/. Use --out results_run or a separate directory.')
    if min(args.budgets)<1 or not 0<=args.tolerance<1:raise ValueError('Invalid budget/tolerance')
    args.out.mkdir(parents=True,exist_ok=True);raw,data,threshold,vs,ts=load_examples(args.data);data.to_csv(args.out/'prepared_examples.csv',index_label='target_block_start_utc');y=data.target.to_numpy(int);b=int((data.phase=='bootstrap').sum());v=b+int((data.phase=='validation').sum())
    protocol=dict(region=args.region,raw_blocks=len(raw),valid_energy_blocks=int(raw.energy_mwh.notna().sum()),eligible_examples=len(data),high_demand_threshold_MWh=threshold,validation_start_utc=vs.isoformat(),test_start_utc=ts.isoformat(),phase_counts={q:{'n':int((data.phase==q).sum()),'positive':int(data.loc[data.phase==q,'target'].sum())} for q in ['bootstrap','validation','test']},rule_caps=args.budgets,seed=args.seed,selection_tolerance=args.tolerance,IEFS=version(DIST),numpy=version('numpy'),scikit_learn=version('scikit-learn'),pandas=version('pandas'),matplotlib=version('matplotlib'))
    (args.out/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8');print(json.dumps(protocol,indent=2),flush=True)
    validations=[];baseline_rows=[];test_rows=[];selections=[]
    for label,names in [('climate_calendar',CLIMATE),('climate_energy',CLIMATE+LAGS)]:
        folder=args.out/label;folder.mkdir(exist_ok=True);X,high,scale,scales=normalise(data,names);scales.to_csv(folder/'scales.csv',index=False);candidates=[]
        for name in MODELS:
            for cap in sorted(set(args.budgets)):
                model,adapter,row=validate_candidate(name,cap,args.seed,X,y,b,v);row['feature_set']=label;candidates.append((model,adapter,row));validations.append(row);print(label,name,cap,'validation BA',round(row['balanced_accuracy'],4),'mean rules',round(row['mean_rules'],2),flush=True)
        best=max(c[2]['balanced_accuracy'] for c in candidates);eligible=[c for c in candidates if c[2]['balanced_accuracy']>=best-args.tolerance-1e-12]
        model,adapter,selected=min(eligible,key=lambda c:(c[2]['mean_rules'],c[2]['mean_effective_terms'],-c[2]['balanced_accuracy'],c[2]['rule_cap'],c[2]['model']));selections.append(dict(**selected,best_fuzzy_validation_BA=best,eligible_count=len(eligible)));print('SELECTED',label,selected['model'],selected['rule_cap'],flush=True)
        test,pred=test_selected(folder,selected['model'],model,adapter,scale,high,X,y,data,v,threshold);assert test['max_rules']<=selected['rule_cap'] and test['final_rules']<=selected['rule_cap'];test_rows.append(dict(feature_set=label,model=selected['model'],rule_cap=selected['rule_cap'],**test));br,bp=baselines(X,y,data,b,v,threshold,label);baseline_rows+=br
        for k,q in bp.items():pred[k]=q[v-b:]
        pred.to_csv(folder/'predictions_with_baselines.csv',index_label='target_block_start_utc');print('TEST',label,test,flush=True)
    pd.DataFrame(validations).to_csv(args.out/'validation_candidates.csv',index=False);pd.DataFrame(selections).to_csv(args.out/'selected_configurations.csv',index=False);pd.DataFrame(baseline_rows).to_csv(args.out/'baseline_metrics.csv',index=False);pd.DataFrame(test_rows).to_csv(args.out/'test_selected.csv',index=False)
    fig,axes=plt.subplots(1,2,figsize=(12,4.6),sharey=True)
    for label,ax in zip(['climate_calendar','climate_energy'],axes):
        for name in MODELS:
            rows=[r for r in validations if r['feature_set']==label and r['model']==name];ax.plot([r['mean_rules'] for r in rows],[r['balanced_accuracy'] for r in rows],marker='o',label=name)
            for r in rows:ax.annotate(f"cap {r['rule_cap']}",(r['mean_rules'],r['balanced_accuracy']),xytext=(-4,7 if name=='ENFS-Uni0' else -13),ha='right',textcoords='offset points',fontsize=8)
        s=next(r for r in selections if r['feature_set']==label);ax.scatter(s['mean_rules'],s['balanced_accuracy'],s=170,facecolors='none',edgecolors='black',linewidth=1.5,label='Selected');ax.axhline(s['best_fuzzy_validation_BA']-args.tolerance,ls='--',color='gray',label='Tolerance threshold');ax.set(title='Climate + calendar' if label=='climate_calendar' else 'Climate + calendar + energy',xlabel='Mean actual rule count');ax.margins(x=.12,y=.15);ax.grid(alpha=.2)
    axes[0].set_ylabel('Validation balanced accuracy');axes[0].legend(fontsize=8);fig.tight_layout();fig.savefig(args.out/'validation_tradeoff.png',dpi=160);plt.close(fig)
    q=pd.read_csv(args.out/'climate_energy/predictions_with_baselines.csv',parse_dates=['target_block_start_utc']).set_index('target_block_start_utc').iloc[:56];fig,axes=plt.subplots(2,1,figsize=(12,5.7),sharex=True);axes[0].plot(q.index,q.energy_target_MWh,label='Observed MWh',marker='.',lw=1);axes[0].axhline(threshold,color='gray',ls='--',label='Bootstrap threshold');axes[0].legend();axes[0].set_ylabel('MWh / 6 h');axes[1].step(q.index,q.target,where='post',label='Observed class',lw=2);axes[1].step(q.index,q.prediction,where='post',label='IEFS prediction',ls='--');axes[1].set_yticks([0,1],['Normal','High']);axes[1].legend();axes[1].set_xlabel('Target block start UTC');fig.autofmt_xdate();fig.tight_layout();fig.savefig(args.out/'test_first_two_weeks.png',dpi=160);plt.close(fig)
    z=pd.DataFrame(baseline_rows);z=z[(z.phase=='test') & (z.feature_set=='climate_energy')]
    names=list(z.model)+['IEFS climate + calendar','IEFS climate + energy'];values=list(z.balanced_accuracy)+[r['balanced_accuracy'] for r in test_rows]
    fig,ax=plt.subplots(figsize=(10,5));ax.barh(names,[100*x for x in values]);ax.invert_yaxis();ax.set(xlim=(0,105),xlabel='Held-out balanced accuracy (%)',title=args.region+' | calendar baseline comparison')
    for i,w in enumerate(values):ax.text(w*100+1,i,f'{100*w:.2f}%',va='center')
    ax.grid(axis='x',alpha=.15);fig.tight_layout();fig.savefig(args.out/'baseline_comparison.png',dpi=160);plt.close(fig)
    print('Finished. Results:',args.out,flush=True)

if __name__=='__main__':main()
