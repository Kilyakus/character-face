"""Extract only the painted tonal detail from Kuroki's FACE BaseColor. No procedural grain."""
from pathlib import Path
import numpy as np,sys,json
from PIL import Image
root=Path(__file__).resolve().parent;file=root/'Textures/3 Runtime/SkinGrain.png'
if '--sample' in sys.argv:
 import cv2
 src=Image.open(sys.argv[sys.argv.index('--sample')+1]).convert('RGB');assert src.size==(4096,4096)
 # UV coordinates in 512-unit image space. Avoid copying donor pigment, landmarks or eye makeup.
 im=np.asarray(src.resize((2048,2048),Image.Resampling.LANCZOS),np.float32);lum=im@np.array([.27,.51,.22],np.float32)
 y,x=np.mgrid[680:1880,320:1728].astype('f')/4;u=abs(x-256);sy=np.interp(y,[170,218,285,330,370,404,437,470],[170,224,310,361,389,415,445,471]).astype('f');sx=256+(x-256)*.97
 def ramp(a):
  t=np.clip(a,0,1);return t*t*(3-2*t)
 def patch(a,b,c,d):return np.hypot((u-a)/c,(sy-b)/d)
 mask=ramp((1-patch(0,320,157,155))*6)*ramp((patch(60,357,61,40)-.90)*4)*ramp((patch(0,416,32,13)-1)*3)*ramp((patch(0,379,14,17)-.95)*2)*ramp((patch(142,393,22,56)-1)*3)
 # Subtract the slow gradient; suppress edges with high local contrast.
 def blur(v,s):return cv2.GaussianBlur(v,(0,0),s)
 low=blur(lum,5);a=blur(lum,.65)-low
 grad=np.hypot(*np.gradient(low));a*=ramp((.62-grad)/.45)
 field=cv2.remap(a,sx*4,sy*4,cv2.INTER_LINEAR)*mask
 out=np.full((2048,2048),128,np.uint8);out[680:1880,320:1728]=np.clip(np.rint(128+field*78),0,255).astype('uint8');Image.fromarray(out).save(file);print('mask',field.min(),field.max(),field[320:420,520:880].std())
if '--apply' in sys.argv:
 import bpy
 D=bpy.data;p=root/'Blend/Face.blend';bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False);body=D.objects['Body'];t=body.data.materials[0].node_tree;nodes=t.nodes;link=t.links.new
 d=json.loads(body['FaceSchema']);name='../Textures/3 Runtime/SkinGrain.png';scale=1.;gain=.036
 if not any(r['file']==name for r in d['resources']):d['resources'].append(dict(file=name,colorSpace='Non-Color',alphaMode='STRAIGHT'))
 d['runtime']['materials']['Head']['skinGrain']={'file':name,'scale':scale,'gain':gain};body['FaceSchema']=json.dumps(d,ensure_ascii=False,separators=(',',':'))
 if not nodes.get('SkinGrain'):
  def add(typ,key,x,y):
   n=nodes.new(typ);n.name=key;n.label=key;n.location=(x,y);return n
  uv=add('ShaderNodeUVMap','Skin UV',-1900,-3000);uv.uv_map='UVMap';mapping=add('ShaderNodeVectorMath','Grain Scale',-1700,-3000);mapping.operation='SCALE';link(uv.outputs[0],mapping.inputs[0]);tex=add('ShaderNodeTexImage','SkinGrain',-1470,-3000);tex.image=D.images.load(str(file));tex.image.filepath='//'+name;tex.image.colorspace_settings.name='Non-Color';tex.extension='REPEAT';link(mapping.outputs[0],tex.inputs[0]);mad=add('ShaderNodeMath','Grain Contrast',-1100,-3000);mad.operation='MULTIPLY_ADD';link(tex.outputs[0],mad.inputs[0]);mask=add('ShaderNodeAttribute','Skin Only',-1100,-3260);mask.attribute_name='SkinSurface';grain=add('ShaderNodeMixRGB','Skin Microtexture',-875,-3000);grain.blend_type='MULTIPLY';link(mask.outputs['Fac'],grain.inputs[0]);link(mad.outputs[0],grain.inputs[2]);mix=lambda i:nodes['Mix (Legacy).0'+str(i)];down=[l.to_socket for l in mix(47).outputs[0].links]
  for i in [45,46]:link(nodes['Gamma'].outputs[0],mix(i).inputs[1])
  link(mix(47).outputs[0],grain.inputs[1]);
  for i in [42,43]:link(grain.outputs[0],mix(i).inputs[1])
  for s in down:link(mix(44).outputs[0],s)
 nodes['Grain Scale'].inputs['Scale'].default_value=scale;nodes['Grain Contrast'].inputs[1].default_value=gain;nodes['Grain Contrast'].inputs[2].default_value=1-gain*.5
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),relative_remap=False,compress=True)
if '--export' in sys.argv:
 import bpy
 D=bpy.data;bpy.ops.wm.open_mainfile(filepath=str(root/'Blend/Face.blend'),use_scripts=False);o=D.objects['Body'];out=root/'FBX/Face.fbx';out.parent.mkdir(exist_ok=True)
 for m,fn in zip(o.data.materials,['Preview.png','Face Overlays.png']):
  t=m.node_tree;t.nodes.clear();tex=t.nodes.new('ShaderNodeTexImage');tex.image=D.images[fn];bs=t.nodes.new('ShaderNodeBsdfPrincipled');dest=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(tex.outputs[0],bs.inputs[0]);t.links.new(tex.outputs[1],bs.inputs['Alpha']);t.links.new(bs.outputs[0],dest.inputs[0]);
 bpy.ops.export_scene.fbx(filepath=str(out),use_custom_props=True,bake_anim=False,use_mesh_modifiers=False,path_mode='RELATIVE',object_types={'ARMATURE','MESH'},add_leaf_bones=False,use_visible=False)
