"""End-to-end CCRS pipeline. Run from the project root; new output only.
Requires PySpark, Java and a functioning local Spark environment. Historical replay, not a live feed.
"""
import argparse, json, time, csv
from pathlib import Path
from datetime import datetime, timezone


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project', type=Path, default=Path.cwd())
    p.add_argument('--output', type=Path, default=None)
    p.add_argument('--replay-rows', type=int, default=1000)
    p.add_argument('--master', default='local[2]')
    args = p.parse_args()
    if args.replay_rows < 4: p.error('--replay-rows must be at least 4')
    from pyspark.sql import SparkSession, Window, functions as F
    from pyspark.ml import Pipeline
    from pyspark.ml.feature import StringIndexer, OneHotEncoder, VectorAssembler
    from pyspark.ml.classification import LogisticRegression
    from pyspark.ml.evaluation import BinaryClassificationEvaluator
    root = args.project.resolve()
    base = (args.output or root/'final_pipeline_results').resolve()
    base.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    out = base/stamp; out.mkdir()
    rawfiles = [root/f'{kind}_{year}.csv' for year in (2024,2025,2026) for kind in ('crashes','parties')]
    missing = [str(x) for x in rawfiles if not x.is_file()]
    if missing: raise FileNotFoundError('Missing raw files: '+', '.join(missing))
    size = sum(x.stat().st_size for x in rawfiles)
    report = {'run':stamp,'master':args.master,'raw_bytes':size,'files':[{'name':x.name,'bytes':x.stat().st_size} for x in rawfiles], 'stage':'started'}
    def save():
        temp=out/'results.tmp'; temp.write_text(json.dumps(report,indent=2),encoding='utf-8'); temp.replace(out/'results.json')
    save()
    if size < 1_000_000_000: print('WARNING: source data below assignment minimum 1 GB')
    spark=(SparkSession.builder.master(args.master).appName('CCRS final pipeline').config('spark.driver.memory','2g').config('spark.sql.shuffle.partitions','8').getOrCreate())
    spark.sparkContext.setLogLevel('WARN')
    def load(kind,year):
        d=spark.read.option('header',True).csv(str(root/f'{kind}_{year}.csv'))
        d=d.toDF(*[c.strip().lstrip('\ufeff') for c in d.columns])
        if 'Collision Id' in d.columns: d=d.withColumnRenamed('Collision Id','CollisionId')
        if 'CollisionId' not in d.columns: raise ValueError(f'{kind} {year}: missing CollisionId: {d.columns}')
        return d.withColumn('year',F.lit(year)).withColumn('CollisionId',F.trim(F.col('CollisionId')))
    def text_col(d,aliases,required=False):
        lookup={''.join(c.lower().split()):c for c in d.columns}
        for a in aliases:
            actual=lookup.get(''.join(a.lower().split()))
            if actual: return F.coalesce(F.when(F.length(F.trim(F.col(actual)))>0,F.upper(F.trim(F.col(actual)))),F.lit('UNKNOWN'))
        if required: raise ValueError(f'Missing required field {aliases}; available: {d.columns}')
        return F.lit('UNKNOWN')
    def rows(d): return [r.asDict(recursive=True) for r in d.collect()]
    try:
        cs=[]; ps=[]
        for y in (2024,2025,2026):
            c=load('crashes',y); a=load('parties',y)
            for name in ['NumberInjured','NumberKilled']:
                if name not in c.columns: raise ValueError(f'{y} missing {name}')
            cs.append(c.select('year','CollisionId',text_col(c,['Collision Type Description'],True).alias('collision_type'),text_col(c,['Weather 1','Weather1']).alias('weather'),text_col(c,['Road Condition 1','RoadCondition1']).alias('road_condition'),text_col(c,['LightingDescription','Lighting Description','Lighting']).alias('lighting'),F.expr('try_cast(NumberInjured as int)').alias('injured'),F.expr('try_cast(NumberKilled as int)').alias('killed')))
            ps.append(a.select('year','CollisionId'))
        c=cs[0]; a=ps[0]
        for d in cs[1:]: c=c.unionByName(d)
        for d in ps[1:]: a=a.unionByName(d)
        c=c.cache(); a=a.cache()
        report.update(crash_rows=c.count(),party_rows=a.count())
        # Invalid identifiers cannot join reliably; report and reject rather than silently discard.
        valid=F.col('CollisionId').isNotNull() & (F.length('CollisionId')>0)
        invalid=c.where(~F.coalesce(valid,F.lit(False))).count()
        duplicate=c.groupBy('year','CollisionId').count().where('count > 1').count()
        report.update(invalid_crash_keys=invalid,duplicate_crash_key_groups=duplicate)
        if invalid or duplicate: save(); raise ValueError('Invalid or duplicate crash keys; investigate before modeling.')
        # Party IDs can repeat across years; aggregate before left join to preserve crash grain.
        party=a.where(valid).groupBy('year','CollisionId').agg(F.count('*').alias('party_count'))
        joined=c.join(party,['year','CollisionId'],'left').withColumn('injury_label',F.when((F.col('injured')>0)|(F.col('killed')>0),F.lit(1.0)).when((F.col('injured')==0)&(F.col('killed')==0),F.lit(0.0))).cache()
        n=joined.count()
        if n!=report['crash_rows']: raise RuntimeError('Join count mismatch')
        parquet=out/'collision_party_parquet'; joined.write.partitionBy('year').parquet(str(parquet))
        data=spark.read.parquet(str(parquet)).cache(); verified=data.count()
        if verified!=n: raise RuntimeError('Parquet count mismatch')
        report.update(joined_rows=n,parquet_rows=verified,stage='batch_complete')
        counts=data.groupBy('year','collision_type').count()
        window=Window.partitionBy('year').orderBy(F.desc('count'),F.asc('collision_type'))
        report['collision_types']=rows(counts.withColumn('rank',F.row_number().over(window)).where('rank <= 5').orderBy('year','rank'))
        report['year_totals']=rows(data.groupBy('year').agg(F.count('*').alias('total'),F.sum(F.when(F.col('injury_label').isNull(),1).otherwise(0)).alias('unknown')).orderBy('year'))
        report['label_rule']='Positive if either count > 0; negative only if both counts explicitly zero; otherwise unknown. May differ from earlier scikit-learn labeling.'
        save(); print('BATCH VALIDATED:',n,'crash records; Parquet:',verified,flush=True)
        # Real file-source streaming simulation: four source partitions, one file per trigger.
        # Historical subset (2026); not a live source. Complete cumulative state and validate count.
        events=data.where('year = 2026').select('CollisionId','collision_type').orderBy('CollisionId').limit(args.replay_rows).cache()
        expected=events.count()
        if expected<4: raise RuntimeError('Insufficient rows for replay')
        input_dir=out/'replay_input'; events.repartition(4).write.json(str(input_dir))
        # Read a pre-staged historical subset in micro-batches (maxFilesPerTrigger=1).
        stream=spark.readStream.schema(events.schema).option('maxFilesPerTrigger',1).json(str(input_dir))
        query=(stream.groupBy('collision_type').count().writeStream.format('memory').queryName('ccrs_counts').outputMode('complete').option('checkpointLocation',str(out/'replay_checkpoint')).trigger(availableNow=True).start())
        query.awaitTermination()
        result=spark.table('ccrs_counts'); actual=result.agg(F.sum('count')).first()[0] or 0
        progress=[{'batch_id':int(x['batchId']),'input_rows':int(x['numInputRows'])} for x in query.recentProgress if int(x['numInputRows'])>0]
        if actual!=expected or sum(x['input_rows'] for x in progress)!=expected: raise RuntimeError('Replay validation failed')
        report['streaming']={'expected':expected,'processed':actual,'batches':progress,'counts':rows(result.orderBy(F.desc('count'))),'method':'Historical 2026 file replay; maxFilesPerTrigger=1; availableNow'}
        report['stage']='streaming_complete'; save(); print('STREAMING VALIDATED:',actual,'events',flush=True)
        # Model uses the processed 2026 crash rows, known labels only. Features available at collision report time.
        labeled=data.where('year = 2026 AND injury_label IS NOT NULL').select('CollisionId','injury_label','collision_type','weather','road_condition','lighting').withColumnRenamed('injury_label','label').cache()
        candidates=['collision_type','weather','road_condition','lighting']
        features=[x for x in candidates if labeled.select(x).distinct().limit(2).count()>1]
        if not features: raise RuntimeError('No varying predictor columns')
        split=labeled.withColumn('split',F.pmod(F.xxhash64('CollisionId',F.lit(42)),F.lit(100)))
        tr=split.where('split < 80').cache(); te=split.where('split >= 80').cache()
        ntr=tr.count(); nte=te.count()
        for frame in (tr,te):
            if frame.select('label').distinct().count()!=2: raise RuntimeError('Both splits must have both classes')
        idx=[x+'_idx' for x in features]; enc=[x+'_vec' for x in features]
        stages=[StringIndexer(inputCol=x,outputCol=i,handleInvalid='keep') for x,i in zip(features,idx)]
        stages += [OneHotEncoder(inputCols=idx,outputCols=enc,handleInvalid='keep'),VectorAssembler(inputCols=enc,outputCol='features'),LogisticRegression(maxIter=50,regParam=.01)]
        start=time.perf_counter(); model=Pipeline(stages=stages).fit(tr); elapsed=time.perf_counter()-start
        pred=model.transform(te).select('label','prediction','rawPrediction').cache()
        cm={(int(r.label),int(r.prediction)):r['count'] for r in pred.groupBy('label','prediction').count().collect()}
        tn,fp,fn,tp=[cm.get(k,0) for k in [(0,0),(0,1),(1,0),(1,1)]]
        def div(a,b): return a/b if b else 0.0
        precision=div(tp,tp+fp); recall=div(tp,tp+fn)
        auc=BinaryClassificationEvaluator(metricName='areaUnderROC').evaluate(pred)
        metrics={'framework':'Spark MLlib','model':'Logistic Regression','train_rows':ntr,'test_rows':nte,'accuracy':div(tp+tn,nte),'precision':precision,'recall':recall,'f1':div(2*precision*recall,precision+recall),'roc_auc':auc,'fit_seconds':elapsed,'tn':tn,'fp':fp,'fn':fn,'tp':tp,'features':features,'scope':'2026 known labels; hash 80/20 split'}
        model.write().save(str(out/'mllib_model'))
        report['mllib']=metrics; report['stage']='complete'; save()
        with (out/'mllib_metrics.csv').open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=list(metrics)); writer.writeheader(); writer.writerow(metrics)
        print('MLLIB VALIDATED:',metrics,flush=True)
        print('RESULTS:',out/'results.json',flush=True)
    except Exception as exc:
        report['error']=str(exc); save(); raise
    finally: spark.stop()
    # Build portable dashboard and summary using only genuine output from this run.
    from build_dashboard import build
    build(root, out/'results.json', out/'dashboard.html', out/'summary_report.md')
    print('Open',out/'dashboard.html')

if __name__=='__main__': main()
