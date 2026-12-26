"""Verify gravity response in rig space and return without changing the saved scene."""
import bpy,sys,json,numpy as np
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()),use_scripts=False);D=bpy.data;b=D.objects['Body'];sc=bpy.context.scene;r=D.objects.get('BodyRig') or D.objects['Armature'];r.rotation_mode='XYZ';cfg=json.loads(b['PhysicsSchema'])['grab']['channels']
for obj in [*D.objects,*D.shape_keys]:
 if obj.animation_data:obj.animation_data.action=None
for m in list(b.modifiers)[1:]:m.show_viewport=False
for frame,angle in [(1,0),(2,90),(25,90),(26,0),(53,0)]:
 r.rotation_euler.y=np.radians(angle);r.keyframe_insert(data_path='rotation_euler',frame=frame)
for frame in range(1,54):
 sc.frame_set(frame);ev=b.evaluated_get(bpy.context.evaluated_depsgraph_get());pts=np.empty(3*len(ev.data.vertices),'f');ev.data.vertices.foreach_get('co',pts);pts=pts.reshape(-1,3)
 if frame==1:base=pts.copy();expected=np.zeros_like(base)
 if frame==2:early=pts.copy()-base
 if frame==25:
  for key,c in cfg.items():
   group=b.vertex_groups['Grab.'+key];w=np.array([next((q.weight for q in v.groups if q.group==group.index),0.) for v in b.data.vertices]);delta=w*c['gravityTravel'];expected[:,0]+=delta;expected[:,2]+=delta
   j=w.argmax();print(key,early[j,0]*1000,(pts-base)[j,0]*1000,flush=True);assert 0<early[j,0]<(pts-base)[j,0]
  error=np.abs(pts-base-expected).max();print('max error',error);assert error<2e-6
assert np.abs(pts-base).max()<2e-6
