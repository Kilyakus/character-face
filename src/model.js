import { FACE_ASSETS as assets } from './assets.js';
import { buildFaceBindings } from './bindings.js';

export function createFaceModelBuilder(THREE, FBXLoader) {
  if (!THREE?.LoadingManager || typeof FBXLoader !== 'function') throw new TypeError('character-face: provide THREE and FBXLoader');
  return async function build({baseURL = new URL('../reference/models/head/',import.meta.url),
      fetchAsset = globalThis.fetch, signal, bytes, scale = 0.01} = {}) {
    const base = new URL(baseURL,import.meta.url);
    if (!base.pathname.endsWith('/')) throw Error('baseURL must end in /');
    if (!(Number.isFinite(scale) && scale>0)) throw Error('Invalid scale');
    signal?.throwIfAborted();
    if (!bytes) {
      const response = await fetchAsset(new URL(assets.model,base).href,{signal});
      if (!response.ok) throw Error(`character-face: FBX HTTP ${response.status}`);
      bytes = await response.arrayBuffer();
    }
    if (ArrayBuffer.isView(bytes)) bytes = bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
    if (!(bytes instanceof ArrayBuffer) || new TextDecoder().decode(bytes.slice(0,18)) !== 'Kaydara FBX Binary') throw Error('character-face: expected binary FBX, check URL or Git LFS');
    signal?.throwIfAborted();
    const manager = new THREE.LoadingManager();
    let started=false, finish, group, disposed=false;
    const errors=[], ready = new Promise(resolve => { finish=resolve; });
    manager.onStart=()=>{started=true;}; manager.onLoad=finish; manager.onError=url=>errors.push(url);
    manager.setURLModifier(url=>{
      const name=decodeURIComponent(url.split(/[\\/]/).pop());
      const path=assets.textures.find(t=>t.endsWith('/'+name));
      if (!path) throw Error(`character-face: unexpected texture ${name}`);
      return new URL(path,base).href;
    });
    function dispose() {
      if (disposed) return;
      disposed=true;
      const resources=new Set();
      group?.removeFromParent();
      group?.traverse(node=>{
        if (!node.isMesh) return;
        resources.add(node.geometry); resources.add(node.skeleton);
        for (const mat of [node.material].flat()) {
          resources.add(mat);
          for (const val of Object.values(mat??{})) if (val?.isTexture) resources.add(val);
        }
      });
      for (const resource of resources) resource?.dispose?.();
    }
    try {
      group=new FBXLoader(manager).parse(bytes,'');
      if (started) await ready;
      signal?.throwIfAborted();
      if (errors.length) throw Error('character-face: textures failed: '+errors.join(', '));
      const mesh=group.getObjectByName('Body');
      if (!mesh?.isSkinnedMesh) throw Error('character-face: expected skinned Body');
      const skeleton=mesh.skeleton, {bindings,missingIds}=buildFaceBindings(skeleton);
      if (missingIds.length) throw Error('character-face: missing bones '+missingIds.join(', '));
      group.scale.multiplyScalar(scale);
      group.name='character-face';
      group.updateMatrixWorld(true);
      return {group,mesh,skeleton,bones:skeleton.bones,bindings,head:bindings.head.bone,
        armature: skeleton.bones.find(b=>!b.parent?.isBone)?.parent,dispose};
    } catch (err) { dispose(); throw err; }
  };
}
