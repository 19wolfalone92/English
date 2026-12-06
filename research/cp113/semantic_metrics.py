"""Fixed weak diagnostic metrics: no product or sealed-exam claims."""
from math import sqrt
import numpy as np
from scipy.stats import beta
from sklearn.metrics import roc_auc_score,average_precision_score
def upper(errors,n):
    if n==0:return None
    if errors==n:return 1.
    return float(beta.ppf(.95,errors+1,n-errors))
def measures(y,p,t):
    y=np.asarray(y,dtype=bool);p=np.asarray(p,dtype=float);a=p>=t
    tp=int((a&y).sum());fp=int((a&~y).sum());fn=int((~a&y).sum());tn=int((~a&~y).sum())
    npos=tp+fn;nneg=fp+tn
    return dict(n=len(y),tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp) if tp+fp else None,
        recall=tp/npos if npos else None,false_safe=fp/nneg if nneg else None,
        false_rejection=fn/npos if npos else None,upper_false_safe_95=upper(fp,nneg),
        upper_false_rejection_95=upper(fn,npos),coverage=(tp+fp)/len(y) if len(y) else None)
def curves(y,p):
    y=np.asarray(y,dtype=int);p=np.asarray(p,dtype=float)
    bins=[];ece=0.
    for i in range(10):
        ix=(p>=i/10)&(p<=(i+1)/10 if i==9 else p<(i+1)/10)
        if ix.any():
            c=float(p[ix].mean());a=float(y[ix].mean());n=int(ix.sum());ece+=n/len(y)*abs(c-a)
            bins.append(dict(bin=i,n=n,mean_probability=c,observed_rate=a))
    return dict(roc_auc=float(roc_auc_score(y,p)) if len(set(y))==2 else None,
        average_precision=float(average_precision_score(y,p)) if len(set(y))==2 else None,
        brier=float(np.mean((p-y)**2)),ece=ece,reliability=bins,
        risk_coverage=[dict(threshold=float(t),**measures(y,p,float(t))) for t in np.linspace(0,1,21)])
def calibration(y,p):
    # Semantic diagnostic gate only; not accepted-correction product metric.
    candidates=[dict(threshold=float(t),**measures(y,p,float(t))) for t in sorted(set([0.,1.]+list(map(float,p))))]
    eligible=[r for r in candidates if r['false_safe'] is not None and r['false_safe']<=.01 and r['recall'] is not None and r['recall']>=.35]
    return dict(selected=max(eligible,key=lambda x:(x['recall'],x['precision'] or 0)) if eligible else None,
        candidates=candidates,scope='weak candidate-level semantics; independent family-level interval not established')
