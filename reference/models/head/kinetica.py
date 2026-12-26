import bpy,json,sys
from pathlib import Path
D=bpy.data
def handles(b,c):
 # Input vectors are local metres, clamped before weighting. Native pose/morphs stay editable.
 old=b.modifiers.get('Grab • Anchored')
 if old:b.modifiers.remove(old)
 tree=D.node_groups.new('Grab • Anchored','GeometryNodeTree');mod=b.modifiers.new('Grab • Anchored','NODES');mod.node_group=tree
 for way in ('INPUT','OUTPUT'):tree.interface.new_socket(name='Geometry',in_out=way,socket_type='NodeSocketGeometry')
 def make(t,x,y):
  n=tree.nodes.new(t);n.location=(x,y);return n
 src=make('NodeGroupInput',0,0);dst=make('NodeGroupOutput',1900,0);prev=src.outputs[0];link=tree.links.new
 for j,g in enumerate(g for g in b.vertex_groups if g.name.startswith('Grab.') and g.name!='Grab.Jaw'):
  cap=c['breastLimit'] if 'Breast' in g.name else c['earLimit'] if 'Ear' in g.name else .009
  s=tree.interface.new_socket(name=g.name[5:],in_out='INPUT',socket_type='NodeSocketVector');s.min_value=-cap;s.max_value=cap;s.subtype='TRANSLATION'
  y=-j*480;vec=src.outputs[s.name];norm=make('ShaderNodeVectorMath',220,y);norm.operation='NORMALIZE';link(vec,norm.inputs[0]);length=make('ShaderNodeVectorMath',220,y-190);length.operation='LENGTH';link(vec,length.inputs[0]);cl=make('ShaderNodeMath',420,y-170);cl.operation='MINIMUM';cl.inputs[1].default_value=cap;link(length.outputs['Value'],cl.inputs[0]);weight=make('GeometryNodeInputNamedAttribute',420,y-340);weight.data_type='FLOAT';weight.inputs['Name'].default_value=g.name;factor=make('ShaderNodeMath',610,y-200);factor.operation='MULTIPLY';link(cl.outputs[0],factor.inputs[0]);link(weight.outputs[0],factor.inputs[1]);scale=make('ShaderNodeVectorMath',800,y);scale.operation='SCALE';link(norm.outputs[0],scale.inputs[0]);link(factor.outputs[0],scale.inputs['Scale']);off=scale.outputs[0]
  if 'Breast' in g.name:
   mult=make('ShaderNodeVectorMath',990,y);mult.operation='MULTIPLY';mult.inputs[1].default_value=(1,c['depth'],1);link(off,mult.inputs[0]);off=mult.outputs[0]
  add=make('GeometryNodeSetPosition',1200+j*180,y);link(prev,add.inputs['Geometry']);link(off,add.inputs['Offset']);prev=add.outputs[0]
 link(prev,dst.inputs[0]);mod.node_group=None;mod.node_group=tree;b.modifiers.move(len(b.modifiers)-1,0)

class Graph:
 def __init__(self,tree):self.tree=tree;self.link=tree.links.new;self.row=0
 def node(self,kind,x,y):
  n=self.tree.nodes.new(kind);n.location=(x*210,(y+self.row)*-230);return n
 def op(self,kind,a,b,x,y,vector=False):
  n=self.node('ShaderNodeVectorMath' if vector else 'ShaderNodeMath',x,y);n.operation=kind
  for value,sock in [(a,n.inputs[0]),(b,n.inputs['Scale'] if kind=='SCALE' else n.inputs[1])]:
   if value is None:continue
   if isinstance(value,(int,float)):sock.default_value=value
   else:self.link(value,sock)
  return n.outputs['Value'] if kind in ['LENGTH','DOT_PRODUCT'] else n.outputs[0]
 def vec(self,*args):return self.op(*args,vector=True)
 def filters(self,targets,name="Kinetica · Handles",row=16):
  self.row=row;start=self.node('GeometryNodeSimulationInput',0,0);end=self.node('GeometryNodeSimulationOutput',15,0);start.pair_with_output(end);end.name=name;end.label=name
  for key,*_ in targets:
   for label in (key,'v '+key):end.state_items.new('VECTOR',label)
  dt=start.outputs['Delta Time'];result=[]
  for key,goal,hold,release,outputs in targets:
   self.link(goal,start.inputs[key]);p=start.outputs[key];v=start.outputs['v '+key];op=self.op;vec=self.vec
   held=op('GREATER_THAN',vec('LENGTH',goal,None,1,0),1e-7,2,0)
   w=op('ADD',release,op('MULTIPLY',held,hold-release,3,0),4,0)
   decay=op('POWER',2.718281828,op('MULTIPLY',op('MULTIPLY',w,dt,5,0),-1,6,0),7,0)
   err=vec('SUBTRACT',p,goal,4,1);rate=vec('ADD',v,vec('SCALE',err,w,5,1),6,1);move=vec('SCALE',rate,dt,7,1)
   q=vec('ADD',goal,vec('SCALE',vec('ADD',err,move,8,1),decay,9,1),10,1)
   speed=vec('SCALE',vec('SUBTRACT',v,vec('SCALE',move,w,8,2),9,2),decay,10,2)
   self.link(q,end.inputs[key]);self.link(speed,end.inputs['v '+key]);result.append(end.outputs[key]);self.row+=4
   for socket in outputs:self.link(end.outputs[key],socket)
  self.row=0;return result


def secondary(body,cfg,rig):
 # Equilibrium relative to the authored upright pose. Inverse XYZ rotation
 # transforms world down into the local rig axes; world yaw cancels out.
 tree=body.modifiers['Grab • Anchored'].node_group
 for key,c in cfg['channels'].items():
  c['gravityTravel']={'Breast':.005,'Ear':.0015,'Cheek':.0008}[key.split('.')[0]]
 if tree.nodes.get('Kinetica · Gravity'):return
 g=Graph(tree);handles=tree.nodes['Kinetica · Handles'];vec=g.node('ShaderNodeCombineXYZ',-3,4)
 for i,expr in enumerate(('sin(y)','-sin(x)*cos(y)','1-cos(x)*cos(y)')):
  val=g.node('ShaderNodeValue',-4,3+i);driver=val.outputs[0].driver_add('default_value').driver
  for axis in 'xy':
   z=driver.variables.new();z.name=axis;z.type='TRANSFORMS';t=z.targets[0];t.id=rig;t.transform_type='ROT_'+axis.upper();t.rotation_mode='XYZ';t.transform_space='WORLD_SPACE'
  driver.expression=expr;g.link(val.outputs[0],vec.inputs[i])
 tasks=[];consumers=[]
 for i,(key,c) in enumerate(cfg['channels'].items()):
  target=g.vec('SCALE',vec.outputs[0],c['gravityTravel'],-2,6+i)
  tasks.append((key,target,c['release'],c['release'],[]));consumers.append([l.to_socket for l in handles.outputs[key].links])
 result=g.filters(tasks,'Kinetica · Gravity',46)
 for i,((key,c),sockets) in enumerate(zip(cfg['channels'].items(),consumers)):
  offset=g.vec('ADD',handles.outputs[key],result[i],17,10+i)
  for socket in sockets:g.link(offset,socket)

def install():
 root=Path(__file__).resolve().parent;p=root/'Blend/Face.blend';bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);b=D.objects['Body'];weights=json.loads((root/'grabWeights.json').read_text())
 for name,rows in weights.items():
  group=b.vertex_groups.get('Grab.'+name) or b.vertex_groups.new(name='Grab.'+name);group.remove(list(range(len(b.data.vertices))))
  for i,w in rows.items():group.add([int(i)],w,'REPLACE')
 handles(b,{'earLimit':.007});tree=b.modifiers['Grab • Anchored'].node_group;src=next(n for n in tree.nodes if n.type=='GROUP_INPUT');targets=[];cfg={'model':'critical','channels':{}}
 for name,rows in weights.items():
  h,r,limit=(28,17,.007) if name.startswith('Ear') else (42,20,.009);cfg['channels'][name]=dict(hold=h,release=r,limit=limit,weights=[[int(i),w] for i,w in rows.items()]);v=src.outputs[name];targets.append((name,v,h,r,[l.to_socket for l in v.links]))
 Graph(tree).filters(targets);secondary(b,cfg,D.objects['Armature']);spec=dict(version=1,engine='Kinetica',units='m',up='Z',gravity=[0,0,-9.81],grab=cfg)
 b['PhysicsSchema']=json.dumps(spec,separators=(',',':'));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
if __name__=='__main__':install()
