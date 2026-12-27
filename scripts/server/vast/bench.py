import json,time,urllib.request,threading,sys
def one(r,i):
    b=json.dumps({'model':'qwen4-35b','messages':[{'role':'user','content':f'Task {i}. Write a Rust module with a ring buffer, full doc comments and unit tests.'}],'max_tokens':900}).encode(); s=time.time()
    d=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:28084/v1/chat/completions',data=b,headers={'Content-Type':'application/json'}),timeout=300)); r.append((d['usage']['completion_tokens'],time.time()-s))
for n in map(int,sys.argv[1:]):
    r=[];t=[threading.Thread(target=one,args=(r,i)) for i in range(n)]; s=time.time(); [x.start() for x in t]; [x.join() for x in t]; w=time.time()-s; print(n,'at once: total %.0f tokens/s, each about %.0f'%(sum(a for a,_ in r)/w,sum(a/b for a,b in r)/max(len(r),1)),flush=True)
