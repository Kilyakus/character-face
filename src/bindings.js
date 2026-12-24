export const FACE_BONE_MAP = Object.freeze({
  "head": "Head",
  "lEye": "Eye_L",
  "rEye": "Eye_R",
  "tongue": "Tongue",
  "tongueTip": "Tongue1",
  "lEar": "Ear_L",
  "rEar": "Ear_R",
  "lCheek": "Cheek_L",
  "rCheek": "Cheek_R"
});
export const FACE_BONE_PARTS = Object.freeze({
  "Head": "head",
  "Eye_L": "lEye",
  "Eye_R": "rEye",
  "Tongue": "tongue",
  "Tongue1": "tongueTip",
  "Ear_L": "lEar",
  "Ear_R": "rEar",
  "Cheek_L": "lCheek",
  "Cheek_R": "rCheek"
});
export function findFaceBone(skeleton, name) {
  return skeleton?.bones?.find(b => b.name === name) ?? null;
}
export function buildFaceBindings(input) {
  const skeleton = input?.skeleton ?? input;
  const bindings = {}, missingIds = [];
  for (const [key,boneName] of Object.entries(FACE_BONE_MAP)) {
    const bone = findFaceBone(skeleton,boneName);
    bindings[key] = {bone,boneName};
    if (!bone) missingIds.push(key);
  }
  return {bindings, missingIds, missing: missingIds};
}
export function FacePartForBone(bone) {
  for (let node=bone; node; node=node.parent) {
    if (Object.hasOwn(FACE_BONE_PARTS,node.name)) return FACE_BONE_PARTS[node.name];
  }
  return null;
}
