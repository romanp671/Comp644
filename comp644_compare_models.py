"""Compare scikit-learn and Spark MLlib on a shared, labeled crash dataset.
Run on your existing cleaned Parquet, with an explicitly verified binary label
and an allowlist of pre-outcome predictors. This script does NOT infer labels.
Example: python comp644_compare_models.py --input ./crashes_clean.parquet --label injury_label --keys year CollisionId --categorical Weather1 Lighting --numeric party_count --output comparison_results
Replace every example field with the actual names in your dataset.
"""
import argparse, csv, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.sparse import csr_matrix, vstack
from sklearn.linear_model import LogisticRegression as SKLR
from sklearn.tree import DecisionTreeClassifier as SKDT
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, roc_curve, confusion_matrix
from pyspark.sql import SparkSession, functions as F
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, OneHotEncoder, Imputer, VectorAssembler, StandardScaler
from pyspark.ml.classification import LogisticRegression as SPLR, DecisionTreeClassifier as SPDT


def main():
    p=argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--input',required=True,help='Cleaned Parquet directory')
    p.add_argument('--label',required=True,help='Verified binary 0/1 injury target; unknowns must be null or excluded')
    p.add_argument('--keys',nargs='+',required=True,help='Unique crash key columns, usually year and collision ID')
    p.add_argument('--categorical',nargs='*',default=[])
    p.add_argument('--numeric',nargs='*',default=[])
    p.add_argument('--output',default='comparison_results')
    p.add_argument('--max-rows',type=int,default=100000,help='Shared deterministic comparison subset; 0 disables cap (RAM risk)')
    p.add_argument('--master',default='local[2]')
    args=p.parse_args()
    if not args.categorical and not args.numeric: p.error('Select at least one verified pre-outcome predictor')
    features=args.categorical+args.numeric
    if len(set(features))!=len(features) or set(features)&(set(args.keys)|{args.label}):p.error('Predictors must be unique and cannot include label or identifier columns')
    if args.max_rows<0:p.error('max-rows must be nonnegative')
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    spark=SparkSession.builder.master(args.master).appName('COMP644 model comparison').config('spark.driver.memory','2g').getOrCreate()
    spark.sparkContext.setLogLevel('WARN')
    try:
        df=spark.read.parquet(args.input)
        missing=set(args.keys+[args.label]+features)-set(df.columns)
        if missing: raise ValueError(f'Missing columns: {sorted(missing)}. Available: {df.columns}')
        # Select only explicit inputs; outcome fields must NOT be used as features.
        cols=[F.col(k).alias(f'key{i}') for i,k in enumerate(args.keys)]
        cols += [F.col(args.label).cast('double').alias('label')]
        cols += [F.coalesce(F.col(k).cast('string'),F.lit('__MISSING__')).alias(f'cat{i}') for i,k in enumerate(args.categorical)]
        cols += [F.expr('try_cast(`'+k.replace('`','``')+'` as double)').alias(f'num{i}') for i,k in enumerate(args.numeric)]
        df=df.select(*cols); keys=[f'key{i}' for i in range(len(args.keys))]
        raw=df.count(); df=df.where(F.col('label').isin(0.0,1.0)).dropna(subset=keys).cache(); known=df.count()
        if df.groupBy(*keys).count().where('count > 1').limit(1).count(): raise ValueError('Crash keys are not unique: aggregate/deduplicate upstream before modeling')
        # Stable hash split and selection with fixed seed; shared rows for both libraries.
        df=df.withColumn('_sample',F.xxhash64(*[F.col(k) for k in keys],F.lit(42)))
        if args.max_rows: df=df.orderBy('_sample',*keys).limit(args.max_rows)
        df=df.withColumn('_split',F.pmod(F.xxhash64(*[F.col(k) for k in keys],F.lit(43)),F.lit(100))).cache()
        train=df.where('_split < 80'); test=df.where('_split >= 80')
        ntrain=train.count(); ntest=test.count()
        for split in (train,test):
            if split.select('label').distinct().count()!=2: raise ValueError('Both train and test must contain both classes')
        print(f'Input rows: {raw:,}; known labels with valid keys: {known:,}; comparison train: {ntrain:,}; test: {ntest:,}')
        cats=[f'cat{i}' for i in range(len(args.categorical))]; nums=[f'num{i}' for i in range(len(args.numeric))]
        stages=[]; vectors=[]
        for cat in cats: stages.append(StringIndexer(inputCol=cat,outputCol=cat+'_idx',handleInvalid='keep'))
        if cats:
            stages.append(OneHotEncoder(inputCols=[x+'_idx' for x in cats],outputCols=[x+'_vec' for x in cats],handleInvalid='keep',dropLast=False));vectors += [x+'_vec' for x in cats]
        if nums:
            stages.append(Imputer(inputCols=nums,outputCols=[x+'_imp' for x in nums],strategy='median'));vectors += [x+'_imp' for x in nums]
        stages += [VectorAssembler(inputCols=vectors,outputCol='raw_features'),StandardScaler(inputCol='raw_features',outputCol='features',withMean=False,withStd=True)]
        prep=Pipeline(stages=stages).fit(train)
        # Materialize feature transformation once, exclude it from model training timings.
        tr=prep.transform(train).select(*keys,'label','features').cache();te=prep.transform(test).select(*keys,'label','features').cache();tr.count();te.count()
        def arrayify(frame):
            rows=frame.orderBy(*keys).select('label','features').collect()
            vectors=[]
            for row in rows:
                v=row.features
                if hasattr(v,'indices'): vectors.append(csr_matrix((v.values,v.indices,[0,len(v.indices)]),shape=(1,v.size)))
                else: vectors.append(csr_matrix(v.toArray().reshape(1,-1)))
            return vstack(vectors,format='csr'),np.asarray([r.label for r in rows],dtype=int)
        Xtr,ytr=arrayify(tr); Xte,yte=arrayify(te)
        rows=[]; roc=[]
        def record(framework,name,actual,pred,prob,elapsed):
            score={'framework':framework,'model':name,'train_rows':ntrain,'test_rows':ntest,'accuracy':accuracy_score(actual,pred),'precision':precision_score(actual,pred,zero_division=0),'recall':recall_score(actual,pred,zero_division=0),'f1':f1_score(actual,pred,zero_division=0),'roc_auc':roc_auc_score(actual,prob),'fit_seconds':elapsed}
            rows.append(score);fpr,tpr,_=roc_curve(actual,prob);roc.append((f'{framework} {name}',fpr,tpr,score['roc_auc']))
            np.savetxt(out/f'{framework}_{name}_confusion.csv',confusion_matrix(actual,pred,labels=[0,1]),fmt='%d',delimiter=',')
            print(score)
        for name,model in [('LogisticRegression',SKLR(max_iter=1000,random_state=42)),('DecisionTree',SKDT(max_depth=5,random_state=42))]:
            t=time.perf_counter(); model.fit(Xtr,ytr);elapsed=time.perf_counter()-t
            record('sklearn',name,yte,model.predict(Xte),model.predict_proba(Xte)[:,1],elapsed)
        for name,model in [('LogisticRegression',SPLR(maxIter=100,regParam=0.0,standardization=False)),('DecisionTree',SPDT(maxDepth=5,seed=42))]:
            t=time.perf_counter(); fitted=model.fit(tr);elapsed=time.perf_counter()-t
            pred=fitted.transform(te).orderBy(*keys).select('label','prediction','probability').collect()
            record('MLlib',name,np.array([r.label for r in pred]),np.array([r.prediction for r in pred]),np.array([r.probability[1] for r in pred]),elapsed)
        with (out/'model_comparison.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        fig,ax=plt.subplots(figsize=(8,5))
        for label,fpr,tpr,auc in roc: ax.plot(fpr,tpr,label=f'{label}: {auc:.3f}')
        ax.plot([0,1],[0,1],'--',color='gray');ax.set(xlabel='False positive rate',ylabel='True positive rate',title='ROC curves — shared held-out records');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(out/'roc_comparison.png',dpi=200);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,5));x=np.arange(5);width=.19;metrics=['accuracy','precision','recall','f1','roc_auc']
        for i,r in enumerate(rows): ax.bar(x+(i-1.5)*width,[r[k]*100 for k in metrics],width,label=r['framework']+' '+r['model'])
        ax.set_xticks(x,['Accuracy','Precision','Recall','F1','ROC-AUC']);ax.set_ylabel('Score (%)');ax.set_ylim(0,100);ax.legend(fontsize=8);fig.tight_layout();fig.savefig(out/'model_comparison.png',dpi=200);plt.close(fig)
        (out/'run_summary.txt').write_text(f'Input: {args.input}\nInput rows: {raw}\nKnown labels with valid keys: {known}\nComparison rows: {ntrain+ntest}\nTrain: {ntrain}\nTest: {ntest}\nPredictors: {features}\nTarget: {args.label}\nMaster: {args.master}\nFixed deterministic hash split. Shared feature pipeline fit on training only. Training time excludes collection and preprocessing; library solvers and regularization differ, so timings/metrics are descriptive, not a controlled scalability proof.\n')
        print('Saved results in',out.resolve())
    finally: spark.stop()

if __name__=='__main__':main()
