"""Has Patram read page 2 of the Delhi order of October 2024 on a computer without a GPU, and keeps each piece of text with the second it came. Run from the repository root."""
import json, sys, time, torch
sys.path.insert(0,'.'); torch.set_num_threads(4)
from PIL import Image
from dihadi import cpu
t=time.time(); m,p=cpu.load(); print('loaded',round(time.time()-t),flush=True)
text=p.tokenizer.apply_chat_template([{"role":"user","content":[{"type":"image"},{"type":"text","text":"Extract all text from this page."}]}],tokenize=False,add_generation_prompt=True)
x=p(text=text,images=[Image.open('data/pages/delhi_2024-10_p2.jpg').convert('RGB')],return_tensors='pt'); print('tokens in',x['input_ids'].shape[1],flush=True)
class St:
    ids=[];first=True
    def put(s,v):
        if s.first: s.first=False; return
        s.ids+=v.flatten().tolist(); f.write(json.dumps([round(time.time()-t0,2),p.tokenizer.decode(s.ids)])+'\n'); f.flush()
    def end(s): print('done',flush=True)
f=open('docs/video/patram_run.jsonl','w'); t0=time.time()
with torch.inference_mode(): m.generate(**x,max_new_tokens=430,do_sample=False,temperature=None,streamer=St())
print('seconds',round(time.time()-t0),flush=True)
