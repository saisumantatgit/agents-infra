import json,subprocess,sys
w=sys.argv[1]; p='Agent-Assure/tests/error_b_corpus_v3/results.json'
cur=json.load(open(f'{w}/{p}'))['summary']
base=json.loads(subprocess.check_output(['git','-C',w,'show',f'origin/main:{p}']))['summary']
print('all', base['all']['pass'],'->',cur['all']['pass'],'control_pass',base['all']['control_pass'],'->',cur['all']['control_pass'])
for k in sorted(set(base['by_class'])|set(cur['by_class'])):
    b=base['by_class'].get(k,{}); c=cur['by_class'].get(k,{})
    if (b.get('pass'),b.get('control_pass'))!=(c.get('pass'),c.get('control_pass')):
        print(f"  {k}: pass {b.get('pass')}->{c.get('pass')} control {b.get('control_pass')}->{c.get('control_pass')}")
