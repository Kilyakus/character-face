import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import plugin,* as api from 'character-face';
import profile from 'character-face/character';
test('public contract',async()=>{
  const manifest=JSON.parse(await readFile(new URL(import.meta.resolve('character-face/manifest'))));
  assert.equal(manifest.id,profile.id); assert.equal(profile.id,plugin.id);
  for(const key of manifest.api.exports) assert.ok(key in api,key);
  const instance=plugin.create();
  assert.throws(()=>instance.build(),/FBXLoader/);
  const bones=Object.values(instance.boneMap).map(name=>({name}));
  assert.deepEqual(instance.bindings({bones}).missingIds,[]);
  assert.ok(instance.bindings({bones:[]}).missingIds.length);
});
