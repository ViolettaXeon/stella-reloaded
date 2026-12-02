"""Read serialized BlockDefinition components using recovered IL2CPP field schemas."""
from pathlib import Path
import json,struct
P=Path(__file__).resolve().parent;schema=json.loads((P/'source-block-schema.json').read_text())['types'];byid={x['index']:x for x in schema};root=next(x for x in schema if x['name']=='BlockDefinition');raws=json.loads((P/('source-all-definition-raw.json' if (P/'source-all-definition-raw.json').exists() else 'source-definition-raw.json')).read_text())
class Reader:
 def __init__(self,b):self.b=b;self.pos=32;self.trace=[]
 def align(self):self.pos=(self.pos+3)&~3
 def unpack(self,fmt):
  vals=struct.unpack_from('<'+fmt,self.b,self.pos);self.pos+=struct.calcsize('<'+fmt);return vals[0] if len(vals)==1 else vals
 def read(self,t,depth=0):
  if depth>30:raise ValueError('Recursive unsupported schema')
  kind,name=t['kind'],t['name']
  prim={2:'?',3:'H',4:'b',5:'B',6:'h',7:'H',8:'i',9:'I',10:'q',11:'Q',12:'f',13:'d'}
  if kind in prim:
   v=self.unpack(prim[kind]);self.align();return v
  if kind==14:
   n=self.unpack('i');assert 0<=n<=len(self.b)-self.pos,('string length',n,self.pos);v=self.b[self.pos:self.pos+n].decode('utf8');self.pos+=n;self.align();return v
  if kind==29 or kind==21 and name.startswith('System.Collections.Generic.List`1'):
   n=self.unpack('i');assert 0<=n<5000,('array length',n,self.pos);element=t['element'] if kind==29 else t['args'][0];return [self.read(element,depth+1) for _ in range(n)]
  if name.startswith('UnityEngine.'):
   if name in ['UnityEngine.Vector2','UnityEngine.Vector3','UnityEngine.Vector4','UnityEngine.Color','UnityEngine.Quaternion']:
    keys={'UnityEngine.Vector2':'xy','UnityEngine.Vector3':'xyz','UnityEngine.Vector4':'xyzw','UnityEngine.Color':'rgba','UnityEngine.Quaternion':'xyzw'}[name];return {k:self.unpack('f') for k in keys}
   return {'file_id':self.unpack('i'),'path_id':self.unpack('q')}
  if kind in [17,18]:
   row=byid[t['data']]
   parent=row.get('parent_type')
   if parent and parent['name'] in ['UnityEngine.MonoBehaviour','UnityEngine.ScriptableObject','UnityEngine.Object']:return {'file_id':self.unpack('i'),'path_id':self.unpack('q')}
   if row['is_enum']:return self.unpack('i')
   return self.fields(row,depth+1)
  raise ValueError(('Unsupported type',t,self.pos))
 def fields(self,row,depth=0):
  output={}
  parent=row.get('parent_type')
  if parent and parent['kind'] in [17,18] and parent['data'] in byid:output.update(self.fields(byid[parent['data']],depth+1))
  for f in row['fields']:
   if f['type']['attrs']&(0x10|0x40|0x80):continue
   pos=self.pos;self.trace.append((row['name'],f['name'],f['type']['name'],pos));output[f['name']]=self.read(f['type'],depth+1)
  return output
def decode(raw):
 r=Reader(bytes.fromhex(raw['raw_hex']));data=r.fields(root)
 if r.pos!=len(r.b):raise ValueError(('Unread bytes',r.pos,len(r.b)))
 if data['m_blockData']['blockId']!=raw['name']:raise ValueError('Decoded identifier differs from source prefab')
 return {'name':raw['name'],'serialized_bytes':len(r.b),'all_bytes_consumed':True,'data':data}
def build():
 results=[decode(raw) for raw in raws]
 (P/'generated/decoded-block-definitions.json').write_text(json.dumps(results,indent=2))
 print('Decoded definitions:',len(results));return results
if __name__=='__main__':build()
