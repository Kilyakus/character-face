import {FACE_PLUGIN_ID, FACE_BONE_MAP, FACE_BONE_PARTS, buildFaceModel} from './index.js';
export default Object.freeze({
  id:FACE_PLUGIN_ID, name:'Face', kind:'head', default:false, playable:false,
  model:{source:'fbx:character-face',scaleFactor:1,async build(options){
    const result=await buildFaceModel(options);
    return result;
  }},
  rig:{boneMap:FACE_BONE_MAP,boneParts:FACE_BONE_PARTS,preserveFineBones:true},
});
