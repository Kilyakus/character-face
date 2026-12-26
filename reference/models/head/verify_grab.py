"""Run animated face handle checks in a disposable session; no file is saved."""
import bpy,sys,json,numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent/'Blend/Face.blend';bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=bpy.data.objects['Body'];sc=bpy.context.scene
for obj in [*bpy.data.objects,*bpy.data.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
for mod in list(b.modifiers)[1:]:mod.show_viewport=False
m=b.modifiers[0];channels=json.loads(b['PhysicsSchema'])['grab']['channels'];assert len(channels)==4
for key,c in channels.items():
 sock=getattr(m.properties.inputs,m.node_group.interface.items_tree[key].identifier)
 for frame,q in [(1,0),(2,.005),(12,.005),(13,0),(60,0)]:
  sock.value=(q,0,0);assert sock.keyframe_insert(data_path='value',frame=frame)
 w=np.zeros(len(b.data.vertices));peak=[]
 for idx,weight in c['weights']:w[idx]=weight
 for i in range(1,61):
  sc.frame_set(i);ev=b.evaluated_get(bpy.context.evaluated_depsgraph_get());p=np.array([v.co[:] for v in ev.data.vertices]);
  if i==1:base=p.copy()
  dr=np.linalg.norm(p-base,axis=1);assert dr[w==0].max()<1e-6;peak.append(dr.max())
 assert 0<peak[1]<peak[11] and peak[11]>peak[12]>peak[20]>peak[-1] and peak[-1]<1e-6
 print(key,'mm',peak[11]*1000,peak[-1]*1000);b.animation_data.action=None;sock.value=(0,0,0);b.update_tag()
