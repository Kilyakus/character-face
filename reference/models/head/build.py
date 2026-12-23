from pathlib import Path as P
import numpy as np,json,hashlib,shutil,sys,tempfile
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from scipy.ndimage import map_coordinates,gaussian_filter
T=P(__file__).resolve().parent/'Textures';src=T/'1 Source';layout=src/'Layout';size=(2048,2048)
def load(p):return json.loads(p.read_text(encoding='utf8'))
def png(im,path):
 path.parent.mkdir(parents=True,exist_ok=True);im.save(path)
def arrays(x):return np.asarray(x,dtype=np.float32)/255
def byte(x):return Image.fromarray(np.clip(np.rint(x*255),0,255).astype('uint8'))
def composite(dst,layer,mode='norm',strength=255,clip=None):
 box=layer.getbbox()
 if not box:return
 for y0 in range(box[1],box[3],96):
  blend_band(dst,layer,mode,strength,clip,(box[0],y0,box[2],min(box[3],y0+96)))
def blend_band(dst,layer,mode,strength,clip,box):
 s=arrays(layer.crop(box));d=arrays(dst.crop(box));x,y=d[:,:,:3],s[:,:,:3];a,b=d[:,:,3:],s[:,:,3:]*np.float32(strength/255)
 if clip is not None:b*=arrays(clip.crop(box))[:,:,None]
 if mode=='mul':mix=x*y
 elif mode=='scrn':mix=x+y-x*y
 elif mode=='lddg':mix=np.minimum(1,x+y)
 elif mode=='lbrn':mix=np.maximum(0,x+y-1)
 elif mode=='lite':mix=np.maximum(x,y)
 elif mode=='over':mix=np.where(x<.5,2*x*y,1-2*(1-x)*(1-y))
 elif mode=='sLit':mix=x+(2*y-1)*np.where(y<.5,x-x*x,np.sqrt(x)-x)
 elif mode in ('norm','pass'):mix=y
 else:raise ValueError(mode)
 alpha=a+b*(1-a);rgb=((1-b)*a*x+b*((1-a)*y+a*mix))/np.maximum(alpha,1e-9);dst.paste(byte(np.concatenate([rgb,alpha],2)),box[:2])
def masks(m):
 idx=load(src/'Layers.json');db={};seen={};d=m/'Details';c=m/'Compiled';d.mkdir();c.mkdir()
 for n,p in list(idx.items())+[(str(f.relative_to(src).as_posix()),f.relative_to(T).as_posix()) for f in sorted(src.rglob('*.png')) if f.relative_to(src).as_posix() not in idx]:
  if type(p)!=str:db[n]={'constant':255};continue
  im=Image.open(T/p);a=im.convert('RGBA').getchannel('A');lo,hi=a.getextrema();row={'source':p}
  if lo==hi:row['constant']=lo
  else:
   h=hashlib.sha256(a.tobytes()).hexdigest();q=m/'Alpha'/n
   if h not in seen:png(a,q);seen[h]=q
   row['alpha']=seen[h].relative_to(m).as_posix()
  if n.endswith('_mask.png') or n.startswith('Masks/'):
   q=m/'Control'/n;png(im.convert('L'),q);row['control']=q.relative_to(m).as_posix()
  db[n]=row
 (m/'Index.json').write_text(json.dumps(db,indent=2));shutil.copy(layout/'Atlas.json',m/'Atlas.json');print('alpha',len(seen),flush=True)
 def get(n):
  p=idx[n+'.png'];return Image.open(T/p).convert('RGBA') if isinstance(p,str) else Image.new('RGBA',size,tuple(p['rgba']))
 def stack(nodes,dst):
  clip=None
  for z in nodes:
   n=z['name'];amount=z['strength'];mode=z['op']
   if 'nodes' in z:
    im=stack(z['nodes'],dst.copy() if mode=='pass' else Image.new('RGBA',size))
    if z['mask']:im.putalpha(ImageChops.multiply(im.getchannel('A'),Image.open(T/idx[z['mask']]).convert('L')))
    if n=='Face Shadow Control':png(im,d/'Shading.png')
    
   else:im=get(n)
   composite(dst,im,mode,amount,clip if z['clip'] else None)
   if not z['clip']:clip=im.getchannel('A')
  return dst
 art=stack(load(layout/'Stack.json'),Image.new('RGBA',size));print('stack ready',flush=True)
 def alpha(n):return get(n).getchannel('A')
 shapes={}
 for name,polys in load(layout/'UV.json').items():
  mask=Image.new('L',size);dr=ImageDraw.Draw(mask)
  for poly in polys:dr.polygon(list(map(tuple,poly)),255)
  shapes[name]=mask.filter(ImageFilter.MaxFilter(9));png(shapes[name],m/'Shape'/(name+'.png'))
 f=ImageChops.lighter(shapes['LashShape'],shapes['BrowShape']);feature=np.asarray(f)>0
 face=ImageChops.subtract(shapes['Face'],shapes['Ears']);face=ImageChops.subtract(face,alpha('Eyes - Color/Eye Whites').filter(ImageFilter.MaxFilter(11)))
 # Keep only the main UV island; preserve mouth, sclera and other distinct islands.
 face=ImageChops.subtract(face,alpha('Border'));face.paste(0,mask=alpha('Mouth/Inner Mouth').point(lambda a:255 if a else 0));png(face,m/'Shape/FaceArea.png')
 eye=ImageChops.multiply(shapes['Eyes'],alpha('Masks/Eye Hue Mask'));l,r=eye.copy(),eye.copy();l.paste(0,(0,0,1024,2048));r.paste(0,(1024,0,2048,2048))
 intensity=art.convert('L');edge=np.clip((np.asarray(art)[:,:,0].astype(float)-42)/125,0,1);edge=(1-(1-edge)**2)*feature
 for n in ['Eyelash/Dark','Eyebrow - Eye Creases/Eyebrow','Eyebrow - Eye Creases/Eyelid Crease','Eyebrow - Eye Creases/Eye Crase']:
  a=arrays(alpha(n));edge=np.maximum(edge,feature*a*(1-a)*3)
 edge=byte(edge);skin=ImageChops.lighter(ImageChops.lighter(face,shapes['Ears']),edge);skin.paste(0,mask=alpha('Eyes - Color/Eye Whites').filter(ImageFilter.MaxFilter(11)).point(lambda x:255 if x else 0))
 A='Eyebrow - Eye Creases/';B='Eyelash/Gradient - Enable One Folder/Gradient - Soft Glow/'
 data=dict(Skin=skin,Edge=edge,Sclera=alpha('Eyes - Color/Eye Whites'),SurfaceOpacity=art.getchannel('A'),LashShape=shapes['LashShape'],BrowShape=shapes['BrowShape'],RightEye=r,LeftEye=l,NeutralLuminance=ImageChops.multiply(f,intensity),LashOpacity=ImageChops.multiply(alpha('Eyelash/Dark'),shapes['LashShape']),BrowOpacity=alpha(A+'Eyebrow'),LipColor=alpha('Lips/Glossy/Lips'),NaturalBlush=alpha('Maleup/Blush'),ShadowCorner=alpha('Maleup/Eye Shadow Corner'),ShadowFull=alpha('Maleup/Eye Shadow Full'),LashGradient=alpha(B+'Lash Lighter'),InnerLash=alpha(B+'Inner Lash'),LashLight=alpha('Eyelash/Highlight'),BrowGradient=alpha(A+'Gradient'),BrowDetails=alpha(A+'Eyebrow Detail'),Crease=alpha(A+'Eyelid Crease'))
 # Reproject original emote transparency using stored mesh triangles.
 srcA=np.asarray(Image.open(src/'Emotes/Face Overlays.png').getchannel('A'));W,H=1600,700
 for j,tri in enumerate(load(layout/'BlushUV.json')):
  layer=np.zeros((H,W),'uint8')
  for points in tri:
   points=np.array(points);a,b,e=points[:,0];mat=np.array([b-a,e-a]).T
   if abs(np.linalg.det(mat))<1e-7:continue
   x,y=np.floor(points[:,0].min(0)).astype(int);X,Y=np.ceil(points[:,0].max(0)).astype(int);yy,xx=np.mgrid[max(y,0):min(H,Y),max(x,0):min(W,X)];u,v=np.linalg.inv(mat)@(np.stack([xx.ravel(),yy.ravel()])+.5-a[:,None]);ok=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001);iy,ix=yy.ravel()[ok],xx.ravel()[ok];s=points[:,1].T@np.array([1-u[ok]-v[ok],u[ok],v[ok]]);val=map_coordinates(srcA,[(1-s[1])*len(srcA)-.5,s[0]*srcA.shape[1]-.5],order=1) if j<2 else 165;layer[iy,ix]=np.maximum(layer[iy,ix],val)
  data[['Cheeks','Bridge','Hatching'][j]]=Image.fromarray(gaussian_filter(layer,1.2) if j==2 else layer)

 for n,i in data.items():png(i,c/(n+'.png'))
 # Separate intensity and colour ratios. Runtime does not read source artwork.
 rgb=np.asarray(art)[:,:,:3];peak=rgb.max(2);ratio=rgb.astype('f')/np.maximum(peak[:,:,None],1);png(byte(ratio),d/'Pigment.png');png(eye,d/'Iris.png');png(face,d/'Skin.png');png(f,d/'Features.png');png(intensity,d/'Tone.png')
 # Separate editable grayscale parts; shape files determine placement, not the colour.
 remaining=np.ones((2048,2048),bool);regions={}
 for key,area in [('Brows',shapes['BrowShape']),('Lashes',shapes['LashShape']),('Eyes',shapes['Eyes']),('Ears',shapes['Ears']),('Mouth',ImageChops.lighter(alpha('Mouth/Tongue'),ImageChops.lighter(alpha('Mouth/Teeth'),alpha('Mouth/Inner Mouth')))),('Skin',face),('Other',Image.new('L',size,255))]:
  select=(np.asarray(area)>0)&remaining;remaining&=~select;region=Image.fromarray(select.astype('uint8')*255);box=region.getbbox();regions[key]=box
  png(region.crop(box),m/'Shape/Parts'/(key+'.png'));png(Image.fromarray(np.where(select,peak,0).astype('uint8')).crop(box),d/'Parts'/(key+'.png'))
 (d/'Parts.json').write_text(json.dumps(regions,indent=2));
 
 names=['Skin Tone/Center Lighten - Keep on Top',None,'Maleup/Blush','Maleup/Eyeliner','Maleup/Eyebag','Maleup/Bottom Line','Maleup/Eyelid Shine','Maleup/Highlight','Lips/Glossy/Lips','Lips/Glossy/Mouth','Lips/Glossy/Highlight','Nose/Nose/Shadow','Nose/Nose/Shadow 1','Nose/Nose/Nostril','Nose/Nose/Highlight','Lips/Male Lips/Lip Shadow','Lips/Regular/Lip','Lips/Regular/Highlight']
 for i,(name,strength) in enumerate(zip(names,[26,255,110,255,255,255,128,153,255,255,51,89,89,255,64,255,255,112])):
  layer=get(name) if name else Image.open(d/'Shading.png');layer.putalpha(layer.getchannel('A').point(lambda x:round(x*strength/255)));png(layer,d/'SkinStack'/('%02d.png'%i))
 (d/'Shading.png').unlink();(d/'SkinStack/Order.json').write_text(json.dumps(names,indent=2))
 # Darkest: strongest blue-channel attenuation becomes opacity.
 group=load(layout/'Stack.json')[1];group['nodes'][1]['name']='Face Shadow Control/Darkest'
 layer=stack(group['nodes'],Image.new('RGBA',size))
 mask=layer.getchannel('B').point(lambda b:min(255,round((255-b)*255/125)))
 png(mask,d/'SkinStack/01.png')
 png(ImageChops.multiply(alpha('Hairline'),face),m/'Lighting/Hairline.png')
 for style in ['White','Colored Inner Lash']:
  layer=get('Eyelash/'+style);assert layer.getchannel('A').tobytes()==alpha('Eyelash/Dark').tobytes()
  png(layer.convert('RGB'),m/'Lighting'/(style+'.png'))
 # Material variants, kept outside the default compositing stack.
 from copy import deepcopy
 spec=load(layout/'Stack.json');base=Image.new('RGBA',size,(255,234,230,255));E='Eyes - Color/Eye Colors - Enable one at a time/';H=E+'Details - Keep on Top/'
 eyes=deepcopy(spec[7]);eyes['nodes'][-1]['nodes'][1]['nodes'][0]['name']=E+'Colors 2/Blue'
 def light(im):return Image.fromarray(np.asarray(im)[:,:,:3].max(2))
 def lashes(style,suffix):
  layer=deepcopy(spec[6]);g=layer['nodes'][1]['nodes'][0];folder='Eyelash/Gradient - Enable One Folder/Gradient - '+style+'/'
  for z in g['nodes']:z['name']=folder+z['name'].split('/')[-1]+suffix
  g['mask']=folder+'_mask.png' if folder+'_mask.png' in idx else None
  return stack([layer],base.copy()).convert('L')
 opts=[light(stack([eyes],base.copy())),alpha(H+'Outline'),ImageChops.lighter(alpha(H+'Bottom Glow'),alpha(H+'Top Glow')),ImageChops.lighter(alpha(H+'Top Highlight'),alpha(H+'Tiny Highlight')),alpha('Mouth/Teeth'),alpha('Mouth/Tongue'),lashes('No Glow',' Copy 2'),lashes('Corner Glow',' Copy'),alpha('Masks/Lip Shine'),alpha('Nose/Nose Anime/Shadow'),alpha('Nose/Nose Anime/Nose Dot'),alpha('Nose/Nose Anime/Highlight')]
 for name,im in zip(variants,opts):png(im,m/'Variants'/(name+'.png'))

variants='IrisB Outline Glow Highlights Teeth Tongue NoGlow CornerGlow LipShine NoseShadow NoseDot NoseLight'.split()
def runtime(m,r):
 d=m/'Details';c=m/'Compiled';atlas=Image.new('RGB',(4096,4096));checks=[]
 for key,v in load(m/'Atlas.json').items():
  box=v['box'];x,y=v['x'],v['y'];bands=[]
  for n in v['channels']:
   band=Image.open(c/(n+'.png')) if n else Image.new('L',v['size']);assert list(band.size)==v['size'];outside=band.copy();outside.paste(0,box);assert not outside.getbbox(),str(n)+' exceeds its assigned region';piece=band.crop(box);bands.append(piece)
   if n:checks.append((x,y,n,len(bands)-1,piece.size));
  atlas.paste(Image.merge('RGB',bands),(x,y))
 for x,y,n,ch,(w,h) in checks:
  box=next(v['box'] for v in load(m/'Atlas.json').values() if n in v['channels']);assert atlas.crop((x,y,x+w,y+h)).getchannel(ch).tobytes()==Image.open(c/(n+'.png')).crop(box).tobytes(),n
 png(atlas,r/'Masks.png');del atlas
 value=Image.new('L',size)
 for key,box in load(d/'Parts.json').items():value.paste(Image.open(d/'Parts'/(key+'.png')),box,Image.open(m/'Shape/Parts'/(key+'.png')))
 pig=Image.open(d/'Pigment.png');feat=Image.open(d/'Features.png');skin=Image.open(d/'Skin.png');iris=Image.open(d/'Iris.png');tone=Image.open(d/'Tone.png');opacity=Image.open(c/'SurfaceOpacity.png')
 preview=Image.fromarray(np.rint(arrays(pig)*np.asarray(value)[:,:,None]).astype('uint8'));preview.putalpha(opacity);png(preview,r/'Preview.png');pig.paste('white',mask=iris);pig.paste('white',mask=feat);pig.paste('white',mask=skin);png(pig,r/'Pigment.png');detail=value.copy();detail.paste(255,mask=skin);detail.paste(tone,mask=feat);out=Image.merge('RGBA',(detail,detail,detail,opacity));png(out,r/'Details.png')

 for i in range(18):
  layer=Image.open(d/'SkinStack'/('%02d.png'%i))
  if i==1:
   gray=layer.convert('RGB');gray.putalpha(255);layer=gray
  if layer.size!=size:raise ValueError(str(i))
  if i<16:
   if i%4==0:psd=Image.new('RGBA',(4096,4096))
   psd.paste(layer,(i%2*2048,i%4//2*2048))
   if i%4==3:png(psd,r/('PSD%d.png'%(i//4)));del psd
  else:png(layer,r/('lip15%d.png'%(i-16)))
 print('Verified atlas channels:',len(checks))
 atlas=Image.new('RGB',(4096,4096))
 for j in range(4):
  tile=Image.merge('RGB',[Image.open(m/'Variants'/(n+'.png')) for n in variants[j*3:j*3+3]]);atlas.paste(tile,(2048*(j%2),2048*(j//2)))
 png(atlas,r/'Variants.png')

 # RGB cells are independent of the alpha channel (full-resolution hairline).
 packed=Image.new('RGBA',(4096,4096))
 for j,name in enumerate(['White','Colored Inner Lash']):
  tile=Image.open(m/'Lighting'/(name+'.png'));assert tile.size==size
  packed.paste(tile,(j*2048,2048))
 effects=[]
 for name in ('Rim Mask','Rim Mask Highlight','Eye Emission Mask'):
  key='Masks/'+name+'.png';entry=load(m/'Index.json')[key];lum=Image.open(m/entry['control']);alpha=Image.open(m/entry['alpha']);effects.append(ImageChops.multiply(lum,alpha))
 packed.paste(Image.merge('RGBA',effects+[Image.open(m/'Lighting/Hairline.png')]),(0,0))
 deco=[]
 for name in ('Outline Mask','Glitter Mask'):
  entry=load(m/'Index.json')['Masks/'+name+'.png'];lum=Image.open(m/entry['control']);alpha=Image.open(m/entry['alpha']);deco.append(ImageChops.multiply(lum,alpha))
 packed.paste(Image.merge('RGB',deco+[Image.new('L',size)]),(2048,0))
 # Lower left alpha: full-resolution specular mask on sweat geometry only.
 info=load(m/'Index.json')['Emotes/Sweat/Highlight 1.png']
 shine=Image.open(m/info['alpha']);assert shine.size==size
 al=packed.getchannel('A');al.paste(shine,(0,2048));packed.putalpha(al)
 png(packed,r/'Lighting.png')

 # Runtime PNG: lossless storage only. Verify even RGB under zero alpha.
 for path in sorted(r.glob('*.png')):
  with Image.open(path) as original:
   original.load();candidate=original
   if path.name=='Details.png':
    red,green,blue,opacity=original.split()
    if red.tobytes()==green.tobytes()==blue.tobytes():candidate=Image.merge('LA',(red,opacity))
   temp=path.with_suffix('.tmp')
   candidate.save(temp,format='PNG',optimize=True)
   with Image.open(temp) as decoded:
    if original.size!=decoded.size:raise ValueError(path.name)
    for top in range(0,original.height,128):
     box=(0,top,original.width,min(top+128,original.height))
     if original.crop(box).convert('RGBA').tobytes()!=decoded.crop(box).convert('RGBA').tobytes():raise ValueError(path.name)
  if temp.stat().st_size<path.stat().st_size:temp.replace(path)
  else:temp.unlink()

if __name__=='__main__':
 mode=sys.argv[1] if len(sys.argv)>1 else 'all';assert mode in ('all','runtime');M=T/'2 Masks';R=T/'3 Runtime'
 with tempfile.TemporaryDirectory(dir=T) as work:
  tmp=P(work);new=tmp/'m';out=tmp/'r';out.mkdir()
  if mode=='all':new.mkdir();masks(new)
  runtime(new if mode=='all' else M,out)
  for path,target in ([(new,M)] if mode=='all' else [])+[(out,R)]:
   if target.exists():target.rename(tmp/target.name)
   path.rename(target)
