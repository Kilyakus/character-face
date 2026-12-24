import {createFaceModelBuilder} from './model.js';
import {FACE_BONE_MAP, FACE_BONE_PARTS, buildFaceBindings, FacePartForBone} from './bindings.js';
export * from './bindings.js';
export * from './assets.js';
export {createFaceModelBuilder};
export const FACE_PLUGIN_ID='character-face', FACE_VERSION='1.0.0';
export function createFace({THREE, FBXLoader, ...defaults}={}) {
  const build=options=>createFaceModelBuilder(THREE,FBXLoader)({...defaults,...options});
  return Object.freeze({id:FACE_PLUGIN_ID,version:FACE_VERSION,build,
    async buildGroup(options){return (await build(options)).group;},
    boneMap:FACE_BONE_MAP,boneParts:FACE_BONE_PARTS,bindings:buildFaceBindings,partForBone:FacePartForBone});
}
export function buildFaceModel(options) { return createFace(options).build(); }
export default Object.freeze({id:FACE_PLUGIN_ID,version:FACE_VERSION,create:createFace,build:buildFaceModel});
